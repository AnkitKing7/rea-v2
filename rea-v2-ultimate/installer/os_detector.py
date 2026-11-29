"""Operating system and environment detection."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class OSInfo:
    system: str  # Linux, Darwin, Windows
    distro_id: Optional[str] = None
    distro_name: Optional[str] = None
    distro_version: Optional[str] = None
    kernel: Optional[str] = None
    architecture: Optional[str] = None
    is_docker: bool = False
    is_lxc: bool = False
    is_vm: bool = False
    is_wsl: bool = False
    package_managers: list[str] = field(default_factory=list)
    python_version: Optional[str] = None
    node_version: Optional[str] = None
    git_version: Optional[str] = None
    docker_available: bool = False
    docker_version: Optional[str] = None
    supported: bool = False
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "system": self.system,
            "distro_id": self.distro_id,
            "distro_name": self.distro_name,
            "distro_version": self.distro_version,
            "kernel": self.kernel,
            "architecture": self.architecture,
            "is_docker": self.is_docker,
            "is_lxc": self.is_lxc,
            "is_vm": self.is_vm,
            "is_wsl": self.is_wsl,
            "package_managers": self.package_managers,
            "python_version": self.python_version,
            "node_version": self.node_version,
            "git_version": self.git_version,
            "docker_available": self.docker_available,
            "docker_version": self.docker_version,
            "supported": self.supported,
            "notes": self.notes,
        }


def _run(cmd: list[str], timeout: int = 5) -> Optional[str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return None


def _detect_package_managers() -> list[str]:
    managers = []
    for name, binary in [
        ("apt", "apt-get"),
        ("dnf", "dnf"),
        ("yum", "yum"),
        ("pacman", "pacman"),
        ("zypper", "zypper"),
        ("brew", "brew"),
        ("apk", "apk"),
    ]:
        if shutil.which(binary):
            managers.append(name)
    return managers


def _detect_docker() -> tuple[bool, Optional[str]]:
    if not shutil.which("docker"):
        return False, None
    ver = _run(["docker", "--version"])
    return True, ver


def _is_docker_env() -> bool:
    if Path("/.dockerenv").exists():
        return True
    try:
        cgroup = Path("/proc/1/cgroup").read_text()
        if "docker" in cgroup or "containerd" in cgroup:
            return True
    except Exception:
        pass
    return False


def _is_lxc() -> bool:
    try:
        cgroup = Path("/proc/1/cgroup").read_text()
        return "lxc" in cgroup
    except Exception:
        return False


def _is_wsl() -> bool:
    try:
        release = Path("/proc/version").read_text().lower()
        return "microsoft" in release or "wsl" in release
    except Exception:
        return False


def detect_os() -> OSInfo:
    system = platform.system()
    info = OSInfo(
        system=system,
        kernel=platform.release(),
        architecture=platform.machine(),
        python_version=platform.python_version(),
    )

    if system == "Linux":
        # Parse /etc/os-release
        os_release = Path("/etc/os-release")
        if os_release.exists():
            data = {}
            for line in os_release.read_text().splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    data[k] = v.strip().strip('"')
            info.distro_id = data.get("ID")
            info.distro_name = data.get("NAME")
            info.distro_version = data.get("VERSION_ID") or data.get("VERSION")

        info.is_docker = _is_docker_env()
        info.is_lxc = _is_lxc()
        info.is_wsl = _is_wsl()

        # Supported: Ubuntu 22.04 / 24.04 primary
        if info.distro_id == "ubuntu" and info.distro_version in ("22.04", "24.04"):
            info.supported = True
        elif info.distro_id in ("ubuntu", "debian", "fedora", "arch"):
            info.supported = True
            info.notes.append(f"Primary support is Ubuntu 22.04/24.04; {info.distro_id} is best-effort")
        else:
            info.notes.append("OS not in primary support list; some features may fail")

    elif system == "Darwin":
        info.distro_id = "macos"
        info.distro_name = "macOS"
        info.distro_version = platform.mac_ver()[0]
        info.supported = True
        info.notes.append("macOS support is partial (Homebrew-based)")

    elif system == "Windows":
        info.distro_id = "windows"
        info.distro_name = "Windows"
        info.distro_version = platform.version()
        info.notes.append("Windows support via WSL or adapters only")
        info.supported = False

    info.package_managers = _detect_package_managers()
    info.docker_available, info.docker_version = _detect_docker()

    node = _run(["node", "--version"])
    if node:
        info.node_version = node.lstrip("v")

    git = _run(["git", "--version"])
    if git:
        info.git_version = git.replace("git version ", "")

    return info
