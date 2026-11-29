"""Hardware resource detection (CPU, RAM, disk, GPU)."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class GPUInfo:
    available: bool = False
    vendor: Optional[str] = None  # nvidia, amd, apple, intel
    model: Optional[str] = None
    memory_mb: Optional[int] = None
    driver: Optional[str] = None
    cuda_available: bool = False
    cuda_version: Optional[str] = None
    rocm_available: bool = False
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "vendor": self.vendor,
            "model": self.model,
            "memory_mb": self.memory_mb,
            "driver": self.driver,
            "cuda_available": self.cuda_available,
            "cuda_version": self.cuda_version,
            "rocm_available": self.rocm_available,
            "notes": self.notes,
        }


@dataclass
class HardwareInfo:
    cpu_model: Optional[str] = None
    cpu_cores_physical: Optional[int] = None
    cpu_cores_logical: Optional[int] = None
    ram_total_mb: Optional[int] = None
    ram_available_mb: Optional[int] = None
    disk_total_gb: Optional[float] = None
    disk_available_gb: Optional[float] = None
    disk_path: str = "/"
    gpu: GPUInfo = field(default_factory=GPUInfo)
    network_available: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "cpu_model": self.cpu_model,
            "cpu_cores_physical": self.cpu_cores_physical,
            "cpu_cores_logical": self.cpu_cores_logical,
            "ram_total_mb": self.ram_total_mb,
            "ram_available_mb": self.ram_available_mb,
            "disk_total_gb": self.disk_total_gb,
            "disk_available_gb": self.disk_available_gb,
            "disk_path": self.disk_path,
            "gpu": self.gpu.to_dict(),
            "network_available": self.network_available,
        }


def _run(cmd: list[str], timeout: int = 8) -> Optional[str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return None


def _meminfo() -> tuple[Optional[int], Optional[int]]:
    """Return (total_mb, available_mb) from /proc/meminfo."""
    try:
        data = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2:
                data[parts[0].rstrip(":")] = int(parts[1])  # kB
        total = data.get("MemTotal")
        avail = data.get("MemAvailable") or data.get("MemFree")
        return (
            total // 1024 if total else None,
            avail // 1024 if avail else None,
        )
    except Exception:
        return None, None


def _disk_usage(path: str = "/") -> tuple[Optional[float], Optional[float]]:
    try:
        usage = shutil.disk_usage(path)
        return round(usage.total / (1024**3), 2), round(usage.free / (1024**3), 2)
    except Exception:
        return None, None


def _cpu_info() -> tuple[Optional[str], Optional[int], Optional[int]]:
    model = None
    physical = None
    logical = os.cpu_count()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
        # physical cores approximation
        physical = logical
        if Path("/sys/devices/system/cpu/cpu0/topology/core_id").exists():
            cores = set()
            for p in Path("/sys/devices/system/cpu").glob("cpu[0-9]*"):
                core_id = p / "topology" / "core_id"
                if core_id.exists():
                    cores.add(core_id.read_text().strip())
            if cores:
                physical = len(cores)
    except Exception:
        pass
    if not model:
        model = platform.processor() or platform.machine()
    return model, physical, logical


def _detect_nvidia() -> GPUInfo:
    gpu = GPUInfo(vendor="nvidia")
    # nvidia-smi
    smi = _run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
    if smi:
        parts = [p.strip() for p in smi.split(",")]
        if len(parts) >= 3:
            gpu.available = True
            gpu.model = parts[0]
            try:
                gpu.memory_mb = int(float(parts[1]))
            except ValueError:
                pass
            gpu.driver = parts[2]
    # CUDA
    nvcc = _run(["nvcc", "--version"])
    if nvcc:
        gpu.cuda_available = True
        for line in nvcc.splitlines():
            if "release" in line.lower():
                gpu.cuda_version = line.strip()
                break
    if not gpu.available and shutil.which("nvidia-smi"):
        gpu.notes.append("nvidia-smi present but query failed")
    return gpu


def _detect_amd() -> GPUInfo:
    gpu = GPUInfo(vendor="amd")
    # rocm-smi or lspci
    rocm = _run(["rocm-smi", "--showproductname"])
    if rocm:
        gpu.available = True
        gpu.rocm_available = True
        gpu.model = rocm.splitlines()[-1].strip() if rocm else None
    return gpu


def _detect_apple() -> GPUInfo:
    gpu = GPUInfo(vendor="apple")
    if platform.system() == "Darwin":
        # system_profiler
        out = _run(["system_profiler", "SPDisplaysDataType"])
        if out and "Chipset Model" in out:
            gpu.available = True
            for line in out.splitlines():
                if "Chipset Model" in line:
                    gpu.model = line.split(":", 1)[1].strip()
                    break
            gpu.notes.append("Apple Silicon / Metal; no CUDA")
    return gpu


def _network_ok() -> bool:
    # Simple connectivity check without external deps
    try:
        import socket
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except Exception:
        return False


def detect_hardware() -> HardwareInfo:
    hw = HardwareInfo()
    hw.cpu_model, hw.cpu_cores_physical, hw.cpu_cores_logical = _cpu_info()
    hw.ram_total_mb, hw.ram_available_mb = _meminfo()
    hw.disk_total_gb, hw.disk_available_gb = _disk_usage("/")
    hw.network_available = _network_ok()

    # GPU detection priority
    nvidia = _detect_nvidia()
    if nvidia.available:
        hw.gpu = nvidia
    else:
        amd = _detect_amd()
        if amd.available:
            hw.gpu = amd
        else:
            apple = _detect_apple()
            if apple.available:
                hw.gpu = apple
            else:
                hw.gpu.notes.append("No discrete GPU detected (CPU-only mode)")

    return hw
