"""External morluto/rea detection API."""

from fastapi import APIRouter

from app.services.external_rea import detect_external_rea, suggest_mcp_config
from app.services.mcp.manager import mcp_manager
from app.services.mcp.types import MCPServerConfig

router = APIRouter(prefix="/external-rea", tags=["External REA (morluto)"])


@router.get("/status")
async def external_rea_status():
    return detect_external_rea().to_dict()


@router.post("/register-mcp")
async def register_morluto_mcp():
    """Register suggested morluto MCP server config (does not connect until /mcp/.../connect)."""
    frag = suggest_mcp_config()
    cfg = MCPServerConfig(
        name=frag["name"],
        command=frag["command"],
        args=frag["args"],
        enabled=True,
        description=frag["description"],
        transport=frag.get("transport", "stdio"),
    )
    saved = mcp_manager.add_or_update(cfg)
    return {
        "ok": True,
        "server": saved,
        "next": f"POST /api/v1/mcp/servers/{cfg.name}/connect",
        "note": "Requires Node/npx and network for first package pull. Official package only.",
    }
