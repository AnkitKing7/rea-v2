# REA v2 Ultimate — Architecture

## Overview

REA is a multi-component engineering platform:

1. **Frontend** — Next.js 14 App Router, TypeScript, Tailwind (dark navy + violet/blue accents)
2. **Backend** — FastAPI, async SQLAlchemy, Pydantic v2
3. **Data** — PostgreSQL 16 + Redis 7
4. **Workers** — Playwright browsers, OCR processes, agent task runners
5. **AI Gateway** — Pluggable providers (OpenAI-compatible, Anthropic, Ollama, OpenRouter, Gemini…)

## Request Flow (Website Analysis)

```
User → Dashboard → POST /api/v1/projects
                 → Orchestrator creates task graph
                 → WebsiteDiscoveryAgent (Playwright)
                 → WebsiteAnalysisAgent (DOM + screenshots)
                 → OCRAgent
                 → ComponentDetectionAgent
                 → GitHubResearchAgent
                 → AIArchitectureAgent
                 → FrontendCodingAgent
                 → QA + Report
```

## Agent Contract

Every agent implements:

```python
async def run(task_id, context, input_data) -> AgentTaskResult
```

Results are persisted with status, evidence, token usage and duration.

## Security Boundaries

- URL inputs validated against SSRF allow-lists / block private IPs
- Playwright runs in isolated containers with network restrictions
- API keys encrypted at rest
- No automatic `git clone && install` of untrusted repositories
- Explicit user approval for tool installations

## Extensibility

- New AI providers: implement `BaseProvider` and register in `ModelGateway`
- New agents: implement `BaseAgent` and register in `AgentRegistry`
- New tools: add records to the dynamic Tool Registry
