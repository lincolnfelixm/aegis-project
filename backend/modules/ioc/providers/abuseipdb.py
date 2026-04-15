"""AbuseIPDB provider.

Free tier: 1,000 requests/day.
Docs: https://docs.abuseipdb.com/
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)


class AbuseIPDBProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "abuseipdb"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        api_key = settings.abuseipdb_api_key
        if not api_key:
            return self._error_result("API key not configured")

        url = "https://api.abuseipdb.com/api/v2/check"
        headers = {"Key": api_key, "Accept": "application/json"}
        params = {"ipAddress": value, "maxAgeInDays": 90, "verbose": ""}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, headers=headers, params=params)

                if resp.status_code == 429:
                    return self._error_result("Rate limit exceeded (1000 req/day free tier)")

                resp.raise_for_status()
                data = resp.json().get("data", {})

            abuse_score = data.get("abuseConfidenceScore", 0)
            total_reports = data.get("totalReports", 0)
            is_malicious = abuse_score >= 25

            raw_data = {
                "abuse_confidence_score": abuse_score,
                "total_reports": total_reports,
                "num_distinct_users": data.get("numDistinctUsers", 0),
                "country_code": data.get("countryCode"),
                "isp": data.get("isp"),
                "domain": data.get("domain"),
                "usage_type": data.get("usageType"),
                "is_tor": data.get("isTor", False),
                "is_whitelisted": data.get("isWhitelisted", False),
                "last_reported_at": data.get("lastReportedAt"),
            }

            # Include up to 5 most recent report categories
            reports = data.get("reports", [])
            if reports:
                raw_data["recent_categories"] = [
                    r.get("categories", []) for r in reports[:5]
                ]

            return SourceResult(
                source=self.name,
                found=True,
                malicious=is_malicious,
                score=float(abuse_score),
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("AbuseIPDB HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("AbuseIPDB query failed: %s", e)
            return self._error_result(str(e))
