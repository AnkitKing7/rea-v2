"""Generate reconstruction project scaffolding from analysis data.

Phase 4 scaffold: produces a minimal React + Tailwind structure from
page/section inventory. Does not claim visual parity.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def generate_static_page(page: dict[str, Any], out_dir: Path) -> Path:
    """
    Write a simple HTML reconstruction for one analyzed page.
    Uses only public structural evidence from analysis (no proprietary assets).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    title = page.get("title") or "Reconstructed Page"
    sections = (page.get("analysis") or {}).get("sections") or []

    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '  <meta charset="utf-8"/>',
        f"  <title>{_esc(title)}</title>",
        '  <meta name="viewport" content="width=device-width, initial-scale=1"/>',
        "  <style>",
        "    body{font-family:system-ui,sans-serif;margin:0;background:#0a0e1a;color:#e2e8f0}",
        "    header,footer{padding:1rem 2rem;background:#0f1525;border-bottom:1px solid #1c2740}",
        "    footer{border-top:1px solid #1c2740;border-bottom:none;margin-top:2rem}",
        "    section{padding:1.5rem 2rem;border-bottom:1px solid #151d32}",
        "    h1,h2{color:#a78bfa}",
        "    .meta{font-size:12px;color:#64748b}",
        "  </style>",
        "</head>",
        "<body>",
        f"  <!-- REA reconstruction — source: {_esc(page.get('url') or '')} -->",
    ]

    for sec in sections:
        name = sec.get("name") or "section"
        text = sec.get("text_preview") or ""
        parts.append(f'  <section data-name="{_esc(name)}">')
        parts.append(f"    <h2>{_esc(name)}</h2>")
        if text:
            parts.append(f"    <p>{_esc(text[:800])}</p>")
        parts.append("  </section>")

    parts.extend(["</body>", "</html>"])
    out = out_dir / "index.html"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def _esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
