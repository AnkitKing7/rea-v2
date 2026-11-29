"""Base agent and task state machine."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4


class TaskStatus(str, Enum):
    QUEUED = "queued"
    PLANNING = "planning"
    RUNNING = "running"
    WAITING = "waiting"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class AgentTaskResult:
    task_id: str
    agent_name: str
    status: TaskStatus
    output: Optional[dict[str, Any]] = None
    evidence: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    model_used: Optional[str] = None
    duration_ms: Optional[int] = None
    token_usage: Optional[dict[str, int]] = None


@dataclass
class AgentContext:
    project_id: Optional[str] = None
    website_id: Optional[str] = None
    page_id: Optional[str] = None
    model_preference: Optional[str] = None
    depth: str = "standard"
    extra: dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """Every specialized agent inherits from this."""

    name: str
    display_name: str
    description: str
    role: str
    permissions: list[str] = []

    def __init__(self, gateway=None):
        self.gateway = gateway

    @abstractmethod
    async def run(self, task_id: str, context: AgentContext, input_data: dict[str, Any]) -> AgentTaskResult:
        """Execute the agent's work and return a structured result."""
        ...

    def can_execute(self, required_permission: str) -> bool:
        return required_permission in self.permissions or "*" in self.permissions
