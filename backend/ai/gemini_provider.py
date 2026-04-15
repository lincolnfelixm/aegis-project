"""Google Gemini AI Provider — cloud inference via the Google GenAI SDK."""

import logging
from typing import AsyncIterator

from google import genai
from google.genai import types

from ai.provider import AIProvider
from config import settings

logger = logging.getLogger(__name__)


class GeminiProvider(AIProvider):
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        max_tokens: int = None,
    ):
        self._api_key = api_key or settings.gemini_api_key
        self._model = model or settings.gemini_model
        self._max_tokens = max_tokens or settings.anthropic_max_tokens
        self._client = genai.Client(api_key=self._api_key) if self._api_key else None

    @property
    def provider_name(self) -> str:
        return "gemini"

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
            raise RuntimeError("Gemini API key not configured")

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
                max_output_tokens=max_tokens or self._max_tokens,
            ),
        )
        return response.text

    async def stream(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = None,
    ) -> AsyncIterator[str]:
        if not self._client:
            raise RuntimeError("Gemini API key not configured")

        async for chunk in self._client.aio.models.generate_content_stream(
            model=self._model,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
                max_output_tokens=max_tokens or self._max_tokens,
            ),
        ):
            if chunk.text:
                yield chunk.text

    async def is_available(self) -> bool:
        if not self._client:
            return False
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents="ping",
                config=types.GenerateContentConfig(max_output_tokens=10),
            )
            return True
        except Exception as e:
            logger.warning("Gemini availability check failed: %s", e)
            return False

    async def close(self):
        pass
