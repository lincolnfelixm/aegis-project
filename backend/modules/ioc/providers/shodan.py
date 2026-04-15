"""Shodan InternetDB provider.

Free, no API key required.
Docs: https://internetdb.shodan.io/
"""

import logging
from typing import Set

import httpx

from modules.ioc.schemas import SourceResult
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)


class ShodanInternetDBProvider(OSINTProvider):
    @property
    def name(self) -> str:
        return "shodan_internetdb"

    @property
    def supported_types(self) -> Set[str]:
        return {"ip"}

    async def query(self, ioc_type: str, value: str) -> SourceResult:
        url = f"https://internetdb.shodan.io/{value}"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)

                if resp.status_code == 404:
                    return SourceResult(
                        source=self.name,
                        found=False,
                        malicious=False,
                        score=0.0,
                        raw_data={"status": "not_found"},
                    )

                resp.raise_for_status()
                data = resp.json()

            ports = data.get("ports", [])
            vulns = data.get("vulns", [])
            hostnames = data.get("hostnames", [])
            tags = data.get("tags", [])
            cpes = data.get("cpes", [])

            # Score based on open ports and known vulnerabilities
            score = 0.0
            if vulns:
                score = min(len(vulns) * 15, 100)
            elif len(ports) > 10:
                score = 40.0
            elif ports:
                score = 15.0

            is_malicious = len(vulns) > 0 or "honeypot" in tags

            raw_data = {
                "ports": ports,
                "vulns": vulns,
                "hostnames": hostnames,
                "tags": tags,
                "cpes": cpes,
                "open_port_count": len(ports),
                "vuln_count": len(vulns),
            }

            return SourceResult(
                source=self.name,
                found=True,
                malicious=is_malicious,
                score=score,
                raw_data=raw_data,
            )

        except httpx.HTTPStatusError as e:
            logger.warning("Shodan InternetDB HTTP error: %s", e)
            return self._error_result(f"HTTP {e.response.status_code}")
        except Exception as e:
            logger.error("Shodan InternetDB query failed: %s", e)
            return self._error_result(str(e))
