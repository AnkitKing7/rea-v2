"""MCP Tool Agent — lists and calls tools on connected MCP servers."""

from __future__ import annotations

from typing import Any

from app.agents.base import AgentContext, AgentTaskResult, BaseAgent, TaskStatus
from app.services.mcp.manager import mcp_manager


class MCPToolAgent(BaseAgent):
    name = "mcp_tools"
    display_name = "MCP Tools Agent"
    description = "Lists tools on connected MCP servers and executes approved tool calls."
    role = "tools"
    permissions = ["mcp.list", "mcp.call"]

    async def run(self, task_id: str, context: AgentContext, input_data: dict[str, Any]) -> AgentTaskResult:
        action = (input_data.get("action") or "list").lower()

        if action == "list":
            tools = await mcp_manager.list_all_tools()
            health = mcp_manager.health()
            return AgentTaskResult(
                task_id=task_id,
                agent_name=self.name,
                status=TaskStatus.COMPLETED,
                output={"tools": tools, "health": health},
                evidence={"connected": health.get("connected")},
                model_used="mcp-local",
            )

        if action == "connect":
            name = input_data.get("server") or input_data.get("name")
            if not name:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error="server name required for connect",
                )
            try:
                snap = await mcp_manager.connect(name)
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.COMPLETED,
                    output=snap,
                    evidence={"tools": len(snap.get("tools") or [])},
                    model_used="mcp-local",
                )
            except Exception as e:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error=str(e),
                )

        if action == "call":
            server = input_data.get("server")
            tool = input_data.get("tool")
            arguments = input_data.get("arguments") or {}
            if not server or not tool:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error="server and tool required",
                )
            try:
                result = await mcp_manager.call_tool(server, tool, arguments)
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.COMPLETED,
                    output={"result": result},
                    evidence={"server": server, "tool": tool},
                    model_used="mcp-local",
                )
            except Exception as e:
                return AgentTaskResult(
                    task_id=task_id,
                    agent_name=self.name,
                    status=TaskStatus.FAILED,
                    error=str(e),
                )

        return AgentTaskResult(
            task_id=task_id,
            agent_name=self.name,
            status=TaskStatus.FAILED,
            error=f"Unknown action: {action}. Use list|connect|call",
        )
