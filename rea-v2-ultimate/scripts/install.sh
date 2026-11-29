#!/usr/bin/env bash
# REA v2 Ultimate — installer
# Powered by AnkitCoder
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

MODE="${1:-auto}"   # auto | minimal | full | docker
SKIP_FRONTEND=0
SKIP_PLAYWRIGHT=0

for arg in "$@"; do
  case "$arg" in
    --minimal) MODE=minimal ;;
    --full) MODE=full ;;
    --docker) MODE=docker ;;
    --skip-frontend) SKIP_FRONTEND=1 ;;
    --skip-playwright) SKIP_PLAYWRIGHT=1 ;;
    -h|--help)
      cat << HELP
REA v2 Ultimate installer — Powered by AnkitCoder

Usage: ./install.sh [mode] [flags]

Modes:
  auto       (default) SQLite backend + frontend if Node present
  minimal    Backend only, SQLite, no Playwright browsers
  full       Backend + frontend + Playwright chromium
  docker     Start Postgres/Redis via docker compose, then backend

Flags:
  --skip-frontend
  --skip-playwright
  -h, --help

After install:
  ./scripts/rea doctor
  Backend:  cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000
  Frontend: cd frontend && npm run dev
HELP
      exit 0
      ;;
  esac
done

echo "=============================================="
echo " REA v2 Ultimate — Install"
echo " Powered by AnkitCoder"
echo " Mode: $MODE"
echo "=============================================="

# --- OS ---
OS="unknown"
if [[ -f /etc/os-release ]]; then
  # shellcheck source=/dev/null
  . /etc/os-release
  OS="${ID:-unknown}"
  echo "[os] $PRETTY_NAME"
elif [[ "$(uname)" == "Darwin" ]]; then
  OS="macos"
  echo "[os] macOS $(uname -r)"
else
  echo "[os] $(uname -s)"
fi

# --- Python ---
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 required"
  exit 1
fi
echo "[python] $(python3 --version)"

# --- Node (optional unless frontend) ---
HAS_NODE=0
if command -v node >/dev/null 2>&1; then
  HAS_NODE=1
  echo "[node] $(node --version)"
else
  echo "[node] not found (frontend install will skip)"
fi

# --- Docker (optional) ---
HAS_DOCKER=0
if command -v docker >/dev/null 2>&1; then
  HAS_DOCKER=1
  echo "[docker] $(docker --version | head -1)"
else
  echo "[docker] not found (OK for SQLite mode)"
fi

# --- .env ---
if [[ ! -f .env ]]; then
  if [[ -f .env.example ]]; then
    cp .env.example .env
    echo "[env] created .env from .env.example — edit API keys when needed"
  else
    cat > .env << 'ENV'
APP_NAME=REA v2 Ultimate
APP_ENV=development
DATABASE_URL=sqlite+aiosqlite:///./rea_v2.db
API_PREFIX=/api/v1
ENV
    echo "[env] wrote minimal .env (SQLite)"
  fi
else
  echo "[env] .env exists"
fi

# Prefer SQLite for auto/minimal unless docker mode
if [[ "$MODE" != "docker" ]]; then
  if ! grep -q 'sqlite+aiosqlite' .env 2>/dev/null; then
    echo "[env] hint: for no-Docker use DATABASE_URL=sqlite+aiosqlite:///./rea_v2.db"
  fi
fi

# --- Docker infra ---
if [[ "$MODE" == "docker" ]]; then
  if [[ "$HAS_DOCKER" -ne 1 ]]; then
    echo "ERROR: docker mode requires Docker"
    exit 1
  fi
  echo "[docker] starting postgres + redis..."
  docker compose up -d postgres redis || docker-compose up -d postgres redis
fi

# --- Backend venv ---
echo "[backend] virtualenv + pip..."
cd backend
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck source=/dev/null
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q || pip install -r requirements.txt

if [[ "$MODE" == "full" || "$MODE" == "auto" ]] && [[ "$SKIP_PLAYWRIGHT" -eq 0 ]]; then
  if python -c "import playwright" 2>/dev/null; then
    echo "[playwright] package present"
    if [[ "$MODE" == "full" ]]; then
      echo "[playwright] installing chromium (may take a while)..."
      playwright install chromium || echo "[playwright] browser install failed — analysis needs: playwright install chromium"
    else
      echo "[playwright] skip browser download in auto (run: playwright install chromium)"
    fi
  else
    echo "[playwright] not in requirements fully — optional: pip install playwright && playwright install chromium"
  fi
fi
deactivate 2>/dev/null || true
cd "$ROOT"

# --- Frontend ---
if [[ "$SKIP_FRONTEND" -eq 1 ]]; then
  echo "[frontend] skipped"
elif [[ "$MODE" == "minimal" ]]; then
  echo "[frontend] skipped (minimal)"
elif [[ "$HAS_NODE" -eq 1 ]]; then
  echo "[frontend] npm install..."
  (cd frontend && npm install)
else
  echo "[frontend] Node missing — skip. Install Node 20+ for UI."
fi

# --- scripts executable ---
chmod +x scripts/rea scripts/install.sh install.sh 2>/dev/null || true
chmod +x scripts/doctor.sh 2>/dev/null || true

echo ""
echo "=============================================="
echo " Install finished — Powered by AnkitCoder"
echo "=============================================="
echo ""
echo " Start API:"
echo "   cd backend && source .venv/bin/activate"
echo "   export DATABASE_URL=\${DATABASE_URL:-sqlite+aiosqlite:///./rea_v2.db}"
echo "   uvicorn app.main:app --reload --port 8000"
echo ""
echo " Start UI:"
echo "   cd frontend && npm run dev"
echo "   → http://localhost:3000"
echo ""
echo " Chat commands: /clone <url>  /status  /mcp  /rea-external"
echo " Doctor: ./scripts/rea doctor   or  ./scripts/doctor.sh"
echo ""
