"""Base classes for AI provider adapters."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Optional


class ModelCapability(str, Enum):
    TEXT = "text"
    VISION = "vision"
    TOOLS = "tools"
    STREAMING = "streaming"
    CODE = "code"
    LONG_CONTEXT = "long_context"


@dataclass
class ModelInfo:
    provider: str
    model_id: str
    display_name: str
    context_window: Optional[int] = None
    max_output_tokens: Optional[int] = None
    capabilities: list[ModelCapability] = field(default_factory=list)
    pricing: Optional[dict[str, float]] = None  # input / output per 1M tokens


@dataclass
class ChatMessage:
    role: str  # system, user, assistant, tool
    content: str | list[dict[str, Any]]
    name: Optional[str] = None
    tool_call_id: Optional[str] = None


@dataclass
class ChatCompletionRequest:
    model: str
    messages: list[ChatMessage]
    temperature: float = 0.2
    max_tokens: Optional[int] = None
    tools: Optional[list[dict]] = None
    stream: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatCompletionResponse:
    id: str
    model: str
    content: Optional[str]
    tool_calls: Optional[list[dict]] = None
    usage: Optional[dict[str, int]] = None
    finish_reason: Optional[str] = None
    raw: Optional[dict] = None


class BaseProvider(ABC):
    """Abstract base for all AI providers."""

    name: str
    display_name: str

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, **kwargs):
        self.api_key = api_key
        self.base_url = base_url
        self.extra = kwargs

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """Discover available models."""
        ...

    @abstractmethod
    async def chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        """Non-streaming chat completion."""
        ...

    async def chat_completion_stream(
        self, request: ChatCompletionRequest
    ) -> AsyncIterator[str]:
        """Streaming chat completion. Default falls back to non-streaming."""
        resp = await self.chat_completion(request)
        if resp.content:
            yield resp.content

    async def health_check(self) -> dict[str, Any]:
        """Test connectivity and auth."""
        try:
            models = await self.list_models()
            return {
                "provider": self.name,
                "status": "ok",
                "models_found": len(models),
            }
        except Exception as e:
            return {
                "provider": self.name,
                "status": "error",
                "error": str(e),
            }

    def supports_capability(self, model_id: str, capability: ModelCapability) -> bool:
        return True  # override in concrete providers
