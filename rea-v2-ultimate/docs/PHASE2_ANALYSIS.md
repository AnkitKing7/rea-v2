# Phase 2 — Playwright Website Analysis

## Files

- `backend/app/services/analysis/playwright_engine.py` — crawl + section extraction
- `backend/app/services/analysis/runner.py` — persist to Project/Website/Page/Section
- `backend/app/api/analysis.py` — `POST /api/v1/analysis/start`
- `backend/app/agents/website_discovery.py` — agent wrapper

## Behavior

1. SSRF check on start URL  
2. Chromium headless navigation (`domcontentloaded`)  
3. Same-domain link discovery with depth/page limits  
4. Section inventory via semantic selectors  
5. Persist pages + sections; project status → `analyzed` or `failed`  

## Install browsers

```bash
pip install playwright
playwright install chromium
```

Without Playwright, the API returns a clear `playwright not installed` error — never a fake success.
