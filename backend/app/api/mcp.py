"""MCP integration API."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.mcp.manager import mcp_manager
from app.services.mcp.types import MCPServerConfig, PRESETS

router = APIRouter(prefix="/mcp", tags=["MCP"])


class ServerConfigBody(BaseModel):
    name: str
    command: str
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    transport: str = "stdio"
    url: Optional[str] = None
    enabled: bool = True
    description: str = ""


class CallToolBody(BaseModel):
    server: str
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)


@router.on_event("startup")
async def _load():
    mcp_manager.load()


@router.get("/health")
async def mcp_health():
    mcp_manager.load()
    return mcp_manager.health()


@router.get("/presets")
async def list_presets():
    return {"presets": mcp_manager.list_presets()}


@router.get("/servers")
async def list_servers():
    mcp_manager.load()
    return {"servers": mcp_manager.list_configs()}


@router.post("/servers")
async def add_server(body: ServerConfigBody):
    cfg = MCPServerConfig(
        name=body.name,
        command=body.command,
        args=body.args,
        env=body.env,
        transport=body.transport,
        url=body.url,
        enabled=body.enabled,
        description=body.description,
    )
    return mcp_manager.add_or_update(cfg)


@router.post("/servers/{name}/enable-preset")
async def enable_preset(name: str):
    if name not in PRESETS:
        raise HTTPException(404, f"Unknown preset: {name}")
    cfg = PRESETS[name]
    cfg.enabled = True
    return mcp_manager.add_or_update(cfg)


@router.post("/servers/{name}/connect")
async def connect_server(name: str):
    try:
        snap = await mcp_manager.connect(name)
        return snap
    except KeyError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(502, f"Connect failed: {e}")


@router.post("/servers/{name}/disconnect")
async def disconnect_server(name: str):
    return await mcp_manager.disconnect(name)


@router.get("/tools")
async def list_tools():
    tools = await mcp_manager.list_all_tools()
    return {"count": len(tools), "tools": tools}


@router.post("/tools/call")
async def call_tool(body: CallToolBody):
    try:
        result = await mcp_manager.call_tool(body.server, body.tool, body.arguments)
        return {"ok": True, "server": body.server, "tool": body.tool, "result": result}
    except Exception as e:
        raise HTTPException(400, str(e))
