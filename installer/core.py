"""REA Universal AI Installer core orchestration."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from installer.os_detector import detect_os, OSInfo
from installer.hardware_detector import detect_hardware, HardwareInfo
from installer.planner import InstallationPlan, InstallMode, build_plan
from installer.ai_runtime_manager import discover_runtimes, recommend_models, RuntimeInfo


class InstallerEngine:
    """Main entry for system scan, planning and reporting."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or Path.home() / ".rea"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.report_path = self.data_dir / "last_install_report.json"

    def system_scan(self) -> dict[str, Any]:
        os_info = detect_os()
        hardware = detect_hardware()
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "os": os_info.to_dict(),
            "hardware": hardware.to_dict(),
        }

    def create_plan(self, mode: str = "minimal") -> InstallationPlan:
        try:
            m = InstallMode(mode)
        except ValueError:
            m = InstallMode.MINIMAL
        return build_plan(mode=m)

    async def full_report(self, mode: str = "minimal") -> dict[str, Any]:
        scan = self.system_scan()
        plan = self.create_plan(mode)
        runtimes = await discover_runtimes()
        hw = plan.hardware
        recommendations = recommend_models(
            ram_mb=hw.ram_total_mb,
            vram_mb=hw.gpu.memory_mb,
            coding=True,
        )

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": "2.0.0-ultimate",
            "os": scan["os"],
            "hardware": scan["hardware"],
            "plan": plan.to_dict(),
            "runtimes": [r.to_dict() for r in runtimes],
            "model_recommendations": recommendations,
            "status_summary": {
                "os_supported": plan.os_info.supported,
                "safe_to_proceed": plan.to_dict()["safe_to_proceed"],
                "runtimes_connected": sum(
                    1 for r in runtimes if r.status.value == "CONNECTED"
                ),
                "runtimes_installed": sum(
                    1 for r in runtimes if r.status.value in ("INSTALLED", "CONNECTED", "VERIFIED")
                ),
            },
        }

        self.report_path.write_text(json.dumps(report, indent=2))
        return report

    def print_scan(self) -> None:
        scan = self.system_scan()
        os_ = scan["os"]
        hw = scan["hardware"]
        print("=" * 60)
        print(" REA System Scan")
        print("=" * 60)
        print(f" OS          : {os_.get('distro_name') or os_.get('system')} {os_.get('distro_version') or ''}")
        print(f" Kernel      : {os_.get('kernel')}")
        print(f" Arch        : {os_.get('architecture')}")
        print(f" Supported   : {os_.get('supported')}")
        print(f" Docker env  : {os_.get('is_docker')}")
        print(f" Package mgr : {', '.join(os_.get('package_managers') or []) or 'none'}")
        print(f" Python      : {os_.get('python_version')}")
        print(f" Node        : {os_.get('node_version') or 'not found'}")
        print(f" Git         : {os_.get('git_version') or 'not found'}")
        print(f" Docker      : {os_.get('docker_version') or 'not found'}")
        print("-" * 60)
        print(f" CPU         : {hw.get('cpu_model')}")
        print(f" Cores       : {hw.get('cpu_cores_physical')} phys / {hw.get('cpu_cores_logical')} logical")
        print(f" RAM         : {hw.get('ram_available_mb')} / {hw.get('ram_total_mb')} MB available")
        print(f" Disk        : {hw.get('disk_available_gb')} / {hw.get('disk_total_gb')} GB free")
        gpu = hw.get("gpu") or {}
        print(f" GPU         : {gpu.get('model') or 'none'} ({gpu.get('vendor') or 'n/a'})")
        if gpu.get("memory_mb"):
            print(f" GPU VRAM    : {gpu.get('memory_mb')} MB")
        print(f" CUDA        : {gpu.get('cuda_available')}")
        print(f" Network     : {hw.get('network_available')}")
        print("=" * 60)
