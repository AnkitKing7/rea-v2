"""OpenAI-compatible provider (OpenAI, OpenRouter, local OpenAI-format endpoints)."""

import uuid
from typing import Any, Optional

import httpx

from app.providers.base import (
    BaseProvider,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ModelCapability,
    ModelInfo,
)


class OpenAICompatibleProvider(BaseProvider):
    name = "openai_compatible"
    display_name = "OpenAI Compatible"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.openai.com/v1",
        provider_name: str = "openai",
        **kwargs,
    ):
        super().__init__(api_key=api_key, base_url=base_url, **kwargs)
        self.name = provider_name
        self.display_name = provider_name.title()
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {api_key}" if api_key else "",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )

    async def list_models(self) -> list[ModelInfo]:
        try:
            resp = await self._client.get("/models")
            resp.raise_for_status()
            data = resp.json()
            models = []
            for m in data.get("data", []):
                mid = m.get("id", "")
                models.append(
                    ModelInfo(
                        provider=self.name,
                        model_id=mid,
                        display_name=mid,
                        capabilities=[ModelCapability.TEXT, ModelCapability.STREAMING],
                    )
                )
            return models
        except Exception:
            # Fallback known models if /models is restricted
            return [
                ModelInfo(
                    provider=self.name,
                    model_id="gpt-4o",
                    display_name="GPT-4o",
                    context_window=128000,
                    capabilities=[
                        ModelCapability.TEXT,
                        ModelCapability.VISION,
                        ModelCapability.TOOLS,
                        ModelCapability.STREAMING,
                        ModelCapability.CODE,
                    ],
                ),
                ModelInfo(
                    provider=self.name,
                    model_id="gpt-4o-mini",
                    display_name="GPT-4o Mini",
                    context_window=128000,
                    capabilities=[
                        ModelCapability.TEXT,
                        ModelCapability.VISION,
                        ModelCapability.TOOLS,
                        ModelCapability.STREAMING,
                    ],
                ),
            ]

    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in request.messages
            ],
            "temperature": request.temperature,
            "stream": False,
        }
        if request.max_tokens:
            payload["max_tokens"] = request.max_tokens
        if request.tools:
            payload["tools"] = request.tools

        resp = await self._client.post("/chat/completions", json=payload)
        resp.raise_for_status()
        data = resp.json()

        choice = data["choices"][0]
        message = choice.get("message", {})
        return ChatCompletionResponse(
            id=data.get("id", str(uuid.uuid4())),
            model=data.get("model", request.model),
            content=message.get("content"),
            tool_calls=message.get("tool_calls"),
            usage=data.get("usage"),
            finish_reason=choice.get("finish_reason"),
            raw=data,
        )

    async def health_check(self) -> dict[str, Any]:
        try:
            models = await self.list_models()
            return {
                "provider": self.name,
                "status": "ok",
                "models_found": len(models),
                "base_url": self.base_url,
            }
        except Exception as e:
            return {
                "provider": self.name,
                "status": "error",
                "error": str(e),
                "base_url": self.base_url,
            }
