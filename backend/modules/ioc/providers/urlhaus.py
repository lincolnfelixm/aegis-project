"""URLhaus / MalwareBazaar / ThreatFox provider (abuse.ch).

Free Auth-Key required (obtain from https://auth.abuse.ch/).
Docs:
  - https://urlhaus-api.abuse.ch/
  - https://bazaar.abuse.ch/api/
  - https://threatfox-api.abuse.ch/
"""

import logging
from typing import Set

import httpx

from config import settings
from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)


class URLhausProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "urlhaus"

    @property
    def supported_types(self) -> Set[str]:
        return {"url", "domain", "ip", "hash_md5", "hash_sha256"}

    def _get_auth_headers(self) -> dict:
        """Return the Auth-Key header required by abuse.ch APIs."""
        return {"Auth-Key": settings.abusech_auth_key}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        if not settings.abusech_auth_key:
            return self._error_result("API key not configured (set ABUSECH_AUTH_KEY)")

        try:
            if ioc_type == "url":
                return await self._query_urlhaus_url(value)
            elif ioc_type in ("domain", "ip"):
                return await self._query_urlhaus_host(value)
            elif ioc_type in ("hash_md5", "hash_sha256"):
                return await self._query_malware_bazaar(ioc_type, value)
            else:
                return self._error_result(f"Unsupported type: {ioc_type}")
        except Exception as e:
            logger.error("URLhaus query failed: %s", e)
            return self._error_result(str(e))

    async def _query_urlhaus_url(self, url_value: str) -> SourceResult:
        """Query URLhaus for a specific URL."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://urlhaus-api.abuse.ch/v1/url/",
                headers=self._get_auth_headers(),
                data={"url": url_value},
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("query_status") == "no_results":
            return SourceResult(source=self.name, found=False, malicious=False, score=0.0, raw_data={})

        threat = data.get("threat", "")
        url_status = data.get("url_status", "")
        is_malicious = url_status in ("online", "offline")  # If listed at all, it's bad

        raw_data = {
            "url_status": url_status,
            "threat": threat,
            "tags": data.get("tags", []),
            "date_added": data.get("date_added"),
            "reporter": data.get("reporter"),
            "blacklists": data.get("blacklists", {}),
        }

        # Include payload info if available
        payloads = data.get("payloads", [])
        if payloads:
            raw_data["payloads"] = [
                {
                    "filename": p.get("filename"),
                    "file_type": p.get("file_type"),
                    "signature": p.get("signature"),
                    "sha256": p.get("response_sha256"),
                }
                for p in payloads[:5]
            ]

        score = 90.0 if is_malicious else 0.0

        return SourceResult(
            source=self.name,
            found=True,
            malicious=is_malicious,
            score=score,
            raw_data=raw_data,
        )

    async def _query_urlhaus_host(self, host: str) -> SourceResult:
        """Query URLhaus for a domain or IP host."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://urlhaus-api.abuse.ch/v1/host/",
                headers=self._get_auth_headers(),
                data={"host": host},
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("query_status") == "no_results":
            return SourceResult(source=self.name, found=False, malicious=False, score=0.0, raw_data={})

        url_count = data.get("url_count", 0)
        urls_online = data.get("urls_online", 0)
        is_malicious = urls_online > 0 or url_count > 0

        raw_data = {
            "url_count": url_count,
            "urls_online": urls_online,
            "blacklists": data.get("blacklists", {}),
        }

        # Include recent URLs
        urls = data.get("urls", [])
        if urls:
            raw_data["recent_urls"] = [
                {
                    "url": u.get("url"),
                    "url_status": u.get("url_status"),
                    "threat": u.get("threat"),
                    "date_added": u.get("date_added"),
                }
                for u in urls[:5]
            ]

        score = min(url_count * 20, 100) if is_malicious else 0.0

        return SourceResult(
            source=self.name,
            found=True,
            malicious=is_malicious,
            score=score,
            raw_data=raw_data,
        )

    async def _query_malware_bazaar(self, ioc_type: str, value: str) -> SourceResult:
        """Query MalwareBazaar for a file hash."""
        hash_type = "sha256_hash" if ioc_type == "hash_sha256" else "md5_hash"

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://mb-api.abuse.ch/api/v1/",
                headers=self._get_auth_headers(),
                data={"query": "get_info", hash_type: value},
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("query_status") == "hash_not_found":
            return SourceResult(source=self.name, found=False, malicious=False, score=0.0, raw_data={})

        sample_data = data.get("data", [{}])[0] if data.get("data") else {}

        raw_data = {
            "file_name": sample_data.get("file_name"),
            "file_type": sample_data.get("file_type"),
            "file_size": sample_data.get("file_size"),
            "signature": sample_data.get("signature"),
            "tags": sample_data.get("tags", []),
            "sha256_hash": sample_data.get("sha256_hash"),
            "md5_hash": sample_data.get("md5_hash"),
            "first_seen": sample_data.get("first_seen"),
            "delivery_method": sample_data.get("delivery_method"),
            "intelligence": sample_data.get("intelligence", {}),
        }

        return SourceResult(
            source=self.name,
            found=True,
            malicious=True,  # If in MalwareBazaar, it's malware
            score=95.0,
            raw_data=raw_data,
        )
