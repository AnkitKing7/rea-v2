"""Agent registry - registers all specialized agents."""

from typing import Optional

from app.agents.base import BaseAgent
from app.agents.orchestrator import MasterOrchestratorAgent
from app.agents.website_discovery import WebsiteDiscoveryAgent
from app.agents.github_research import GitHubResearchAgent
from app.agents.frontend_coding import FrontendCodingAgent
from app.agents.mcp_agent import MCPToolAgent


class AgentRegistry:
    def __init__(self):
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        self._agents[agent.name] = agent

    def get(self, name: str) -> Optional[BaseAgent]:
        return self._agents.get(name)

    def list_agents(self) -> list[dict]:
        return [
            {
                "name": a.name,
                "display_name": a.display_name,
                "description": a.description,
                "role": a.role,
                "permissions": a.permissions,
            }
            for a in self._agents.values()
        ]

    def initialize(self, gateway=None) -> None:
        self.register(MasterOrchestratorAgent(gateway=gateway))
        self.register(WebsiteDiscoveryAgent(gateway=gateway))
        self.register(GitHubResearchAgent(gateway=gateway))
        self.register(FrontendCodingAgent(gateway=gateway))
        self.register(MCPToolAgent(gateway=gateway))


agent_registry = AgentRegistry()
