"""Verification helpers for installed components."""

from __future__ import annotations

import shutil
from typing import Any

from installer.ai_runtime_manager import RuntimeStatus, check_ollama


def verify_binary(name: str) -> dict[str, Any]:
    path = shutil.which(name)
    return {
        "name": name,
        "found": path is not None,
        "path": path,
        "status": "VERIFIED" if path else "NOT_FOUND",
    }


async def verify_all() -> dict[str, Any]:
    results = {
        "binaries": {
            "python3": verify_binary("python3"),
            "node": verify_binary("node"),
            "git": verify_binary("git"),
            "docker": verify_binary("docker"),
            "ollama": verify_binary("ollama"),
            "rea": verify_binary("rea"),
        },
        "runtimes": {},
    }
    ollama = await check_ollama()
    results["runtimes"]["ollama"] = ollama.to_dict()
    return results
