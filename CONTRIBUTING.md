# Contributing to REA v2 Ultimate

## Principles

1. **Real over simulated** — Never claim a feature works until it has been executed and verified.
2. **Incremental** — Prefer small, tested changes that keep the system runnable.
3. **Security first** — No unauthorized access, no plain-text secrets, SSRF protection on all URLs.
4. **Evidence** — Agent outputs must include evidence (screenshots, logs, API responses).

## Development Workflow

1. Create a feature branch from `main`.
2. Implement the smallest useful slice of the feature.
3. Add or update tests.
4. Run the relevant test suite.
5. Update docs/IMPLEMENTATION_PLAN.md and ARCHITECTURE.md if the design changes.
6. Open a PR with a clear description of what was verified.

## Code Style

- Python: type hints, async where appropriate, Pydantic for boundaries.
- TypeScript: strict mode, functional components.
- No fabricated progress percentages in the UI.

## Agent & Provider Extensions

- New provider → implement `BaseProvider`, register in `ModelGateway.initialize`.
- New agent → implement `BaseAgent`, register in `AgentRegistry.initialize`.
