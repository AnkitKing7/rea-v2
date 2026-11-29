#!/usr/bin/env bash
# REA v2 doctor — Powered by AnkitCoder
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "REA v2 doctor — $ROOT"
command -v python3 >/dev/null && echo "OK python3 $(python3 --version)" || echo "MISS python3"
command -v node >/dev/null && echo "OK node $(node --version)" || echo "MISS node (UI)"
command -v docker >/dev/null && echo "OK docker" || echo "MISS docker (optional)"
[[ -f "$ROOT/.env" ]] && echo "OK .env" || echo "MISS .env (run ./install.sh)"
[[ -d "$ROOT/backend/.venv" ]] && echo "OK backend/.venv" || echo "MISS venv (run ./install.sh)"
[[ -d "$ROOT/frontend/node_modules" ]] && echo "OK frontend/node_modules" || echo "MISS npm install"
curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1 && echo "OK API :8000" || echo "API not running on :8000"
echo "Done."
