"""OpenAI (ChatGPT) AI Provider — cloud inference via the OpenAI API."""

import logging
from typing import AsyncIterator

import openai

from ai.provider import AIProvider
from config import settings

logger = logging.getLogger(__name__)


class OpenAIProvider(AIProvider):
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        max_tokens: int = None,
    ):
        self._api_key = api_key or settings.openai_api_key
        self._model = model or settings.openai_model
        self._max_tokens = max_tokens or settings.anthropic_max_tokens
        self._client = openai.AsyncOpenAI(api_key=self._api_key) if self._api_key else None

    @property
    def provider_name(self) -> str:
        return "openai"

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
        if not self._client:
            raise RuntimeError("OpenAI API key not configured")

        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return response.choices[0].message.content

    async def stream(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = None,
    ) -> AsyncIterator[str]:
        if not self._client:
            raise RuntimeError("OpenAI API key not configured")

        stream = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens or self._max_tokens,
            temperature=temperature,
            stream=True,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    async def is_available(self) -> bool:
        if not self._client:
            return False
        try:
            await self._client.chat.completions.create(
                model=self._model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception as e:
            logger.warning("OpenAI availability check failed: %s", e)
            return False

    async def close(self):
        if self._client:
            await self._client.close()
