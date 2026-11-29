# Implementation Plan (Incremental)

## Phase 0 — Foundation (Current)
- [x] Project structure
- [x] Docker Compose (Postgres + Redis)
- [x] FastAPI skeleton + health
- [x] AI Model Gateway (OpenAI-compatible)
- [x] Agent base + Master Orchestrator
- [x] Basic Projects / Models / Agents APIs
- [x] Next.js dark dashboard skeleton
- [x] README, LICENSE, install script

## Phase 1 — Persistence & Auth
- [ ] SQLAlchemy session + Alembic migrations
- [ ] Full schema (projects, pages, sections, tasks, reports…)
- [ ] Simple JWT auth + API key encryption
- [ ] Replace in-memory project store

## Phase 2 — Website Analysis Core
- [ ] Playwright service (page discovery, screenshots)
- [ ] Page & section models + API
- [ ] DOM inspection agent
- [ ] Basic visual metrics

## Phase 3 — OCR & Visual
- [ ] Tesseract / EasyOCR integration
- [ ] Bounding boxes + confidence
- [ ] OCR report export

## Phase 4 — GitHub Intelligence
- [ ] GitHub API client
- [ ] Repository search & analysis
- [ ] License / dependency extraction
- [ ] Tool registry seeding

## Phase 5 — Reconstruction & Testing
- [ ] Code generation agents (React/Next/Tailwind)
- [ ] Project scaffolding & build
- [ ] Playwright visual regression
- [ ] Comparison reports

## Phase 6 — Live Monitor & Polish
- [ ] WebSocket task stream
- [ ] Terminal command interface
- [ ] Full report suite (PDF/MD/JSON)
- [ ] Production Docker images
- [ ] Acceptance test suite (15 scenarios)

Each phase ends with tests, documentation updates and a working demo path.
