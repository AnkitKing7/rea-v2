# Phase 3 — Screenshots, OCR & GitHub Research

## Screenshots (Playwright)

- Full-page PNG per discovered page
- Stored under `~/.rea/screenshots/<timestamp>/`
- Path saved on `WebsitePage.screenshot_path` and in `analysis.screenshot`

## OCR

- `backend/app/services/ocr/engine.py` — Tesseract via `pytesseract` + Pillow
- Status values: `ok` | `failed` | `not_installed`
- Integrated into analysis runner when `run_ocr=true` (default)
- API: `POST /api/v1/ocr/extract` with `{ "image_path": "..." }`

Install OCR stack (optional):

```bash
# Ubuntu
sudo apt-get install -y tesseract-ocr
pip install pytesseract pillow
```

## GitHub Research

- `backend/app/services/github/client.py` — official REST search
- API: `GET /api/v1/github/search?q=...`
- Agent: `github_research` — `POST /api/v1/agents/run`

```bash
curl -s -X POST localhost:8000/api/v1/agents/run \
  -H 'Content-Type: application/json' \
  -d '{"agent_name":"github_research","input_data":{"query":"playwright ocr mcp","per_page":5}}'
```

Set `GITHUB_TOKEN` for higher rate limits.

## Analysis with OCR

```bash
curl -s -X POST localhost:8000/api/v1/analysis/start \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"<id>","depth":"shallow","run_ocr":true}'
```

Response includes `screenshots_captured`, `screenshot_dir`, and per-page OCR status.
