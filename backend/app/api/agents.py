"""Agents API."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Optional
from uuid import uuid4

from app.agents.registry import agent_registry
from app.agents.base import AgentContext, TaskStatus

router = APIRouter(prefix="/agents", tags=["Agents"])


class RunAgentRequest(BaseModel):
    agent_name: str
    project_id: Optional[str] = None
    input_data: dict[str, Any] = Field(default_factory=dict)
    model_preference: Optional[str] = None
    depth: str = "standard"


@router.get("/")
async def list_agents():
    return {"agents": agent_registry.list_agents()}


@router.post("/run")
async def run_agent(request: RunAgentRequest):
    agent = agent_registry.get(request.agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{request.agent_name}' not found")

    task_id = str(uuid4())
    context = AgentContext(
        project_id=request.project_id,
        model_preference=request.model_preference,
        depth=request.depth,
    )

    result = await agent.run(task_id, context, request.input_data)
    return {
        "task_id": result.task_id,
        "agent": result.agent_name,
        "status": result.status.value,
        "output": result.output,
        "evidence": result.evidence,
        "error": result.error,
        "model_used": result.model_used,
        "duration_ms": result.duration_ms,
    }
