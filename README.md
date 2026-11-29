# REA v2 Ultimate — Full Ingredients & Details

```
 ____  _____    _      __     ______
|  _ \| ____|  / \     \ \   / /___ \
| |_) |  _|   / _ \     \ \ / /  __) |
|  _ <| |___ / ___ \     \ V /  / __/
|_| \_\_____/_/   \_\     \_/  |_____|
```

| Field | Value |
|-------|--------|
| **Product** | REA v2 Ultimate |
| **Brand** | **Powered by AnkitCoder** |
| **Version** | `2.0.0-ultimate` |
| **License** | MIT |
| **UI style** | Claude Code–like chat + slash commands |
| **Not a fork of** | [morluto/rea](https://github.com/morluto/rea) (separate product; optional MCP bridge only) |

---

## 0. Big picture — two layers of “REA”

| Layer | Whose? | What it is |
|-------|--------|------------|
| **REA v2 Ultimate** | **AnkitCoder (this repo)** | Website intelligence platform: Playwright, OCR, GitHub search, reconstruction, agents, Claude-style UI, own MCP host |
| **morluto/rea** | Upstream open source | Binary / JS / Electron reverse-engineering MCP + CLI (`rea-agents`). **Not copied into this tree.** Connected only via MCP if you install it officially |

**This README lists every ingredient of REA v2 in detail**, then how external morluto tools attach.

---

## 1. User-facing product ingredients

### 1.1 Claude-style UI (`frontend/`)

| Ingredient | Detail |
|------------|--------|
| **Stack** | Next.js 14, React 18, TypeScript, Tailwind, lucide-react |
| **Entry** | `frontend/src/app/page.tsx` |
| **Layout** | Left sidebar (status, agents, quick commands) + center chat + bottom composer |
| **Theme** | Near-black `#0a0a0a`, violet accents, monospace assistant replies |
| **Branding** | “Powered by AnkitCoder” in header, sidebar footer, message meta, composer hint |
| **Input** | Enter = send, Shift+Enter = newline, `/` opens command palette |
| **States** | `working…` spinner while API runs; honest error text on failure |

### 1.2 Slash commands (every command)

| Command | What happens (step by step) |
|---------|------------------------------|
| **`/clone <url>`** | (1) `POST /projects/` with website URL (2) `POST /analysis/start` Playwright + screenshots + OCR (3) `POST /reconstruction/generate` HTML scaffold (4) Reply with project id, page counts, output paths |
| **`/analyze <url>`** | Project create + analysis only (no reconstruct) |
| **`/reconstruct <project_id>`** | Scaffold only from already stored pages |
| **`/mcp`** | List configured MCP servers + connected tools |
| **`/rea-external`** | Detect official `rea` CLI / suggest morluto MCP register + connect URLs |
| **`/status`** | `/health` + `/system/status` + `/mcp/health` summary |
| **`/agents`** | `GET /api/v1/agents/` |
| **`/models`** | Provider health from AI gateway |
| **`/github <query>`** | GitHub repo search |
| **`/help`** | List commands |
| **`/clear`** | Clear local chat messages |

Natural language without `/` → routing hint (use slash for deterministic pipelines).

---

## 2. Own tools system (built into REA v2)

### 2.1 Website analysis (Playwright)

| Ingredient | Path / detail |
|------------|----------------|
| **Engine** | `backend/app/services/analysis/playwright_engine.py` |
| **Runner** | `backend/app/services/analysis/runner.py` (DB persist + OCR hook) |
| **API** | `POST /api/v1/analysis/start` |
| **Agent** | `website_discovery` |
| **SSRF guard** | `app/core/security.py` → `is_safe_url` before navigate |
| **Depth modes** | `shallow` 5 pages / depth 1 · `standard` 15/2 · `deep` 40/3 · `ultra` 80/4 |
| **Per page** | URL, path, title, meta description, HTTP status, same-domain links, section inventory |
| **Sections** | header, nav, hero, main, footer, section (CSS selectors + text preview + bbox + background) |
| **Screenshots** | Full-page PNG → `~/.rea/screenshots/<timestamp>/` · path on `WebsitePage.screenshot_path` |
| **If Playwright missing** | Clear error string — **no fake success** |

### 2.2 OCR

| Ingredient | Detail |
|------------|--------|
| **Module** | `backend/app/services/ocr/engine.py` |
| **API** | `POST /api/v1/ocr/extract` `{ "image_path": "..." }` |
| **Engine** | Tesseract via `pytesseract` + Pillow when installed |
| **Statuses** | `ok` · `failed` · `not_installed` |
| **In pipeline** | `/clone` and `/analyze` with `run_ocr: true` attach OCR preview on each page’s `analysis.ocr` |

### 2.3 GitHub research (own client)

| Ingredient | Detail |
|------------|--------|
| **Client** | `backend/app/services/github/client.py` (official REST API) |
| **API** | `GET /api/v1/github/search?q=...` |
| **Agent** | `github_research` |
| **Returns** | full_name, stars, forks, language, license, topics, html_url |
| **Token** | Optional `GITHUB_TOKEN` in env for rate limits |

### 2.4 Reconstruction (own)

| Ingredient | Detail |
|------------|--------|
| **Generator** | `backend/app/services/reconstruction/generator.py` |
| **API** | `POST /api/v1/reconstruction/generate` |
| **Agent** | `frontend_coding` |
| **Output** | `~/.rea/reconstructions/<project_id>/` + per-page `index.html` + `INDEX.html` |
| **Nature** | **Structural scaffold** from section text/names — not pixel-perfect clone, not asset theft |

### 2.5 Persistence (database)

| Ingredient | Detail |
|------------|--------|
| **Engine** | SQLAlchemy async — `backend/app/core/database.py` |
| **Models** | `Project`, `Website`, `WebsitePage`, `PageSection`, `AIProvider`, `AIModel`, `AgentDefinition`, `AgentTask` |
| **PKs** | Portable string UUIDs (Postgres **or** SQLite) |
| **Migrations** | Alembic scaffold under `backend/alembic/` |
| **Dev default** | `DATABASE_URL=sqlite+aiosqlite:///./rea_v2.db` |
| **Prod option** | Postgres via `docker-compose.yml` |

### 2.6 AI model gateway

| Ingredient | Detail |
|------------|--------|
| **Gateway** | `backend/app/providers/gateway.py` |
| **Adapters** | OpenAI-compatible paths (`openai_compatible.py`) |
| **API** | `/api/v1/models/...` provider health / list |
| **Config** | `.env`: `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OLLAMA_BASE_URL`, etc. |
| **Rule** | Unconfigured provider = honest offline/error, not fake models |

### 2.7 Own MCP host (built-in client)

| Ingredient | Detail |
|------------|--------|
| **Types + presets** | `backend/app/services/mcp/types.py` |
| **Config store** | `~/.rea/mcp.json` via `config_store.py` |
| **Stdio JSON-RPC** | `stdio_client.py` (initialize → tools/list → tools/call) |
| **Manager** | `manager.py` — connect / disconnect / call |
| **API** | `/api/v1/mcp/*` |
| **Agent** | `mcp_tools` (`list` · `connect` · `call`) |

**Built-in presets**

| Preset | Typical command | Purpose |
|--------|-----------------|---------|
| `filesystem` | `npx @modelcontextprotocol/server-filesystem` | Files in allowlisted dir |
| `git` | `uvx mcp-server-git` | Local git tools |
| `fetch` | `uvx mcp-server-fetch` | URL → markdown |
| `memory` | `npx @modelcontextprotocol/server-memory` | Memory graph |
| `everything` | `npx @modelcontextprotocol/server-everything` | Test server |
| `rea-external` | `npx rea-agents@latest mcp` | Hint for morluto bridge |

Connect is **real subprocess**. Missing binary → `not_installed` / error — never fake `CONNECTED`.

### 2.8 Coding-agent detection

| Ingredient | Detail |
|------------|--------|
| **Module** | `backend/app/services/coding_agents.py` |
| **API** | `GET /api/v1/coding-agents/` |
| **Detects** | Aider, Continue, Claude Code CLI if on `PATH` |
| **Statuses** | `VERIFIED` · `INSTALLED` · `NOT_FOUND` |

### 2.9 Installer & CLI

| Ingredient | Detail |
|------------|--------|
| **`./install.sh`** | Modes: `auto` · `minimal` · `full` · `docker`; creates `.env`, venv, optional npm, optional Playwright |
| **`scripts/doctor.sh`** | Checks python, node, docker, `.env`, venv, API health |
| **`scripts/rea`** | Terminal entry (`rea` CLI package under `cli/rea_cli/`) |
| **`installer/`** | OS/hardware detection, planner, local AI runtime helpers |
| **Brand** | Install banners: Powered by AnkitCoder |

---

## 3. Agent system (each agent)

Full reference also in **[AGENTS.md](AGENTS.md)**.

| # | Name | Role | File | Does |
|---|------|------|------|------|
| 1 | `master_orchestrator` | orchestration | `agents/orchestrator.py` | High-level coordination of multi-step goals |
| 2 | `website_discovery` | analysis | `agents/website_discovery.py` | Runs Playwright runner for `project_id` |
| 3 | `github_research` | research | `agents/github_research.py` | GitHub search → repo list + evidence |
| 4 | `frontend_coding` | coding | `agents/frontend_coding.py` | Writes reconstruction HTML from DB pages |
| 5 | `mcp_tools` | tools | `agents/mcp_agent.py` | MCP list / connect / call |

**API**

```http
GET  /api/v1/agents/
POST /api/v1/agents/run
{
  "agent_name": "website_discovery",
  "project_id": "<uuid>",
  "input_data": { "depth": "shallow", "run_ocr": true },
  "depth": "shallow"
}
```

**Contract:** status is always real (`completed` / `failed`); `evidence` + `error` fields; no fabricated progress.

**Registry:** `backend/app/agents/registry.py` registers all five on startup.

---

## 4. External REA (morluto) — ingredients of the *bridge only*

| Ingredient | Detail |
|------------|--------|
| **Upstream** | https://github.com/morluto/rea |
| **npm** | `rea-agents` · setup: `npx rea-agents@latest setup` |
| **Our detector** | `backend/app/services/external_rea.py` |
| **API** | `GET /api/v1/external-rea/status` · `POST /api/v1/external-rea/register-mcp` |
| **UI** | `/rea-external` |
| **Docs** | `docs/MORLUTO_REA_BRIDGE.md` |
| **What we do NOT do** | Copy their TypeScript monorepo, claim their stars, or replace their official install |

**After official install on your machine:**

```bash
curl -X POST http://localhost:8000/api/v1/external-rea/register-mcp
curl -X POST http://localhost:8000/api/v1/mcp/servers/morluto-rea/connect
```

Then their tools appear under `/mcp` and `mcp_tools` agent `call` action.

---

## 5. HTTP API map (complete surface)

| Prefix | Ingredients |
|--------|-------------|
| `GET /health` | Liveness, version |
| `/api/v1/projects` | CRUD projects + nested websites |
| `/api/v1/analysis` | Start Playwright job |
| `/api/v1/ocr` | OCR on image path |
| `/api/v1/github` | Repo search |
| `/api/v1/reconstruction` | Generate scaffold |
| `/api/v1/agents` | List + run |
| `/api/v1/models` | AI providers |
| `/api/v1/mcp` | Servers, presets, connect, tools, call |
| `/api/v1/external-rea` | morluto detect + register |
| `/api/v1/system` | Aggregated status |
| `/api/v1/coding-agents` | Local coding CLI detect |

OpenAPI: http://localhost:8000/docs  

---

## 6. `/clone` pipeline (automatic sequence)

```
User: /clone https://example.com
        │
        ├─► POST /api/v1/projects/
        │     name, website_url, analysis_depth
        │
        ├─► POST /api/v1/analysis/start
        │     Playwright → pages, sections, screenshots, OCR
        │     DB: WebsitePage + PageSection
        │
        └─► POST /api/v1/reconstruction/generate
              static HTML under ~/.rea/reconstructions/<project_id>/
              project.status → reconstructed
```

---

## 7. Repository folder ingredients

```
rea-v2-ultimate/
├── README.md                 ← this full ingredients doc
├── AGENTS.md                 ← agent-by-agent API reference
├── FINAL_DELIVERABLE.txt
├── LICENSE · CONTRIBUTING.md · .env.example · .gitignore
├── install.sh                ← root installer (auto/minimal/full/docker)
├── docker-compose.yml        ← Postgres + Redis
├── backend/
│   ├── requirements.txt
│   ├── alembic/ + alembic.ini
│   └── app/
│       ├── main.py           ← FastAPI app + routers + lifespan
│       ├── api/              ← projects, analysis, ocr, github, reconstruction,
│       │                       agents, models, mcp, system, coding_agents, external_rea
│       ├── agents/           ← 5 agents + base + registry
│       ├── services/
│       │   ├── analysis/     ← Playwright engine + runner
│       │   ├── ocr/
│       │   ├── github/
│       │   ├── reconstruction/
│       │   ├── mcp/          ← types, config, stdio client, manager
│       │   ├── external_rea.py
│       │   └── coding_agents.py
│       ├── models/           ← SQLAlchemy models
│       ├── providers/        ← AI gateway
│       ├── core/             ← config, database, security
│       └── schemas/
├── frontend/                 ← Claude-style Next.js UI
├── cli/rea_cli/              ← terminal commands
├── scripts/                  ← rea, install.sh, doctor.sh
├── installer/                ← OS/hardware/planner/local AI helpers
└── docs/                     ← PHASE1–5, MORLUTO bridge, architecture
```

---

## 8. Config & data directories

| Item | Location |
|------|----------|
| Env template | `.env.example` → copy to `.env` |
| MCP server list | `~/.rea/mcp.json` |
| Screenshots | `~/.rea/screenshots/` |
| Reconstructions | `~/.rea/reconstructions/` |
| SQLite DB (dev) | `./rea_v2.db` or path in `DATABASE_URL` |

---

## 9. Install & run (ingredients in order)

```bash
chmod +x install.sh && ./install.sh          # or: ./install.sh full
cd backend && source .venv/bin/activate
export DATABASE_URL=sqlite+aiosqlite:///./rea_v2.db
uvicorn app.main:app --reload --port 8000

cd frontend && npm install && npm run dev    # http://localhost:3000
```

Optional analysis browsers: `playwright install chromium`  
Optional OCR: system `tesseract-ocr` + `pip install pytesseract pillow`  
Optional morluto: `npx rea-agents@latest setup` then register-mcp + connect  

---

## 10. Security ingredients

- URL allowlist / private IP block before browser navigation  
- Authorized targets only (policy + UI copy)  
- Secrets via env — never log raw API keys  
- MCP connect explicit; tool calls via API/agent only  
- Reconstruction = structural evidence, not a claim of full visual or legal duplication of third-party sites  
- morluto/rea install only from **official** npm/GitHub sources  

---

## 11. Phase map (what was built)

| Phase | Ingredients delivered |
|-------|------------------------|
| 1 | SQLAlchemy models, projects API, SQLite/Postgres |
| 2 | Playwright analysis engine + discovery agent |
| 3 | Screenshots, OCR, GitHub client + agent |
| 4 | Reconstruction generator + frontend_coding agent |
| 5 | MCP host, system status, coding-agent detect, external REA bridge |
| UI | Claude-style chat, `/clone` pipeline, AnkitCoder brand |
| Ops | `install.sh`, doctor, docker-compose, docs |

---

## 12. Disclaimer

Use only on websites and software you are **authorized** to analyze.  
REA v2 Ultimate is independent of morluto/rea; the optional bridge does not grant their licenses for Hopper/IDA/etc.  
**Powered by AnkitCoder.**

## License

[MIT](LICENSE)
