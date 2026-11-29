"""AI Models & Providers API."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Optional

from app.providers.gateway import gateway
from app.providers.base import ChatCompletionRequest, ChatMessage

router = APIRouter(prefix="/models", tags=["AI Models"])


class ChatRequest(BaseModel):
    provider: str = Field(..., description="Provider name: openai, openrouter, ollama...")
    model: str
    messages: list[dict[str, Any]]
    temperature: float = 0.2
    max_tokens: Optional[int] = None


@router.get("/providers")
async def list_providers():
    return {"providers": gateway.list_providers()}


@router.get("/providers/health")
async def providers_health():
    return await gateway.health()


@router.post("/providers/initialize")
async def initialize_providers():
    results = await gateway.initialize()
    return {"initialized": True, "results": results}


@router.get("/")
async def list_models():
    models = await gateway.list_all_models()
    return {
        "count": len(models),
        "models": [
            {
                "provider": m.provider,
                "model_id": m.model_id,
                "display_name": m.display_name,
                "context_window": m.context_window,
                "capabilities": [c.value for c in m.capabilities],
            }
            for m in models
        ],
    }


@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        messages = [
            ChatMessage(role=m["role"], content=m["content"])
            for m in request.messages
        ]
        req = ChatCompletionRequest(
            model=request.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        resp = await gateway.chat(request.provider, req)
        return {
            "id": resp.id,
            "model": resp.model,
            "content": resp.content,
            "usage": resp.usage,
            "finish_reason": resp.finish_reason,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Provider error: {str(e)}")
