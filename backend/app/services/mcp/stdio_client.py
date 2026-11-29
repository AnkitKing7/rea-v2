"""Minimal MCP stdio client (JSON-RPC 2.0 over stdin/stdout).

Works without the official SDK so REA can still talk to MCP servers.
If the official `mcp` package is installed, prefer it via manager.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Optional

from app.services.mcp.types import MCPServerConfig, MCPTool, MCPResource, ServerStatus


class MCPStdioSession:
    """One connected MCP server process."""

    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.status = ServerStatus.DISCONNECTED
        self.error: Optional[str] = None
        self.server_info: dict[str, Any] = {}
        self.tools: list[MCPTool] = []
        self.resources: list[MCPResource] = []
        self._proc: Optional[asyncio.subprocess.Process] = None
        self._id = 0
        self._lock = asyncio.Lock()
        self.protocol_version: Optional[str] = None

    def _next_id(self) -> int:
        self._id += 1
        return self._id

    async def start(self) -> None:
        self.status = ServerStatus.CONNECTING
        env = {**os.environ, **(self.config.env or {})}
        # Minimal env leak control: still pass PATH etc. for npx/uvx
        try:
            self._proc = await asyncio.create_subprocess_exec(
                self.config.command,
                *self.config.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )
        except FileNotFoundError as e:
            self.status = ServerStatus.NOT_INSTALLED
            self.error = f"Command not found: {self.config.command} ({e})"
            raise
        except Exception as e:
            self.status = ServerStatus.ERROR
            self.error = str(e)
            raise

        try:
            init = await self.request(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "rea-v2", "version": "2.0.0"},
                },
                timeout=30.0,
            )
            self.server_info = (init or {}).get("serverInfo") or {}
            self.protocol_version = (init or {}).get("protocolVersion")
            # required notification after initialize
            await self.notify("notifications/initialized", {})
            await self.refresh_tools()
            try:
                await self.refresh_resources()
            except Exception:
                pass  # resources optional
            self.status = ServerStatus.CONNECTED
            self.error = None
        except Exception as e:
            self.status = ServerStatus.ERROR
            self.error = str(e)
            await self.close()
            raise

    async def close(self) -> None:
        if self._proc and self._proc.returncode is None:
            try:
                self._proc.stdin.close()  # type: ignore
            except Exception:
                pass
            try:
                self._proc.terminate()
                await asyncio.wait_for(self._proc.wait(), timeout=5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        if self.status not in (ServerStatus.ERROR, ServerStatus.NOT_INSTALLED):
            self.status = ServerStatus.DISCONNECTED

    async def request(
        self, method: str, params: Optional[dict] = None, timeout: float = 60.0
    ) -> Any:
        if not self._proc or not self._proc.stdin or not self._proc.stdout:
            raise RuntimeError("Session not started")
        msg_id = self._next_id()
        payload = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "method": method,
            "params": params or {},
        }
        line = json.dumps(payload) + "\n"
        async with self._lock:
            self._proc.stdin.write(line.encode())
            await self._proc.stdin.drain()
            # Read until matching id (skip notifications)
            deadline = asyncio.get_event_loop().time() + timeout
            while True:
                remaining = deadline - asyncio.get_event_loop().time()
                if remaining <= 0:
                    raise TimeoutError(f"MCP request timeout: {method}")
                raw = await asyncio.wait_for(
                    self._proc.stdout.readline(), timeout=remaining
                )
                if not raw:
                    err = ""
                    if self._proc.stderr:
                        try:
                            err = (await self._proc.stderr.read(4000)).decode(
                                errors="replace"
                            )
                        except Exception:
                            pass
                    raise RuntimeError(f"MCP server closed stdout. stderr={err[:500]}")
                try:
                    data = json.loads(raw.decode())
                except json.JSONDecodeError:
                    continue
                if data.get("id") != msg_id:
                    continue  # notification or other
                if "error" in data:
                    err = data["error"]
                    raise RuntimeError(
                        f"MCP error {err.get('code')}: {err.get('message')}"
                    )
                return data.get("result")

    async def notify(self, method: str, params: Optional[dict] = None) -> None:
        if not self._proc or not self._proc.stdin:
            return
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        line = json.dumps(payload) + "\n"
        async with self._lock:
            self._proc.stdin.write(line.encode())
            await self._proc.stdin.drain()

    async def refresh_tools(self) -> list[MCPTool]:
        result = await self.request("tools/list", {})
        tools_raw = (result or {}).get("tools") or []
        self.tools = [
            MCPTool(
                name=t.get("name", ""),
                description=t.get("description") or "",
                input_schema=t.get("inputSchema") or t.get("input_schema") or {},
                server=self.config.name,
            )
            for t in tools_raw
        ]
        return self.tools

    async def refresh_resources(self) -> list[MCPResource]:
        result = await self.request("resources/list", {})
        items = (result or {}).get("resources") or []
        self.resources = [
            MCPResource(
                uri=r.get("uri", ""),
                name=r.get("name") or "",
                description=r.get("description") or "",
                mime_type=r.get("mimeType"),
                server=self.config.name,
            )
            for r in items
        ]
        return self.resources

    async def call_tool(self, name: str, arguments: Optional[dict] = None) -> Any:
        return await self.request(
            "tools/call",
            {"name": name, "arguments": arguments or {}},
            timeout=120.0,
        )

    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.config.name,
            "status": self.status.value,
            "error": self.error,
            "server_info": self.server_info,
            "protocol_version": self.protocol_version,
            "tools": [t.to_dict() for t in self.tools],
            "resources": [r.to_dict() for r in self.resources],
            "transport": self.config.transport,
            "description": self.config.description,
        }
