"""Universal AI Model Gateway.

Discovers, registers and routes requests to configured providers.
"""

from typing import Any, Optional

from app.core.config import get_settings
from app.providers.base import BaseProvider, ChatCompletionRequest, ChatCompletionResponse, ModelInfo
from app.providers.openai_compatible import OpenAICompatibleProvider


class ModelGateway:
    """Central registry and router for AI providers."""

    def __init__(self):
        self._providers: dict[str, BaseProvider] = {}
        self._models_cache: dict[str, ModelInfo] = {}
        self._initialized = False

    def register(self, provider: BaseProvider) -> None:
        self._providers[provider.name] = provider

    async def initialize(self) -> dict[str, Any]:
        """Auto-discover and register providers based on available credentials."""
        settings = get_settings()
        results = {}

        if settings.openai_api_key:
            p = OpenAICompatibleProvider(
                api_key=settings.openai_api_key,
                base_url="https://api.openai.com/v1",
                provider_name="openai",
            )
            self.register(p)
            results["openai"] = await p.health_check()

        if settings.openrouter_api_key:
            p = OpenAICompatibleProvider(
                api_key=settings.openrouter_api_key,
                base_url="https://openrouter.ai/api/v1",
                provider_name="openrouter",
            )
            self.register(p)
            results["openrouter"] = await p.health_check()

        if settings.ollama_base_url:
            p = OpenAICompatibleProvider(
                api_key="ollama",  # Ollama often ignores key
                base_url=f"{settings.ollama_base_url.rstrip('/')}/v1",
                provider_name="ollama",
            )
            self.register(p)
            results["ollama"] = await p.health_check()

        # Anthropic and Gemini adapters can be added later (native SDKs preferred)
        self._initialized = True
        return results

    def list_providers(self) -> list[str]:
        return list(self._providers.keys())

    async def list_all_models(self) -> list[ModelInfo]:
        all_models: list[ModelInfo] = []
        for provider in self._providers.values():
            try:
                models = await provider.list_models()
                all_models.extend(models)
                for m in models:
                    self._models_cache[f"{m.provider}:{m.model_id}"] = m
            except Exception:
                continue
        return all_models

    def get_provider(self, name: str) -> Optional[BaseProvider]:
        return self._providers.get(name)

    async def chat(
        self,
        provider_name: str,
        request: ChatCompletionRequest,
    ) -> ChatCompletionResponse:
        provider = self._providers.get(provider_name)
        if not provider:
            raise ValueError(f"Provider '{provider_name}' is not registered or configured")
        return await provider.chat_completion(request)

    async def health(self) -> dict[str, Any]:
        results = {}
        for name, provider in self._providers.items():
            results[name] = await provider.health_check()
        return {
            "initialized": self._initialized,
            "providers": results,
        }


# Global singleton
gateway = ModelGateway()
