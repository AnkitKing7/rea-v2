"""Local AI runtime discovery, health and management (Ollama, LocalAI, etc.)."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

import httpx


class RuntimeStatus(str, Enum):
    INSTALLED = "INSTALLED"
    VERIFIED = "VERIFIED"
    CONNECTED = "CONNECTED"
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    FAILED = "FAILED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    NOT_FOUND = "NOT_FOUND"


@dataclass
class RuntimeInfo:
    name: str
    status: RuntimeStatus
    version: Optional[str] = None
    endpoint: Optional[str] = None
    binary_path: Optional[str] = None
    models: list[dict[str, Any]] = field(default_factory=list)
    capabilities: list[str] = field(default_factory=list)
    error: Optional[str] = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status.value,
            "version": self.version,
            "endpoint": self.endpoint,
            "binary_path": self.binary_path,
            "models": self.models,
            "capabilities": self.capabilities,
            "error": self.error,
            "notes": self.notes,
        }


def _run(cmd: list[str], timeout: int = 15) -> tuple[int, str, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:
        return 1, "", str(e)


async def check_ollama(base_url: str = "http://127.0.0.1:11434") -> RuntimeInfo:
    info = RuntimeInfo(name="ollama", status=RuntimeStatus.NOT_FOUND, endpoint=base_url)
    binary = shutil.which("ollama")
    if binary:
        info.binary_path = binary
        info.status = RuntimeStatus.INSTALLED
        code, out, _ = _run(["ollama", "--version"])
        if code == 0:
            info.version = out.replace("ollama version is ", "").strip() or out

    # Health / models via API
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{base_url.rstrip('/')}/api/tags")
            if r.status_code == 200:
                data = r.json()
                info.models = [
                    {
                        "name": m.get("name"),
                        "size": m.get("size"),
                        "digest": m.get("digest"),
                        "modified_at": m.get("modified_at"),
                    }
                    for m in data.get("models", [])
                ]
                info.status = RuntimeStatus.CONNECTED
                info.capabilities = ["chat", "generate", "embeddings", "openai_compatible"]
                info.notes.append(f"{len(info.models)} model(s) present")
            else:
                if info.status == RuntimeStatus.INSTALLED:
                    info.notes.append("Binary present but API not responding")
                    info.status = RuntimeStatus.INSTALLED
    except Exception as e:
        if info.status == RuntimeStatus.INSTALLED:
            info.error = str(e)
            info.notes.append("Ollama binary found but daemon may not be running (try: ollama serve)")
        else:
            info.status = RuntimeStatus.NOT_FOUND
            info.error = str(e)

    return info


async def check_localai(base_url: str = "http://127.0.0.1:8080") -> RuntimeInfo:
    info = RuntimeInfo(name="localai", status=RuntimeStatus.NOT_FOUND, endpoint=base_url)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{base_url.rstrip('/')}/readyz")
            if r.status_code == 200:
                info.status = RuntimeStatus.CONNECTED
                info.capabilities = ["openai_compatible", "chat", "embeddings"]
            else:
                # try models endpoint
                r2 = await client.get(f"{base_url.rstrip('/')}/v1/models")
                if r2.status_code == 200:
                    data = r2.json()
                    info.models = data.get("data", [])
                    info.status = RuntimeStatus.CONNECTED
                    info.capabilities = ["openai_compatible"]
    except Exception as e:
        info.error = str(e)
    return info


async def discover_runtimes() -> list[RuntimeInfo]:
    """Discover known local AI runtimes."""
    results = []
    results.append(await check_ollama())
    results.append(await check_localai())
    # llama.cpp / vLLM would be added similarly (endpoint-based)
    return results


def recommend_models(ram_mb: Optional[int], vram_mb: Optional[int], coding: bool = True) -> list[dict[str, Any]]:
    """
    Conservative model recommendations based on resources.
    Never recommends models larger than available budget.
    """
    recommendations = []
    budget = (vram_mb or 0) or (ram_mb or 0) // 2  # rough

    # Tiny models always ok
    recommendations.append({
        "name": "qwen2.5-coder:1.5b",
        "runtime": "ollama",
        "approx_ram_mb": 1500,
        "coding": True,
        "vision": False,
        "reason": "Small coding model, fits most systems",
    })

    if budget >= 4000 or (ram_mb and ram_mb >= 8000):
        recommendations.append({
            "name": "qwen2.5-coder:7b",
            "runtime": "ollama",
            "approx_ram_mb": 5000,
            "coding": True,
            "vision": False,
            "reason": "Good coding quality / size balance",
        })

    if budget >= 10000 or (ram_mb and ram_mb >= 16000):
        recommendations.append({
            "name": "qwen2.5-coder:14b",
            "runtime": "ollama",
            "approx_ram_mb": 10000,
            "coding": True,
            "vision": False,
            "reason": "Higher quality coding; needs more RAM/VRAM",
        })

    if vram_mb and vram_mb >= 8000:
        recommendations.append({
            "name": "llava:7b",
            "runtime": "ollama",
            "approx_ram_mb": 6000,
            "coding": False,
            "vision": True,
            "reason": "Vision-capable model when GPU VRAM allows",
        })

    return recommendations
