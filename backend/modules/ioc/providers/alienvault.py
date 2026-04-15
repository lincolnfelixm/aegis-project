"""AlienVault OTX (Open Threat Exchange) provider.

Free, API key optional but recommended.
Docs: https://otx.alienvault.com/api
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)

# Map IoC types to OTX API sections
OTX_SECTIONS = {
    "ip": ("IPv4", "general"),
    "domain": ("domain", "general"),
    "url": ("url", "general"),
    "hash_md5": ("file", "general"),
    "hash_sha1": ("file", "general"),
    "hash_sha256": ("file", "general"),
}


class AlienVaultOTXProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "alienvault_otx"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip", "domain", "url", "hash_md5", "hash_sha1", "hash_sha256"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        section_info = OTX_SECTIONS.get(ioc_type)
        if not section_info:
            return self._error_result(f"Unsupported type: {ioc_type}")

        indicator_type, section = section_info
        url = f"https://otx.alienvault.com/api/v1/indicators/{indicator_type}/{value}/{section}"

        headers = {}
        api_key = settings.alienvault_otx_key
        if api_key:
            headers["X-OTX-API-KEY"] = api_key

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url, headers=headers)

                if resp.status_code == 404:
                    return SourceResult(
                        source=self.name, found=False, malicious=False, score=0.0, raw_data={},
                    )

                if resp.status_code == 429:
                    return self._error_result("Rate limit exceeded")

                resp.raise_for_status()
                data = resp.json()

            # Extract pulse count (community threat reports)
            pulse_info = data.get("pulse_info", {})
            pulse_count = pulse_info.get("count", 0)
            pulses = pulse_info.get("pulses", [])

            is_malicious = pulse_count > 0
            score = min(pulse_count * 10, 100)

            raw_data = {
                "pulse_count": pulse_count,
                "reputation": data.get("reputation", 0),
                "indicator": data.get("indicator"),
                "type": data.get("type"),
                "type_title": data.get("type_title"),
            }

            # Add context from general section
            if ioc_type == "ip":
                raw_data["asn"] = data.get("asn")
                raw_data["country_name"] = data.get("country_name")
                raw_data["city"] = data.get("city")

            if ioc_type == "domain":
                raw_data["alexa"] = data.get("alexa")
                raw_data["whois"] = data.get("whois", "")[:300]

            # Include top 5 pulse summaries
            if pulses:
                raw_data["top_pulses"] = [
                    {
                        "name": p.get("name"),
                        "description": (p.get("description") or "")[:200],
                        "tags": p.get("tags", [])[:5],
                        "created": p.get("created"),
                        "adversary": p.get("adversary"),
                        "targeted_countries": p.get("targeted_countries", []),
                    }
                    for p in pulses[:5]
                ]

            return SourceResult(
                source=self.name,
                found=True,
                malicious=is_malicious,
                score=float(score),
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("AlienVault OTX HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("AlienVault OTX query failed: %s", e)
            return self._error_result(str(e))
