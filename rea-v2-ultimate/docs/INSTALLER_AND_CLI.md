# REA Universal AI Installer & Coding Terminal

## Modules added

### 1. Installer (`installer/`)

| Module | Purpose |
|--------|---------|
| `os_detector.py` | OS, distro, container/VM/WSL, package managers, Python/Node/Git/Docker |
| `hardware_detector.py` | CPU, RAM, disk, NVIDIA/AMD/Apple GPU, CUDA, network |
| `planner.py` | Mode-aware installation plan (minimal / full_ai / development…) |
| `ai_runtime_manager.py` | Ollama / LocalAI discovery, health, model list, recommendations |
| `core.py` | Orchestration, scan, full report |
| `verification.py` | Binary + runtime verification |

**Safety rules enforced:**
- Plan is shown before any system change
- Root / large downloads require approval flags
- No automatic `curl | bash` root installs in the default path
- Model recommendations respect RAM/VRAM budget
- Unsupported OS is reported, not forced

### 2. CLI Terminal (`cli/rea_cli/`)

Command: `rea` (via `scripts/rea` or `python -m cli.rea_cli.main`)

Implemented commands:
- `/help`, `/version`, `/status`, `/exit`
- `/system scan`, `/system info`, `/system health`, `/system doctor`
- `/install plan [mode]`
- `/models`, `/models recommend`
- `/agents`, `/connect`

Natural-language routing and full coding-agent adapters are scaffolded and marked clearly.

## Usage

```bash
cd rea-v2-ultimate
export PYTHONPATH=$PWD

# System scan
python3 install.py --scan-only
./scripts/rea scan

# Doctor
./scripts/doctor.sh
./scripts/rea doctor

# Installation plan (no changes)
python3 install.py --plan-only --mode minimal
./scripts/rea plan full_ai

# Interactive terminal
./scripts/rea
```

## Current limitations (honest)

| Feature | Status |
|---------|--------|
| OS / hardware detection | **Working** (tested on Ubuntu 24.04) |
| Installation planning | **Working** (plan-only by default) |
| Ollama detection + model list | **Working** when Ollama is running |
| Automatic root package install | **Not enabled** (approval required; not auto-run) |
| Claude Code / Codex adapters | **Detected as NOT_INSTALLED**; official install paths only |
| Full multi-agent coding engine | Scaffolded; needs model provider wiring |
| MCP client | Not yet implemented |
| Self-healing auto-repair | Diagnosis + plan only; no unattended root repair |

## Acceptance tests run

1. OS detection → Ubuntu 24.04, supported=True  
2. CPU / RAM / disk detection → real values  
3. GPU detection → correctly reported none  
4. Package managers → apt  
5. Network → True  
6. `/install plan minimal` → safe plan, no root steps applied  
7. `rea doctor` → report written to `~/.rea/last_install_report.json`  
8. `rea --version` → 2.0.0-ultimate  

Next: wire Phase 1 DB, then Playwright analysis, then official coding-agent install adapters with approval gates.
