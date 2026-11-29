"""Persist MCP server configurations under ~/.rea/mcp.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.services.mcp.types import MCPServerConfig, PRESETS


def default_config_path() -> Path:
    return Path.home() / ".rea" / "mcp.json"


def load_configs(path: Path | None = None) -> dict[str, MCPServerConfig]:
    p = path or default_config_path()
    if not p.exists():
        # seed with disabled presets
        configs = {k: v for k, v in PRESETS.items()}
        for c in configs.values():
            c.enabled = False
        save_configs(configs, p)
        return configs
    data = json.loads(p.read_text())
    servers = data.get("servers") or data
    out: dict[str, MCPServerConfig] = {}
    if isinstance(servers, dict):
        for name, cfg in servers.items():
            if isinstance(cfg, dict):
                cfg = {**cfg, "name": cfg.get("name") or name}
                out[name] = MCPServerConfig.from_dict(cfg)
    return out


def save_configs(configs: dict[str, MCPServerConfig], path: Path | None = None) -> Path:
    p = path or default_config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "version": 1,
        "servers": {name: c.to_dict() for name, c in configs.items()},
    }
    p.write_text(json.dumps(payload, indent=2))
    return p


def upsert_config(cfg: MCPServerConfig, path: Path | None = None) -> dict[str, MCPServerConfig]:
    configs = load_configs(path)
    configs[cfg.name] = cfg
    save_configs(configs, path)
    return configs
