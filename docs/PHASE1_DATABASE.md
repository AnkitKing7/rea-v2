# Phase 1 — Database Persistence

## What was implemented

### Core
- `app/core/database.py` — async engine, session factory, `get_db` dependency, `create_all_tables`
- Portable UUID primary keys (string) — works on **PostgreSQL** and **SQLite**
- Models: `Project`, `Website`, `WebsitePage`, `PageSection`, `AIProvider`, `AIModel`, `AgentDefinition`, `AgentTask`
- Alembic scaffold (`alembic.ini`, `alembic/env.py`) for production migrations

### API (replaces in-memory store)
| Method | Path | Behavior |
|--------|------|----------|
| POST | `/api/v1/projects/` | Create project (+ optional website) |
| GET | `/api/v1/projects/` | List with websites |
| GET | `/api/v1/projects/{id}` | Get one |
| PATCH | `/api/v1/projects/{id}` | Update name/status/settings |
| DELETE | `/api/v1/projects/{id}` | Cascade delete |

### Verified
```
Created project id: 6ef1b3e9-64a5-442a-a9cc-174e10feb5c3
Loaded: Demo Analysis
Websites: [('https://example.com', 'example.com', 'pending')]
PERSISTENCE OK
```

## How to run

### Postgres (production / docker)
```bash
docker compose up -d postgres redis
# DATABASE_URL=postgresql+asyncpg://rea:rea_secure_password_change_me@localhost:5432/rea_v2
cd backend && alembic upgrade head   # or rely on create_all on startup in dev
uvicorn app.main:app --reload
```

### SQLite (quick local)
```bash
export DATABASE_URL=sqlite+aiosqlite:///./rea_v2.db
cd backend && uvicorn app.main:app --reload
```

## Next
- Auth (JWT / API keys)
- Persist AgentTask on orchestrator runs
- Playwright analysis writing into WebsitePage / PageSection
