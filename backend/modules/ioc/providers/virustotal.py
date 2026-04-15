"""VirusTotal API v3 provider.

Free tier: 4 requests/minute, 500 requests/day.
Docs: https://docs.virustotal.com/reference/overview
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)

# Map our IoC types to VT API endpoints
VT_ENDPOINTS = {
    "ip": "ip_addresses",
    "domain": "domains",
    "url": "urls",
    "hash_md5": "files",
    "hash_sha1": "files",
    "hash_sha256": "files",
}


class VirusTotalProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "virustotal"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip", "domain", "url", "hash_md5", "hash_sha1", "hash_sha256"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        api_key = settings.virustotal_api_key
        if not api_key:
            return self._error_result("API key not configured")

        endpoint = VT_ENDPOINTS.get(ioc_type)
        if not endpoint:
            return self._error_result(f"Unsupported type: {ioc_type}")

        # URLs need to be base64-encoded per VT API v3
        lookup_value = value
        if ioc_type == "url":
            import base64
            url_id = base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")
            lookup_value = url_id

        url = f"https://www.virustotal.com/api/v3/{endpoint}/{lookup_value}"
        headers = {"x-apikey": api_key}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url, headers=headers)

                if resp.status_code == 404:
                    return SourceResult(
                        source=self.name,
                        found=False,
                        malicious=False,
                        score=0.0,
                        raw_data={"status": "not_found"},
                    )

                if resp.status_code == 429:
                    return self._error_result("Rate limit exceeded (4 req/min free tier)")

                resp.raise_for_status()
                data = resp.json()

            attrs = data.get("data", {}).get("attributes", {})
            stats = attrs.get("last_analysis_stats", {})

            malicious_count = stats.get("malicious", 0)
            suspicious_count = stats.get("suspicious", 0)
            total = sum(stats.values()) if stats else 1

            # Score: percentage of engines flagging as malicious/suspicious
            score = ((malicious_count + suspicious_count) / max(total, 1)) * 100
            is_malicious = malicious_count > 0

            # Extract useful context
            raw_data = {
                "analysis_stats": stats,
                "reputation": attrs.get("reputation"),
                "tags": attrs.get("tags", []),
            }

            # IP-specific fields
            if ioc_type == "ip":
                raw_data["as_owner"] = attrs.get("as_owner")
                raw_data["country"] = attrs.get("country")
                raw_data["network"] = attrs.get("network")

            # Domain-specific
            if ioc_type == "domain":
                raw_data["registrar"] = attrs.get("registrar")
                raw_data["creation_date"] = attrs.get("creation_date")
                raw_data["whois"] = attrs.get("whois", "")[:500]

            # File/hash-specific
            if ioc_type.startswith("hash_"):
                raw_data["type_description"] = attrs.get("type_description")
                raw_data["size"] = attrs.get("size")
                raw_data["meaningful_name"] = attrs.get("meaningful_name")
                raw_data["names"] = attrs.get("names", [])[:5]
                raw_data["sha256"] = attrs.get("sha256")

            return SourceResult(
                source=self.name,
                found=True,
                malicious=is_malicious,
                score=round(score, 2),
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("VirusTotal HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("VirusTotal query failed: %s", e)
            return self._error_result(str(e))
