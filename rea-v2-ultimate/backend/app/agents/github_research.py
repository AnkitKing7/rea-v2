"""GitHub Research Agent — search and summarize repositories."""

from __future__ import annotations

from typing import Any

from app.agents.base import AgentContext, AgentTaskResult, BaseAgent, TaskStatus
from app.services.github.client import GitHubClient


class GitHubResearchAgent(BaseAgent):
    name = "github_research"
    display_name = "GitHub Research Agent"
    description = "Searches GitHub for repositories relevant to the current analysis or query."
    role = "research"
    permissions = ["github.search", "github.read"]

    async def run(self, task_id: str, context: AgentContext, input_data: dict[str, Any]) -> AgentTaskResult:
        query = input_data.get("query") or input_data.get("q")
        if not query:
            # Derive a basic query from context if provided
            query = input_data.get("topic") or "website analysis playwright"
        per_page = int(input_data.get("per_page") or 8)

        client = GitHubClient()
        try:
            repos = await client.search_repositories(query, per_page=per_page)
        except PermissionError as e:
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.FAILED,
                error=str(e),
                evidence={"hint": "Set GITHUB_TOKEN for higher rate limits / private access"},
            )
        except Exception as e:
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.FAILED,
                error=str(e),
            )

        payload = [r.to_dict() for r in repos]
        return AgentTaskResult(
            task_id=task_id,
            agent_name=self.name,
            status=TaskStatus.COMPLETED,
            output={
                "query": query,
                "count": len(payload),
                "repositories": payload,
            },
            evidence={
                "top": [
                    {"name": r["full_name"], "stars": r["stars"], "license": r["license"]}
                    for r in payload[:5]
                ]
            },
            model_used="github-api",
        )
