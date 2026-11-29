"""REA interactive terminal entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on path when run as script
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.rea_cli.banner import print_banner
from cli.rea_cli.commands import build_registry
from cli.rea_cli import __version__


def run_interactive() -> int:
    print_banner(__version__)
    registry = build_registry()

    # One-shot startup scan summary
    try:
        scan = registry.engine.system_scan()
        os_ = scan["os"]
        print(f"  Host     : {os_.get('distro_name') or os_.get('system')} {os_.get('distro_version') or ''}")
        print(f"  Supported: {os_.get('supported')}")
        print(f"  Python   : {os_.get('python_version')}")
        print("-" * 50)
    except Exception as e:
        print(f"  (scan warning: {e})")

    while True:
        try:
            line = input("rea> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0

        if not line:
            continue

        # Parse command
        if line.startswith("/"):
            # Support multi-word commands like "/system scan"
            matched = None
            args: list[str] = []
            for name, (help_text, handler) in sorted(
                ((n, v) for n, v in registry._commands.items()),
                key=lambda x: -len(x[0]),
            ):
                if line == name or line.startswith(name + " "):
                    matched = handler
                    rest = line[len(name):].strip()
                    args = rest.split() if rest else []
                    break

            if matched is None:
                # try first token only
                parts = line.split()
                cmd = parts[0]
                entry = registry.get(cmd)
                if entry:
                    matched = entry[1]
                    args = parts[1:]
                else:
                    print(f"Unknown command: {cmd}. Type /help")
                    continue

            result = matched(args)
            if result == "EXIT":
                print("Bye.")
                return 0
        else:
            # Natural language placeholder
            print("Natural-language tasks will be routed to the coding engine.")
            print("For now use slash commands. Example: /system doctor")
            print(f"You said: {line}")

    return 0


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]

    if not argv:
        return run_interactive()

    # Non-interactive shortcuts
    if argv[0] in ("--version", "-V"):
        print(f"REA {__version__}")
        return 0
    if argv[0] in ("--help", "-h"):
        print("Usage: rea [--version] [--help] [doctor|scan|plan]")
        print("       rea                 # interactive terminal")
        print("       rea doctor          # system doctor")
        print("       rea scan            # system scan")
        return 0

    registry = build_registry()
    cmd = argv[0]
    if cmd == "doctor":
        registry.get("/system doctor")[1]([])
        return 0
    if cmd == "scan":
        registry.get("/system scan")[1]([])
        return 0
    if cmd == "plan":
        mode = argv[1] if len(argv) > 1 else "minimal"
        registry.get("/install plan")[1]([mode])
        return 0

    print(f"Unknown argument: {cmd}. Try: rea --help")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
