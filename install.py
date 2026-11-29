#!/usr/bin/env python3
"""REA Universal AI Installer entry (safe, plan-first)."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from installer.core import InstallerEngine


def main() -> int:
    parser = argparse.ArgumentParser(description="REA Universal AI Installer")
    parser.add_argument("--mode", default="minimal", choices=["minimal", "automatic", "full_ai", "development", "manual"])
    parser.add_argument("--scan-only", action="store_true", help="Only run system scan")
    parser.add_argument("--plan-only", action="store_true", help="Show plan, do not install")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    engine = InstallerEngine()

    if args.scan_only:
        scan = engine.system_scan()
        if args.json:
            print(json.dumps(scan, indent=2))
        else:
            engine.print_scan()
        return 0

    if args.plan_only or True:  # default is plan-only for safety
        plan = engine.create_plan(args.mode)
        data = plan.to_dict()
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            print(f"Installation plan (mode={args.mode})")
            print(f"Safe to proceed: {data['safe_to_proceed']}")
            for step in data["steps"]:
                print(f"  [{step['action']}] {step['id']}: {step['description']}")
            if data["blockers"]:
                print("Blockers:", data["blockers"])
            print("\nNo automatic root installs are performed in this phase.")
            print("Review the plan, then use approved steps manually or via REA terminal.")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
