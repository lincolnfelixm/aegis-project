"""Abstract AI Provider interface — all providers implement this contract."""

from abc import ABC, abstractmethod
from typing import AsyncIterator


class AIProvider(ABC):
    """Base class for AI providers (Ollama, Anthropic, etc.)."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier (e.g., 'ollama', 'anthropic')."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model being used."""
        ...

    @abstractmethod
    async def complete(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a complete response (non-streaming)."""
        ...

    @abstractmethod
    async def stream(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Generate a streaming response (yields text chunks)."""
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is reachable and functional."""
        ...
