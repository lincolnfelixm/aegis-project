"""Business logic for IoC Enrichment — orchestrates parallel OSINT queries."""

import asyncio
import hashlib
import ipaddress
import logging
import re
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.cache import cache_get, cache_set
from modules.ioc.models import IoCLookup
from modules.ioc.schemas import IoCRequest, IoCResponse, SourceResult
from modules.ioc.providers import ALL_PROVIDERS
from modules.ioc.providers.base import OSINTProvider

logger = logging.getLogger(__name__)

# TTL by indicator type (seconds)
CACHE_TTL = {
    "ip": 3600,            # 1 hour
    "domain": 7200,        # 2 hours
    "url": 1800,           # 30 min
    "hash_md5": 86400,     # 24 hours
    "hash_sha1": 86400,
    "hash_sha256": 86400,
    "email": 86400,
}

# Provider weights for confidence scoring (higher = more trusted)
PROVIDER_WEIGHTS = {
    "virustotal": 1.5,
    "abuseipdb": 1.3,
    "shodan_internetdb": 0.8,
    "urlhaus": 1.4,
    "greynoise": 1.0,
    "ipinfo": 0.3,          # Enrichment only, low threat signal
    "alienvault_otx": 1.0,
}


def detect_ioc_type(value: str) -> str:
    """Auto-detect the IoC type from its value."""
    value = value.strip()

    # Hash detection by length
    if re.match(r"^[a-fA-F0-9]{64}$", value):
        return "hash_sha256"
    if re.match(r"^[a-fA-F0-9]{40}$", value):
        return "hash_sha1"
    if re.match(r"^[a-fA-F0-9]{32}$", value):
        return "hash_md5"

    # Email
    if re.match(r"^[^@]+@[^@]+\.[^@]+$", value):
        return "email"

    # URL
    if re.match(r"^https?://", value):
        return "url"

    # IP (v4 or v6)
    try:
        ipaddress.ip_address(value)
        return "ip"
    except ValueError:
        pass

    # Default: treat as domain (supports subdomains with hyphens)
    if re.match(r"^([a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$", value):
        return "domain"

    return "unknown"


def _cache_key(ioc_type: str, value: str) -> str:
    return f"ioc:{ioc_type}:{hashlib.sha256(value.encode()).hexdigest()[:16]}"


class IoCService:
    def __init__(self, db: AsyncSession):
        self.db = db
        # Instantiate all providers
        self._providers: list[OSINTProvider] = [P() for P in ALL_PROVIDERS]

    async def enrich(self, request: IoCRequest) -> IoCResponse:
        """Enrich a single IoC from all available OSINT sources in parallel."""
        value = request.value.strip()
        ioc_type = request.type or detect_ioc_type(value)

        # Check cache first
        cache_key = _cache_key(ioc_type, value)
        try:
            cached = await cache_get(cache_key)
            if cached:
                logger.info("Cache hit for %s (%s)", value, ioc_type)
                return IoCResponse(**cached)
        except Exception as e:
            logger.warning("Cache read failed (continuing without cache): %s", e)

        # Filter providers that support this IoC type
        applicable = [p for p in self._providers if p.supports(ioc_type)]
        logger.info(
            "Enriching %s (%s) with %d providers: %s",
            value, ioc_type, len(applicable),
            [p.name for p in applicable],
        )

        # Query all applicable providers in parallel
        tasks = [self._safe_query(p, ioc_type, value) for p in applicable]
        sources: list[SourceResult] = await asyncio.gather(*tasks)

        # Calculate weighted confidence score
        confidence = self._calculate_confidence(sources)

        # Persist to database
        lookup = IoCLookup(
            indicator_type=ioc_type,
            indicator_value=value,
            enrichment_data={"sources": [s.model_dump() for s in sources]},
            confidence_score=confidence,
        )
        self.db.add(lookup)
        await self.db.flush()

        response = IoCResponse(
            id=lookup.id,
            indicator_type=ioc_type,
            indicator_value=value,
            confidence_score=confidence,
            sources=sources,
            enrichment_data=lookup.enrichment_data,
            created_at=lookup.created_at,
        )

        # Cache result
        ttl = CACHE_TTL.get(ioc_type, 3600)
        try:
            await cache_set(cache_key, response.model_dump(mode="json"), ttl=ttl)
        except Exception as e:
            logger.warning("Cache write failed: %s", e)

        return response

    async def _safe_query(self, provider: OSINTProvider, ioc_type: str, value: str) -> SourceResult:
        """Query a provider with timeout and error handling — never raises."""
        try:
            return await asyncio.wait_for(
                provider.query(ioc_type, value),
                timeout=20.0,
            )
        except asyncio.TimeoutError:
            logger.warning("Provider %s timed out for %s", provider.name, value)
            return SourceResult(
                source=provider.name,
                found=False,
                malicious=False,
                score=None,
                raw_data={},
                error="Request timed out",
            )
        except Exception as e:
            logger.error("Provider %s failed for %s: %s", provider.name, value, e)
            return SourceResult(
                source=provider.name,
                found=False,
                malicious=False,
                score=None,
                raw_data={},
                error=str(e),
            )

    def _calculate_confidence(self, sources: list[SourceResult]) -> float:
        """Calculate weighted confidence score from all source results."""
        if not sources:
            return 0.0

        total_weight = 0.0
        weighted_score = 0.0
        malicious_weight = 0.0
        found_weight = 0.0

        for s in sources:
            weight = PROVIDER_WEIGHTS.get(s.source, 1.0)

            if s.found:
                found_weight += weight

                if s.malicious:
                    malicious_weight += weight

                if s.score is not None:
                    weighted_score += s.score * weight
                    total_weight += weight

        if found_weight == 0:
            return 0.0

        # Weighted average score (from providers that returned a score)
        avg_score = (weighted_score / total_weight) if total_weight > 0 else 0.0

        # Weighted consensus (% of providers flagging as malicious)
        consensus = (malicious_weight / found_weight) * 100

        # Final: 60% consensus + 40% average score
        final = consensus * 0.6 + avg_score * 0.4
        return round(min(final, 100.0), 2)
