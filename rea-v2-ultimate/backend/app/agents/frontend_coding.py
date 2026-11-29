"""Frontend Coding Agent — generates reconstruction from analysis (Phase 4)."""

from __future__ import annotations

from typing import Any

from app.agents.base import AgentContext, AgentTaskResult, BaseAgent, TaskStatus


class FrontendCodingAgent(BaseAgent):
    name = "frontend_coding"
    display_name = "Frontend Coding Agent"
    description = "Generates structural website reconstruction HTML from analyzed pages."
    role = "coding"
    permissions = ["db.read", "fs.write"]

    async def run(self, task_id: str, context: AgentContext, input_data: dict[str, Any]) -> AgentTaskResult:
        project_id = input_data.get("project_id") or context.project_id
        if not project_id:
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.FAILED,
                error="project_id required",
            )

        from app.core.database import get_session_factory
        from app.api.reconstruction import generate_reconstruction, ReconstructRequest

        # Use service path via direct call pattern
        from pathlib import Path
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        from app.models.project import Project, Website, WebsitePage
        from app.services.reconstruction.generator import generate_static_page

        factory = get_session_factory()
        async with factory() as session:
            result = await session.execute(
                select(Project)
                .options(selectinload(Project.websites))
                .where(Project.id == project_id)
            )
            project = result.scalar_one_or_none()
            if not project or not project.websites:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error="Project or website not found",
                )
            website = project.websites[0]
            pages_result = await session.execute(
                select(WebsitePage).where(WebsitePage.website_id == website.id)
            )
            pages = list(pages_result.scalars().all())
            if not pages:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error="No analyzed pages — run website_discovery first",
                )

            base = Path.home() / ".rea" / "reconstructions" / project.id
            base.mkdir(parents=True, exist_ok=True)
            generated = []
            for page in pages:
                safe = (page.path or "index").strip("/").replace("/", "_") or "index"
                out = generate_static_page(
                    {"title": page.title, "url": page.url, "analysis": page.analysis or {}},
                    base / safe,
                )
                generated.append(str(out))

            project.status = "reconstructed"
            await session.commit()

        return AgentTaskResult(
            task_id=task_id,
            agent_name=self.name,
            status=TaskStatus.COMPLETED,
            output={"pages_generated": len(generated), "files": generated, "output_dir": str(base)},
            evidence={"engine": "static-html-scaffold"},
            model_used="reconstruction-local",
        )
