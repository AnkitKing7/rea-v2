"""MCP-related data types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class ServerStatus(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    NOT_INSTALLED = "not_installed"


@dataclass
class MCPServerConfig:
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    transport: str = "stdio"  # stdio | http
    url: Optional[str] = None  # for streamable http
    enabled: bool = True
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "command": self.command,
            "args": self.args,
            "env": self.env,
            "transport": self.transport,
            "url": self.url,
            "enabled": self.enabled,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "MCPServerConfig":
        return cls(
            name=d["name"],
            command=d.get("command", ""),
            args=list(d.get("args") or []),
            env=dict(d.get("env") or {}),
            transport=d.get("transport", "stdio"),
            url=d.get("url"),
            enabled=d.get("enabled", True),
            description=d.get("description", ""),
        )


@dataclass
class MCPTool:
    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    server: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "server": self.server,
        }


@dataclass
class MCPResource:
    uri: str
    name: str = ""
    description: str = ""
    mime_type: Optional[str] = None
    server: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "uri": self.uri,
            "name": self.name,
            "description": self.description,
            "mime_type": self.mime_type,
            "server": self.server,
        }


# Curated presets — official / well-known servers
PRESETS: dict[str, MCPServerConfig] = {
    "filesystem": MCPServerConfig(
        name="filesystem",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "/tmp/rea-workspace"],
        description="Secure file operations inside allowed directories",
    ),
    "git": MCPServerConfig(
        name="git",
        command="uvx",
        args=["mcp-server-git"],
        description="Local Git status, diff, log, commit tools",
    ),
    "fetch": MCPServerConfig(
        name="fetch",
        command="uvx",
        args=["mcp-server-fetch"],
        description="Fetch web pages as Markdown for LLM context",
    ),
    "memory": MCPServerConfig(
        name="memory",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-memory"],
        description="Knowledge-graph style memory across sessions",
    ),
    "everything": MCPServerConfig(
        name="everything",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-everything"],
        description="Reference test server (tools, resources, prompts)",
    ),
    "rea-external": MCPServerConfig(
        name="rea-external",
        command="npx",
        args=["-y", "rea-agents@latest", "mcp"],
        description="Optional bridge to morluto/rea (binary/JS RE MCP). Install: npx rea-agents setup. Only for authorized targets.",
        enabled=False,
    ),
}
