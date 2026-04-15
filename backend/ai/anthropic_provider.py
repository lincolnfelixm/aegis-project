"""Anthropic Claude AI Provider — cloud inference via the Anthropic API."""

import logging
from typing import AsyncIterator

import anthropic

from ai.provider import AIProvider
from config import settings

logger = logging.getLogger(__name__)


class AnthropicProvider(AIProvider):
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        max_tokens: int = None,
    ):
        self._api_key = api_key or settings.anthropic_api_key
        self._model = model or settings.anthropic_model
        self._max_tokens = max_tokens or settings.anthropic_max_tokens
        self._client = anthropic.AsyncAnthropic(api_key=self._api_key) if self._api_key else None

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = None,
    ) -> str:
        """Generate completion using the Anthropic Messages API."""
        if not self._client:
            raise RuntimeError("Anthropic API key not configured")

        message = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message},
            ],
        )
        return message.content[0].text

    async def stream(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = None,
    ) -> AsyncIterator[str]:
        """Stream completion using the Anthropic Messages API."""
        if not self._client:
            raise RuntimeError("Anthropic API key not configured")

        async with self._client.messages.stream(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message},
            ],
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def is_available(self) -> bool:
        """Check if the Anthropic API is reachable."""
        if not self._client:
            return False
        try:
            # Quick test with minimal tokens
            message = await self._client.messages.create(
                model=self._model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception as e:
            logger.warning("Anthropic availability check failed: %s", e)
            return False

    async def close(self):
        if self._client:
            await self._client.close()
