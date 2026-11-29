"""Detect and integrate official morluto/rea (rea-agents) — no source vendoring.

Users who need full binary RE should install:
  npx rea-agents@latest setup
  or: npm i -g rea-agents

REA v2 connects as MCP host / orchestrates CLI when available.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ExternalREAStatus:
    cli_path: Optional[str] = None
    cli_version: Optional[str] = None
    npm_package_hint: str = "rea-agents"
    setup_command: str = "npx rea-agents@latest setup"
    mcp_suggested_command: str = "npx"
    mcp_suggested_args: list[str] = field(
        default_factory=lambda: ["-y", "rea-agents@latest", "mcp"]
    )
    status: str = "NOT_FOUND"  # NOT_FOUND | INSTALLED | VERIFIED
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cli_path": self.cli_path,
            "cli_version": self.cli_version,
            "npm_package": self.npm_package_hint,
            "setup_command": self.setup_command,
            "mcp": {
                "command": self.mcp_suggested_command,
                "args": self.mcp_suggested_args,
            },
            "status": self.status,
            "notes": self.notes,
            "upstream": "https://github.com/morluto/rea",
            "disclaimer": (
                "morluto/rea is a separate project. Install from official sources only. "
                "REA v2 does not vendor its source. Use only on authorized targets."
            ),
        }


def detect_external_rea() -> ExternalREAStatus:
    st = ExternalREAStatus()
    path = shutil.which("rea")
    if not path:
        st.notes.append("CLI 'rea' not on PATH. Run: npm i -g rea-agents  OR  npx rea-agents setup")
        return st

    st.cli_path = path
    try:
        r = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        ver = (r.stdout or r.stderr or "").strip().splitlines()
        st.cli_version = ver[0][:160] if ver else None
        st.status = "VERIFIED" if st.cli_version else "INSTALLED"
    except Exception as e:
        st.status = "INSTALLED"
        st.notes.append(f"version check failed: {e}")
    return st


def suggest_mcp_config() -> dict[str, Any]:
    """Config fragment for ~/.rea/mcp.json to attach morluto MCP."""
    return {
        "name": "morluto-rea",
        "command": "npx",
        "args": ["-y", "rea-agents@latest", "mcp"],
        "enabled": True,
        "transport": "stdio",
        "description": "Official morluto/rea MCP (binary/JS RE). Authorized targets only.",
    }
