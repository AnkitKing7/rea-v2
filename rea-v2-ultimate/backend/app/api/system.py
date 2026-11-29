"""System health / monitor API."""

from __future__ import annotations

import platform
import shutil
from pathlib import Path

from fastapi import APIRouter

from app.core.config import get_settings
from app.agents.registry import agent_registry
from app.providers.gateway import gateway
from app.services.mcp.manager import mcp_manager

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/status")
async def system_status():
    settings = get_settings()
    mcp_manager.load()
    disk = shutil.disk_usage("/")
    return {
        "app": settings.app_name,
        "version": "2.0.0-ultimate",
        "env": settings.app_env,
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "python": platform.python_version(),
            "machine": platform.machine(),
        },
        "disk": {
            "total_gb": round(disk.total / 1e9, 2),
            "free_gb": round(disk.free / 1e9, 2),
        },
        "providers": gateway.list_providers(),
        "agents": [a["name"] for a in agent_registry.list_agents()],
        "mcp": mcp_manager.health(),
        "paths": {
            "rea_home": str(Path.home() / ".rea"),
            "mcp_config": str(Path.home() / ".rea" / "mcp.json"),
        },
    }
