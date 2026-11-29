"""Detect installed coding agents (Aider, Continue CLI, etc.)."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CodingAgentInfo:
    id: str
    name: str
    status: str  # VERIFIED | INSTALLED | NOT_FOUND
    binary: Optional[str] = None
    version: Optional[str] = None
    capabilities: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "binary": self.binary,
            "version": self.version,
            "capabilities": self.capabilities,
            "notes": self.notes,
        }


def _version(cmd: list[str]) -> Optional[str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = (r.stdout or r.stderr or "").strip().splitlines()
        return out[0][:120] if out else None
    except Exception:
        return None


def detect_coding_agents() -> list[CodingAgentInfo]:
    agents: list[CodingAgentInfo] = []

    # Aider
    path = shutil.which("aider")
    if path:
        agents.append(
            CodingAgentInfo(
                id="aider",
                name="Aider",
                status="VERIFIED" if _version([path, "--version"]) else "INSTALLED",
                binary=path,
                version=_version([path, "--version"]),
                capabilities=["cli", "file_edit", "git", "streaming"],
            )
        )
    else:
        agents.append(
            CodingAgentInfo(
                id="aider",
                name="Aider",
                status="NOT_FOUND",
                notes=["Install: pip install aider-chat"],
            )
        )

    # Continue (often continue-cli or continue)
    for name in ("continue", "cn"):
        path = shutil.which(name)
        if path:
            agents.append(
                CodingAgentInfo(
                    id="continue",
                    name="Continue",
                    status="INSTALLED",
                    binary=path,
                    version=_version([path, "--version"]),
                    capabilities=["cli", "ide"],
                )
            )
            break
    else:
        agents.append(
            CodingAgentInfo(
                id="continue",
                name="Continue",
                status="NOT_FOUND",
                notes=["IDE extension / continue.dev"],
            )
        )

    # Claude Code
    path = shutil.which("claude")
    if path:
        agents.append(
            CodingAgentInfo(
                id="claude-code",
                name="Claude Code",
                status="INSTALLED",
                binary=path,
                version=_version([path, "--version"]),
                capabilities=["cli", "file_edit", "tools"],
                notes=["Requires Anthropic auth — do not bypass"],
            )
        )
    else:
        agents.append(
            CodingAgentInfo(
                id="claude-code",
                name="Claude Code",
                status="NOT_FOUND",
                notes=["Official Anthropic CLI when available"],
            )
        )

    return agents
