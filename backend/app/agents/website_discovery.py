"""Website Discovery Agent — launches Playwright analysis."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.agents.base import AgentContext, AgentTaskResult, BaseAgent, TaskStatus


class WebsiteDiscoveryAgent(BaseAgent):
    name = "website_discovery"
    display_name = "Website Discovery Agent"
    description = "Discovers public pages and sections using Playwright for authorized URLs."
    role = "analysis"
    permissions = ["browser.navigate", "browser.screenshot", "db.write"]

    async def run(self, task_id: str, context: AgentContext, input_data: dict[str, Any]) -> AgentTaskResult:
        project_id = input_data.get("project_id") or context.project_id
        depth = input_data.get("depth") or context.depth or "standard"

        if not project_id:
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.FAILED,
                error="project_id required",
            )

        # Lazy import to avoid circular deps at module load
        from app.core.database import get_session_factory
        from app.services.analysis.runner import run_website_analysis

        factory = get_session_factory()
        async with factory() as session:
            summary = await run_website_analysis(
                session,
                project_id=project_id,
                website_id=input_data.get("website_id"),
                depth=depth,
                run_ocr=input_data.get("run_ocr", True),
            )

        if not summary.get("ok"):
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.FAILED,
                error=summary.get("error") or str(summary.get("errors")),
                output=summary,
                evidence={"engine": summary.get("engine")},
            )

        return AgentTaskResult(
            task_id=task_id,
            agent_name=self.name,
            status=TaskStatus.COMPLETED,
            output=summary,
            evidence={
                "pages_found": summary.get("pages_found"),
                "engine": summary.get("engine"),
                "finished_at": summary.get("finished_at"),
            },
            model_used="playwright-local",
        )
