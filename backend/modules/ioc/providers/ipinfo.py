"""IPinfo.io provider.

Free tier: 50,000 requests/month.
Docs: https://ipinfo.io/developers
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)


class IPinfoProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "ipinfo"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        token = settings.ipinfo_token
        url = f"https://ipinfo.io/{value}/json"
        params = {}
        if token:
            params["token"] = token

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, params=params)

                if resp.status_code == 429:
                    return self._error_result("Rate limit exceeded (50k/month free)")

                resp.raise_for_status()
                data = resp.json()

            if "bogon" in data and data["bogon"]:
                return SourceResult(
                    source=self.name,
                    found=True,
                    malicious=False,
                    score=0.0,
                    raw_data={"bogon": True, "note": "Private/reserved IP address"},
                )

            # IPinfo is context/enrichment — not a threat feed
            # Score stays 0 unless paired with other signals
            raw_data = {
                "hostname": data.get("hostname"),
                "city": data.get("city"),
                "region": data.get("region"),
                "country": data.get("country"),
                "loc": data.get("loc"),
                "org": data.get("org"),
                "postal": data.get("postal"),
                "timezone": data.get("timezone"),
            }

            # Check for hosting/datacenter indicators
            org = data.get("org", "").lower()
            is_hosting = any(kw in org for kw in [
                "hosting", "cloud", "datacenter", "server", "vps",
                "digitalocean", "aws", "amazon", "google", "microsoft",
                "linode", "vultr", "ovh", "hetzner",
            ])

            if is_hosting:
                raw_data["hosting_provider"] = True

            return SourceResult(
                source=self.name,
                found=True,
                malicious=False,  # IPinfo doesn't classify threats
                score=None,       # No threat score — enrichment only
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("IPinfo HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("IPinfo query failed: %s", e)
            return self._error_result(str(e))
