"""Base class for all OSINT enrichment providers."""

from abc import ABC, abstractmethod
from typing import Set

from modules.ioc.schemas import SourceResult


class OSINTProvider(ABC):
    """Abstract base for OSINT enrichment providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name (e.g., 'virustotal', 'abuseipdb')."""
        ...

    @property
    @abstractmethod
    def supported_types(self) -> Set[str]:
        """Set of IoC types this provider supports (e.g., {'ip', 'domain', 'hash_sha256'})."""
        ...

    @abstractmethod
    async def query(self, ioc_type: str, value: str) -> SourceResult:
        """
        Query this provider for the given IoC.
        Must always return a SourceResult, even on failure (with error field set).
        """
        ...

    def supports(self, ioc_type: str) -> bool:
        """Check if this provider supports the given IoC type."""
        return ioc_type in self.supported_types

    def _error_result(self, error_msg: str) -> SourceResult:
        """Helper to create an error result."""
        return SourceResult(
            source=self.name,
            found=False,
            malicious=False,
            score=None,
            raw_data={},
            error=error_msg,
        )
