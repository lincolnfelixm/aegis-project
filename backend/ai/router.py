"""AI Router — intelligent task-based routing between local and cloud providers."""

import logging
from typing import Dict, Optional, Tuple

from ai.provider import AIProvider
from ai.ollama_provider import OllamaProvider
from ai.anthropic_provider import AnthropicProvider
from config import settings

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

    def __init__(self) -> None:
        self.ollama = OllamaProvider()
        self.anthropic = AnthropicProvider()
        self._ollama_available: Optional[bool] = None

    async def route(self, task_type: str) -> Tuple[AIProvider, str, str]:
        """
        Route a task to the best available provider.

        Args:
            task_type: The type of task (e.g., 'triage', 'severity_classify')

        Returns:
            Tuple of (provider_instance, provider_name, model_name)

        Raises:
            RuntimeError: If no AI provider is available.
        """
        strategy = settings.ai_routing_strategy

        if strategy == "cloud_only":
            if not self.anthropic._api_key:
                raise RuntimeError("Cloud-only mode requires ANTHROPIC_API_KEY to be set")
            return self.anthropic, self.anthropic.provider_name, self.anthropic.model_name

        if strategy == "local_only":
            if not await self._check_ollama():
                raise RuntimeError(
                    f"Local-only mode but Ollama is unavailable. "
                    f"Ensure Ollama is running at {settings.ollama_base_url} "
                    f"with model '{settings.ollama_model}' loaded."
                )
            return self.ollama, self.ollama.provider_name, self.ollama.model_name

        # local_first strategy
        if task_type in LOCAL_TASKS:
            if await self._check_ollama():
                logger.info("Routing '%s' to Ollama (local — simple task)", task_type)
                return self.ollama, self.ollama.provider_name, self.ollama.model_name
            if self.anthropic._api_key:
                logger.info("Ollama unavailable, falling back to Anthropic for '%s'", task_type)
                return self.anthropic, self.anthropic.provider_name, self.anthropic.model_name

        if task_type in CLOUD_TASKS:
            if self.anthropic._api_key:
                logger.info("Routing '%s' to Anthropic (cloud — complex task)", task_type)
                return self.anthropic, self.anthropic.provider_name, self.anthropic.model_name
            if await self._check_ollama():
                logger.info("No Anthropic key, falling back to Ollama for '%s'", task_type)
                return self.ollama, self.ollama.provider_name, self.ollama.model_name

        # Default fallback chain
        if await self._check_ollama():
            return self.ollama, self.ollama.provider_name, self.ollama.model_name
        if self.anthropic._api_key:
            return self.anthropic, self.anthropic.provider_name, self.anthropic.model_name

        raise RuntimeError(
            "No AI provider available. Configure either:\n"
            "  - Ollama: ensure it's running at OLLAMA_BASE_URL with the target model\n"
            "  - Anthropic: set ANTHROPIC_API_KEY in your .env file"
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
            "routing_strategy": settings.ai_routing_strategy,
            "ollama": {
                "available": ollama_ok,
                "model": self.ollama.model_name,
                "base_url": settings.ollama_base_url,
            },
            "anthropic": {
                "configured": bool(self.anthropic._api_key),
                "model": self.anthropic.model_name,
            },
        }

    async def close(self) -> None:
        """Shutdown all provider connections."""
        await self.ollama.close()
        await self.anthropic.close()


# Singleton instance
_router: Optional[AIRouter] = None


def get_ai_router() -> AIRouter:
    """FastAPI dependency to get the AI router singleton."""
    global _router
    if _router is None:
        _router = AIRouter()
    return _router
