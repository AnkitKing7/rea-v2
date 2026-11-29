"""MCP Client Manager — registry of sessions, presets, connect/disconnect."""

from __future__ import annotations

from typing import Any, Optional

from app.services.mcp.config_store import load_configs, save_configs, upsert_config
from app.services.mcp.stdio_client import MCPStdioSession
from app.services.mcp.types import MCPServerConfig, PRESETS, ServerStatus


class MCPManager:
    def __init__(self):
        self._sessions: dict[str, MCPStdioSession] = {}
        self._configs: dict[str, MCPServerConfig] = {}

    def load(self) -> None:
        self._configs = load_configs()

    def list_configs(self) -> list[dict[str, Any]]:
        if not self._configs:
            self.load()
        out = []
        for name, cfg in self._configs.items():
            snap = cfg.to_dict()
            sess = self._sessions.get(name)
            snap["runtime_status"] = (
                sess.status.value if sess else ServerStatus.DISCONNECTED.value
            )
            snap["runtime_error"] = sess.error if sess else None
            snap["tool_count"] = len(sess.tools) if sess else 0
            out.append(snap)
        return out

    def list_presets(self) -> list[dict[str, Any]]:
        return [c.to_dict() for c in PRESETS.values()]

    def add_or_update(self, cfg: MCPServerConfig) -> dict[str, Any]:
        self._configs = upsert_config(cfg)
        return cfg.to_dict()

    def remove(self, name: str) -> bool:
        if not self._configs:
            self.load()
        if name in self._configs:
            del self._configs[name]
            save_configs(self._configs)
        if name in self._sessions:
            # schedule close externally
            return True
        return name not in self._configs

    async def connect(self, name: str) -> dict[str, Any]:
        if not self._configs:
            self.load()
        cfg = self._configs.get(name) or PRESETS.get(name)
        if not cfg:
            raise KeyError(f"Unknown MCP server: {name}")
        # ensure saved
        if name not in self._configs:
            cfg.enabled = True
            self.add_or_update(cfg)
            cfg = self._configs[name]
        cfg.enabled = True
        upsert_config(cfg)

        # disconnect previous
        if name in self._sessions:
            await self._sessions[name].close()

        session = MCPStdioSession(cfg)
        self._sessions[name] = session
        await session.start()
        return session.snapshot()

    async def disconnect(self, name: str) -> dict[str, Any]:
        sess = self._sessions.pop(name, None)
        if sess:
            await sess.close()
            return {"name": name, "status": "disconnected"}
        return {"name": name, "status": "already_disconnected"}

    async def disconnect_all(self) -> None:
        for name in list(self._sessions.keys()):
            await self.disconnect(name)

    def get_session(self, name: str) -> Optional[MCPStdioSession]:
        return self._sessions.get(name)

    async def list_all_tools(self) -> list[dict[str, Any]]:
        tools = []
        for sess in self._sessions.values():
            if sess.status == ServerStatus.CONNECTED:
                tools.extend(t.to_dict() for t in sess.tools)
        return tools

    async def call_tool(
        self, server: str, tool: str, arguments: Optional[dict] = None
    ) -> Any:
        sess = self._sessions.get(server)
        if not sess or sess.status != ServerStatus.CONNECTED:
            raise RuntimeError(f"Server '{server}' is not connected")
        return await sess.call_tool(tool, arguments)

    def health(self) -> dict[str, Any]:
        return {
            "configured": len(self._configs or load_configs()),
            "connected": sum(
                1
                for s in self._sessions.values()
                if s.status == ServerStatus.CONNECTED
            ),
            "sessions": {
                n: s.status.value for n, s in self._sessions.items()
            },
        }


# Process-wide manager
mcp_manager = MCPManager()
