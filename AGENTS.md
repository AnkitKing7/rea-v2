# REA v2 — Agent reference

All agents register in `backend/app/agents/registry.py` and expose:

```http
GET  /api/v1/agents/
POST /api/v1/agents/run
{
  "agent_name": "<name>",
  "input_data": { ... },
  "project_id": "optional",
  "depth": "optional"
}
```

Task results always carry real status (`completed` / `failed`) and evidence — never fabricated success.

---

## 1. `master_orchestrator`

| Field | Value |
|-------|--------|
| **Display** | Master Orchestrator |
| **Role** | orchestration |
| **File** | `backend/app/agents/orchestrator.py` |
| **Purpose** | Plan and coordinate multi-agent workflows; high-level routing |

**Typical input**

```json
{ "goal": "analyze and reconstruct site", "project_id": "..." }
```

**Notes**  
Extensible hub for sequencing discovery → research → coding agents.

---

## 2. `website_discovery`

| Field | Value |
|-------|--------|
| **Display** | Website Discovery Agent |
| **Role** | analysis |
| **File** | `backend/app/agents/website_discovery.py` |
| **Permissions** | browser.navigate, browser.screenshot, db.write |
| **Purpose** | Run Playwright analysis for a project website and persist pages/sections |

**Input**

```json
{
  "project_id": "<uuid>",
  "website_id": "optional",
  "depth": "shallow|standard|deep|ultra",
  "run_ocr": true
}
```

**Output (success)**  
`pages_found`, `screenshots_captured`, `screenshot_dir`, `ocr` summaries, `engine: playwright`

**Fails when**  
Missing project/website, SSRF block, Playwright not installed, navigation errors (errors listed honestly).

---

## 3. `github_research`

| Field | Value |
|-------|--------|
| **Display** | GitHub Research Agent |
| **Role** | research |
| **File** | `backend/app/agents/github_research.py` |
| **Permissions** | github.search, github.read |
| **Purpose** | Search public GitHub repositories |

**Input**

```json
{ "query": "playwright ocr", "per_page": 8 }
```

**Output**  
`repositories[]` with full_name, stars, license, html_url, topics  

**Auth**  
Optional `GITHUB_TOKEN` for rate limits.

---

## 4. `frontend_coding`

| Field | Value |
|-------|--------|
| **Display** | Frontend Coding Agent |
| **Role** | coding |
| **File** | `backend/app/agents/frontend_coding.py` |
| **Permissions** | db.read, fs.write |
| **Purpose** | Generate static HTML reconstruction from stored page analysis |

**Input**

```json
{ "project_id": "<uuid>" }
```

**Output**  
`pages_generated`, `files[]`, `output_dir` under `~/.rea/reconstructions/<project_id>/`

**Requires**  
Prior successful analysis with at least one `WebsitePage`.

---

## 5. `mcp_tools`

| Field | Value |
|-------|--------|
| **Display** | MCP Tools Agent |
| **Role** | tools |
| **File** | `backend/app/agents/mcp_agent.py` |
| **Permissions** | mcp.list, mcp.call |
| **Purpose** | Operate the MCP client: list tools, connect servers, call tools |

**Input actions**

```json
{ "action": "list" }
```

```json
{ "action": "connect", "server": "morluto-rea" }
```

```json
{
  "action": "call",
  "server": "filesystem",
  "tool": "read_file",
  "arguments": { "path": "/tmp/rea-workspace/note.txt" }
}
```

**Own MCP presets**  
`filesystem`, `git`, `fetch`, `memory`, `everything`, `rea-external`  

**External**  
`morluto-rea` after `/api/v1/external-rea/register-mcp` (official `rea-agents` package).

---

## UI ↔ agent mapping

| UI command | Primary backend path |
|------------|----------------------|
| `/clone <url>` | projects + analysis + reconstruction APIs (pipeline) |
| `/analyze <url>` | projects + analysis (`website_discovery` equivalent) |
| `/github <q>` | GitHub API / `github_research` |
| `/reconstruct <id>` | reconstruction / `frontend_coding` |
| `/mcp` | MCP manager list |
| `/rea-external` | external_rea status |

---

## Adding a new agent

1. Implement subclass of `BaseAgent` in `backend/app/agents/`.
2. Register in `registry.py` → `initialize()`.
3. Document here and expose via `/agents/run`.
4. Prefer evidence fields and honest failure states.
