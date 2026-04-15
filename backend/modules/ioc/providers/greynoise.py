"""GreyNoise Community API provider.

Free tier: community endpoint (limited data).
Docs: https://docs.greynoise.io/reference/get_v3-community-ip
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)


class GreyNoiseProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "greynoise"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        api_key = settings.greynoise_api_key
        url = f"https://api.greynoise.io/v3/community/{value}"
        headers = {}
        if api_key:
            headers["key"] = api_key

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, headers=headers)

                if resp.status_code == 404:
                    return SourceResult(
                        source=self.name,
                        found=False,
                        malicious=False,
                        score=0.0,
                        raw_data={"status": "not_observed"},
                    )

                if resp.status_code == 429:
                    return self._error_result("Rate limit exceeded")

                resp.raise_for_status()
                data = resp.json()

            classification = data.get("classification", "unknown")
            noise = data.get("noise", False)
            riot = data.get("riot", False)

            # Classification: malicious, benign, unknown
            is_malicious = classification == "malicious"

            score = 0.0
            if classification == "malicious":
                score = 80.0
            elif classification == "benign" or riot:
                score = 5.0
            elif noise:
                score = 30.0

            raw_data = {
                "classification": classification,
                "noise": noise,
                "riot": riot,
                "name": data.get("name", ""),
                "message": data.get("message", ""),
                "link": data.get("link", ""),
                "last_seen": data.get("last_seen", ""),
            }

            return SourceResult(
                source=self.name,
                found=True,
                malicious=is_malicious,
                score=score,
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("GreyNoise HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("GreyNoise query failed: %s", e)
            return self._error_result(str(e))
