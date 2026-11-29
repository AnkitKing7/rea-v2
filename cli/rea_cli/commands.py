"""Command registry and handlers for the REA terminal."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable, Optional

from installer.core import InstallerEngine
from installer.planner import InstallMode
from installer.ai_runtime_manager import discover_runtimes, recommend_models
from installer.verification import verify_all


CommandHandler = Callable[[list[str]], Any]


class CommandRegistry:
    def __init__(self):
        self._commands: dict[str, tuple[str, CommandHandler]] = {}
        self.engine = InstallerEngine()

    def register(self, name: str, help_text: str, handler: CommandHandler) -> None:
        self._commands[name] = (help_text, handler)

    def get(self, name: str) -> Optional[tuple[str, CommandHandler]]:
        return self._commands.get(name)

    def list_commands(self) -> list[tuple[str, str]]:
        return sorted((n, h) for n, (h, _) in self._commands.items())


def build_registry() -> CommandRegistry:
    reg = CommandRegistry()

    def cmd_help(args: list[str]) -> None:
        print("\nAvailable commands:\n")
        for name, help_text in reg.list_commands():
            print(f"  {name:<22} {help_text}")
        print()

    def cmd_version(args: list[str]) -> None:
        from cli.rea_cli import __version__
        print(f"REA v{__version__}")

    def cmd_system_scan(args: list[str]) -> None:
        reg.engine.print_scan()

    def cmd_system_info(args: list[str]) -> None:
        scan = reg.engine.system_scan()
        print(json.dumps(scan, indent=2))

    def cmd_system_health(args: list[str]) -> None:
        asyncio.get_event_loop().run_until_complete(_health())

    async def _health():
        v = await verify_all()
        print(json.dumps(v, indent=2))

    def cmd_system_doctor(args: list[str]) -> None:
        print("Running system doctor...")
        reg.engine.print_scan()
        asyncio.get_event_loop().run_until_complete(_doctor())

    async def _doctor():
        report = await reg.engine.full_report(mode="minimal")
        summary = report["status_summary"]
        print("\n--- Doctor Summary ---")
        print(f" OS supported        : {summary['os_supported']}")
        print(f" Safe to proceed     : {summary['safe_to_proceed']}")
        print(f" Runtimes installed  : {summary['runtimes_installed']}")
        print(f" Runtimes connected  : {summary['runtimes_connected']}")
        if report["plan"]["blockers"]:
            print("\nBlockers:")
            for b in report["plan"]["blockers"]:
                print(f"  ! {b}")
        if report["plan"]["warnings"]:
            print("\nWarnings:")
            for w in report["plan"]["warnings"]:
                print(f"  ~ {w}")
        print(f"\nFull report saved to: {reg.engine.report_path}")

    def cmd_install_plan(args: list[str]) -> None:
        mode = args[0] if args else "minimal"
        plan = reg.engine.create_plan(mode)
        data = plan.to_dict()
        print(f"\nInstallation plan (mode={mode})")
        print(f" Safe to proceed: {data['safe_to_proceed']}")
        print(f" Est. disk: {data['total_disk_mb']} MB\n")
        for step in data["steps"]:
            flag = ""
            if step["requires_approval"]:
                flag = " [APPROVAL]"
            if step["requires_root"]:
                flag += " [ROOT]"
            print(f"  [{step['action']:8}] {step['id']:<16} {step['description']}{flag}")
            if step["reason"]:
                print(f"             reason: {step['reason']}")
        if data["blockers"]:
            print("\nBlockers:")
            for b in data["blockers"]:
                print(f"  ! {b}")
        if data["warnings"]:
            print("\nWarnings:")
            for w in data["warnings"]:
                print(f"  ~ {w}")
        print("\nNo changes applied. Use /install apply after review (not yet auto-executed).")

    def cmd_models(args: list[str]) -> None:
        sub = args[0] if args else "list"
        if sub in ("list", "local", "available"):
            asyncio.get_event_loop().run_until_complete(_models_list())
        elif sub == "recommend":
            asyncio.get_event_loop().run_until_complete(_models_recommend())
        else:
            print("Usage: /models [list|recommend]")

    async def _models_list():
        runtimes = await discover_runtimes()
        for rt in runtimes:
            print(f"\n[{rt.name}] status={rt.status.value} endpoint={rt.endpoint}")
            if rt.version:
                print(f"  version: {rt.version}")
            if rt.models:
                for m in rt.models:
                    print(f"  - {m.get('name')}")
            else:
                print("  (no models or runtime not connected)")

    async def _models_recommend():
        scan = reg.engine.system_scan()
        hw = scan["hardware"]
        recs = recommend_models(hw.get("ram_total_mb"), (hw.get("gpu") or {}).get("memory_mb"))
        print("\nRecommended models for this hardware:\n")
        for r in recs:
            print(f"  {r['name']:<24} ~{r['approx_ram_mb']} MB  coding={r['coding']} vision={r['vision']}")
            print(f"    {r['reason']}")

    def cmd_agents(args: list[str]) -> None:
        print("\nRegistered coding agent adapters (status):")
        agents = [
            ("claude-code", "Claude Code", "NOT_INSTALLED"),
            ("codex", "OpenAI Codex", "NOT_INSTALLED"),
            ("aider", "Aider", "NOT_INSTALLED"),
            ("continue", "Continue", "NOT_INSTALLED"),
            ("openhands", "OpenHands", "NOT_INSTALLED"),
        ]
        for aid, name, status in agents:
            print(f"  {aid:<16} {name:<20} {status}")
        print("\nUse /connect agents to install and authenticate (official methods only).")

    def cmd_connect(args: list[str]) -> None:
        print("\n/connect — Integration selector")
        print("  Categories:")
        print("    A. Coding Agents (claude-code, codex, aider, ...)")
        print("    B. Local AI      (ollama, localai, llama.cpp, ...)")
        print("    C. Cloud AI      (openai, anthropic, openrouter, gemini)")
        print("    D. MCP Servers")
        print("\nDetection only in this phase. Installation requires explicit approval.")
        asyncio.get_event_loop().run_until_complete(_connect_detect())

    async def _connect_detect():
        runtimes = await discover_runtimes()
        for rt in runtimes:
            print(f"  {rt.name}: {rt.status.value}")

    def cmd_status(args: list[str]) -> None:
        from cli.rea_cli import __version__
        print(f"REA {__version__}")
        reg.engine.print_scan()

    def cmd_exit(args: list[str]) -> str:
        return "EXIT"

    
    def cmd_mcp(args: list[str]) -> None:
        sub = args[0] if args else "list"
        from app.services.mcp.manager import mcp_manager
        mcp_manager.load()
        if sub in ("list", "servers"):
            for s in mcp_manager.list_configs():
                print(f"  {s['name']:<16} enabled={s.get('enabled')} status={s.get('runtime_status')} tools={s.get('tool_count')}")
        elif sub == "presets":
            for s in mcp_manager.list_presets():
                print(f"  {s['name']:<16} {s.get('description','')[:60]}")
        elif sub == "health":
            print(mcp_manager.health())
        else:
            print("Usage: /mcp [list|presets|health]")

    def cmd_connect_mcp(args: list[str]) -> None:
        print("Use API POST /api/v1/mcp/servers/{name}/connect after enabling a preset.")
        print("CLI connect runs async connect — prefer: curl or dashboard.")
        from app.services.mcp.manager import mcp_manager
        import asyncio
        name = args[0] if args else None
        if not name:
            print("Usage: /connect mcp <preset-name>")
            return
        mcp_manager.load()
        try:
            snap = asyncio.get_event_loop().run_until_complete(mcp_manager.connect(name))
            print("Connected:", snap.get("name"), "tools=", len(snap.get("tools") or []))
            for t in (snap.get("tools") or [])[:10]:
                print(f"  - {t.get('name')}: {t.get('description','')[:50]}")
        except Exception as e:
            print("Connect failed:", e)


    # Register
    reg.register("/help", "Show available commands", cmd_help)
    reg.register("/version", "Show REA version", cmd_version)
    reg.register("/status", "Quick system status", cmd_status)
    reg.register("/system", "Alias for /system scan", cmd_system_scan)
    reg.register("/system scan", "Detect OS and hardware", cmd_system_scan)
    reg.register("/system info", "JSON system info", cmd_system_info)
    reg.register("/system health", "Verify binaries and runtimes", cmd_system_health)
    reg.register("/system doctor", "Full diagnostic report", cmd_system_doctor)
    reg.register("/install plan", "Show installation plan (no changes)", cmd_install_plan)
    reg.register("/models", "List / recommend local models", cmd_models)
    reg.register("/agents", "List coding agent adapters", cmd_agents)
    reg.register("/connect", "Detect integrations", cmd_connect)
    reg.register("/mcp", "MCP servers list|presets|health", cmd_mcp)
    reg.register("/connect mcp", "Connect MCP server by name", cmd_connect_mcp)
    reg.register("/exit", "Exit the terminal", cmd_exit)
    reg.register("/quit", "Exit the terminal", cmd_exit)

    return reg
