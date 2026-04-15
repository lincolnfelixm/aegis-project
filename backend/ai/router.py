"""AI Router — intelligent task-based routing between local and cloud providers."""

import logging
from typing import Dict, Optional, Tuple

from ai.provider import AIProvider
from ai.ollama_provider import OllamaProvider
from ai.anthropic_provider import AnthropicProvider
from ai.openai_provider import OpenAIProvider
from ai.gemini_provider import GeminiProvider
import config

logger = logging.getLogger(__name__)

# Tasks that can run locally (fast, simple extraction/classification)
LOCAL_TASKS = frozenset({
    "severity_classify",
    "ioc_extract",
    "mitre_map",
    "log_parse",
    "log_explain",
})

# Tasks that benefit from cloud (complex reasoning, long generation)
CLOUD_TASKS = frozenset({
    "triage",
    "rule_generate",
    "report_generate",
    "playbook_generate",
    "executive_summary",
})


class AIRouter:
    """Routes AI tasks to the appropriate provider based on complexity and availability."""

    CLOUD_PROVIDERS = ("anthropic", "openai", "gemini")

    def __init__(self) -> None:
        self.ollama = OllamaProvider()
        self.anthropic = AnthropicProvider()
        self.openai = OpenAIProvider()
        self.gemini = GeminiProvider()
        self._ollama_available: Optional[bool] = None

    def _get_cloud_provider(self) -> Tuple[AIProvider, bool]:
        """Return the active cloud provider and whether it has an API key configured."""
        name = config.settings.ai_cloud_provider
        if name == "openai":
            return self.openai, bool(self.openai._api_key)
        if name == "gemini":
            return self.gemini, bool(self.gemini._api_key)
        return self.anthropic, bool(self.anthropic._api_key)

    async def route(self, task_type: str) -> Tuple[AIProvider, str, str]:
        """
        Route a task to the best available provider.

        Returns:
            Tuple of (provider_instance, provider_name, model_name)

        Raises:
            RuntimeError: If no AI provider is available.
        """
        strategy = config.settings.ai_routing_strategy
        cloud, cloud_ready = self._get_cloud_provider()

        if strategy == "cloud_only":
            if not cloud_ready:
                raise RuntimeError(
                    f"Cloud-only mode requires an API key for {cloud.provider_name}"
                )
            return cloud, cloud.provider_name, cloud.model_name

        if strategy == "local_only":
            if not await self._check_ollama():
                raise RuntimeError(
                    f"Local-only mode but Ollama is unavailable. "
                    f"Ensure Ollama is running at {config.settings.ollama_base_url} "
                    f"with model '{config.settings.ollama_model}' loaded."
                )
            return self.ollama, self.ollama.provider_name, self.ollama.model_name

        # local_first strategy
        if task_type in LOCAL_TASKS:
            if await self._check_ollama():
                logger.info("Routing '%s' to Ollama (local — simple task)", task_type)
                return self.ollama, self.ollama.provider_name, self.ollama.model_name
            if cloud_ready:
                logger.info("Ollama unavailable, falling back to %s for '%s'", cloud.provider_name, task_type)
                return cloud, cloud.provider_name, cloud.model_name

        if task_type in CLOUD_TASKS:
            if cloud_ready:
                logger.info("Routing '%s' to %s (cloud — complex task)", task_type, cloud.provider_name)
                return cloud, cloud.provider_name, cloud.model_name
            if await self._check_ollama():
                logger.info("No cloud key, falling back to Ollama for '%s'", task_type)
                return self.ollama, self.ollama.provider_name, self.ollama.model_name

        # Default fallback chain
        if await self._check_ollama():
            return self.ollama, self.ollama.provider_name, self.ollama.model_name
        if cloud_ready:
            return cloud, cloud.provider_name, cloud.model_name

        raise RuntimeError(
            "No AI provider available. Configure either:\n"
            "  - Ollama: ensure it's running at OLLAMA_BASE_URL with the target model\n"
            "  - Cloud: set an API key for your chosen cloud provider in Settings"
        )

    async def _check_ollama(self) -> bool:
        """Check Ollama availability with result caching."""
        if self._ollama_available is None:
            self._ollama_available = await self.ollama.is_available()
        return self._ollama_available

    def invalidate_cache(self) -> None:
        """Force re-check of provider availability on next route() call."""
        self._ollama_available = None

    async def get_status(self) -> Dict:
        """Return status of all providers for health endpoint."""
        ollama_ok = await self.ollama.is_available()
        self._ollama_available = ollama_ok  # refresh cache

        return {
            "routing_strategy": config.settings.ai_routing_strategy,
            "active_cloud_provider": config.settings.ai_cloud_provider,
            "ollama": {
                "available": ollama_ok,
                "model": self.ollama.model_name,
                "base_url": config.settings.ollama_base_url,
            },
            "anthropic": {
                "configured": bool(self.anthropic._api_key),
                "model": self.anthropic.model_name,
            },
            "openai": {
                "configured": bool(self.openai._api_key),
                "model": self.openai.model_name,
            },
            "gemini": {
                "configured": bool(self.gemini._api_key),
                "model": self.gemini.model_name,
            },
        }

    async def close(self) -> None:
        """Shutdown all provider connections."""
        await self.ollama.close()
        await self.anthropic.close()
        await self.openai.close()
        await self.gemini.close()


# Singleton instance
_router: Optional[AIRouter] = None


def get_ai_router() -> AIRouter:
    """FastAPI dependency to get the AI router singleton."""
    global _router
    if _router is None:
        _router = AIRouter()
    return _router


def reset_ai_router() -> None:
    """Destroy the singleton so it's re-created with fresh config on next access."""
    global _router
    _router = None
