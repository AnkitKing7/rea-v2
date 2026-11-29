"""Intelligent installation planner."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from installer.os_detector import OSInfo, detect_os
from installer.hardware_detector import HardwareInfo, detect_hardware


class InstallMode(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    MINIMAL = "minimal"
    FULL_AI = "full_ai"
    DEVELOPMENT = "development"
    CUSTOM = "custom"


@dataclass
class PlanStep:
    id: str
    description: str
    component: str
    action: str  # install | configure | skip | upgrade
    requires_root: bool = False
    requires_approval: bool = False
    estimated_disk_mb: int = 0
    estimated_ram_mb: int = 0
    reason: str = ""
    status: str = "planned"  # planned | skipped | pending_approval

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "component": self.component,
            "action": self.action,
            "requires_root": self.requires_root,
            "requires_approval": self.requires_approval,
            "estimated_disk_mb": self.estimated_disk_mb,
            "estimated_ram_mb": self.estimated_ram_mb,
            "reason": self.reason,
            "status": self.status,
        }


@dataclass
class InstallationPlan:
    mode: InstallMode
    os_info: OSInfo
    hardware: HardwareInfo
    steps: list[PlanStep] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    total_disk_mb: int = 0
    total_ram_mb: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value,
            "os": self.os_info.to_dict(),
            "hardware": self.hardware.to_dict(),
            "steps": [s.to_dict() for s in self.steps],
            "warnings": self.warnings,
            "blockers": self.blockers,
            "total_disk_mb": self.total_disk_mb,
            "total_ram_mb": self.total_ram_mb,
            "safe_to_proceed": len(self.blockers) == 0,
        }


def _check_existing(binary: str) -> bool:
    import shutil
    return shutil.which(binary) is not None


def build_plan(mode: InstallMode = InstallMode.MINIMAL, custom_components: Optional[list[str]] = None) -> InstallationPlan:
    os_info = detect_os()
    hardware = detect_hardware()
    plan = InstallationPlan(mode=mode, os_info=os_info, hardware=hardware)

    if not os_info.supported:
        plan.blockers.append(
            f"OS {os_info.distro_id or os_info.system} {os_info.distro_version or ''} is not in primary support list"
        )

    if hardware.disk_available_gb is not None and hardware.disk_available_gb < 5:
        plan.blockers.append(f"Less than 5 GB free disk ({hardware.disk_available_gb} GB)")

    if hardware.ram_total_mb is not None and hardware.ram_total_mb < 2048:
        plan.warnings.append(f"Low RAM ({hardware.ram_total_mb} MB). Large models will not be recommended.")

    if not hardware.network_available:
        plan.warnings.append("Network appears unavailable; downloads will fail")

    # Core Python tools
    plan.steps.append(
        PlanStep(
            id="python_venv",
            description="Ensure dedicated Python virtual environment for REA",
            component="python",
            action="configure",
            requires_root=False,
            estimated_disk_mb=200,
            reason="Isolated environment avoids system package conflicts",
        )
    )

    # Ollama
    ollama_exists = _check_existing("ollama")
    if mode in (InstallMode.FULL_AI, InstallMode.DEVELOPMENT, InstallMode.AUTOMATIC) or (
        custom_components and "ollama" in custom_components
    ):
        if ollama_exists:
            plan.steps.append(
                PlanStep(
                    id="ollama",
                    description="Ollama already installed — skip reinstall",
                    component="ollama",
                    action="skip",
                    reason="Binary found on PATH",
                    status="skipped",
                )
            )
        else:
            plan.steps.append(
                PlanStep(
                    id="ollama",
                    description="Install Ollama (official install script)",
                    component="ollama",
                    action="install",
                    requires_root=True,
                    requires_approval=True,
                    estimated_disk_mb=500,
                    reason="Local LLM runtime",
                    status="pending_approval",
                )
            )

    # Docker (if missing and mode needs it)
    if not os_info.docker_available and mode in (InstallMode.FULL_AI, InstallMode.DEVELOPMENT):
        plan.steps.append(
            PlanStep(
                id="docker",
                description="Docker is required for some AI runtimes and sandboxed workers",
                component="docker",
                action="install",
                requires_root=True,
                requires_approval=True,
                estimated_disk_mb=800,
                reason="Missing docker binary",
                status="pending_approval",
            )
    )

    # Node.js
    if not os_info.node_version and mode in (InstallMode.DEVELOPMENT, InstallMode.FULL_AI, InstallMode.AUTOMATIC):
        plan.steps.append(
            PlanStep(
                id="nodejs",
                description="Install Node.js 20+ for frontend tooling",
                component="nodejs",
                action="install",
                requires_root=True,
                requires_approval=True,
                estimated_disk_mb=150,
                reason="Node not detected",
                status="pending_approval",
            )
        )

    # Minimal always includes REA itself verification
    plan.steps.append(
        PlanStep(
            id="rea_cli",
            description="Register `rea` CLI entrypoint",
            component="rea",
            action="configure",
            requires_root=False,
            estimated_disk_mb=50,
            reason="Core REA terminal",
        )
    )

    plan.total_disk_mb = sum(s.estimated_disk_mb for s in plan.steps if s.action != "skip")
    plan.total_ram_mb = max((s.estimated_ram_mb for s in plan.steps), default=0)

    if hardware.disk_available_gb is not None:
        needed_gb = plan.total_disk_mb / 1024
        if needed_gb > hardware.disk_available_gb * 0.8:
            plan.warnings.append(
                f"Plan may use ~{needed_gb:.1f} GB; only {hardware.disk_available_gb} GB free"
            )

    return plan
