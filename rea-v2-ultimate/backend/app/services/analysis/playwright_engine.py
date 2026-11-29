"""Playwright-based website discovery, page inspection, and screenshots.

Only analyzes URLs the user is authorized to inspect.
Includes basic SSRF checks before navigation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

from app.core.security import is_safe_url


@dataclass
class DiscoveredPage:
    url: str
    path: str
    title: Optional[str] = None
    meta_description: Optional[str] = None
    depth: int = 0
    status: str = "discovered"
    links: list[str] = field(default_factory=list)
    analysis: dict[str, Any] = field(default_factory=dict)
    screenshot_path: Optional[str] = None


@dataclass
class SectionInfo:
    name: str
    order_index: int
    selector: Optional[str] = None
    text_content: Optional[str] = None
    position: Optional[dict[str, Any]] = None
    background: Optional[str] = None
    components: list[dict] = field(default_factory=list)


@dataclass
class AnalysisResult:
    start_url: str
    domain: str
    pages: list[DiscoveredPage] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None
    engine: str = "playwright"
    screenshot_dir: Optional[str] = None


SECTION_SELECTORS = [
    ("header", "header, [role='banner'], .header, #header"),
    ("nav", "nav, [role='navigation'], .navbar, .nav"),
    ("hero", ".hero, [class*='hero'], section:first-of-type, .banner"),
    ("main", "main, [role='main'], #main, .main-content"),
    ("footer", "footer, [role='contentinfo'], .footer, #footer"),
    ("section", "section, .section, [class*='section']"),
]


def _normalize_url(base: str, href: str) -> Optional[str]:
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
        return None
    try:
        full = urljoin(base, href)
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            return None
        return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" + (
            f"?{parsed.query}" if parsed.query else ""
        )
    except Exception:
        return None


def _same_domain(url: str, domain: str) -> bool:
    try:
        host = urlparse(url).hostname or ""
        return host == domain or host.endswith("." + domain)
    except Exception:
        return False


def _safe_filename(url: str, index: int) -> str:
    parsed = urlparse(url)
    path = (parsed.path or "index").strip("/").replace("/", "_") or "index"
    path = re.sub(r"[^a-zA-Z0-9._-]", "", path)[:80]
    return f"{index:03d}_{path or 'page'}.png"


class PlaywrightAnalysisEngine:
    """Discovers public pages, captures screenshots, inspects structure."""

    def __init__(
        self,
        max_pages: int = 20,
        max_depth: int = 2,
        timeout_ms: int = 20000,
        headless: bool = True,
        screenshot_dir: Optional[str | Path] = None,
        capture_screenshots: bool = True,
    ):
        self.max_pages = max_pages
        self.max_depth = max_depth
        self.timeout_ms = timeout_ms
        self.headless = headless
        self.capture_screenshots = capture_screenshots
        self.screenshot_dir = Path(
            screenshot_dir
            or Path.home() / ".rea" / "screenshots" / datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        )

    async def analyze(self, start_url: str, depth: str = "standard") -> AnalysisResult:
        safe, reason = is_safe_url(start_url, allow_private=False)
        if not safe:
            result = AnalysisResult(start_url=start_url, domain="")
            result.errors.append(f"URL blocked: {reason}")
            result.finished_at = datetime.now(timezone.utc).isoformat()
            return result

        parsed = urlparse(start_url)
        domain = parsed.hostname or ""
        result = AnalysisResult(start_url=start_url, domain=domain)

        limits = {
            "shallow": (5, 1),
            "standard": (15, 2),
            "deep": (40, 3),
            "ultra": (80, 4),
        }
        self.max_pages, self.max_depth = limits.get(depth, (15, 2))

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            result.errors.append(
                "playwright not installed. Run: pip install playwright && playwright install chromium"
            )
            result.finished_at = datetime.now(timezone.utc).isoformat()
            return result

        if self.capture_screenshots:
            self.screenshot_dir.mkdir(parents=True, exist_ok=True)
            result.screenshot_dir = str(self.screenshot_dir)

        visited: set[str] = set()
        queue: list[tuple[str, int]] = [(start_url.rstrip("/") or start_url, 0)]

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                viewport={"width": 1440, "height": 900},
                user_agent="REA-v2-Analyzer/2.0 (+authorized inspection)",
            )
            page = await context.new_page()
            page.set_default_timeout(self.timeout_ms)

            try:
                page_index = 0
                while queue and len(result.pages) < self.max_pages:
                    url, d = queue.pop(0)
                    if url in visited:
                        continue
                    visited.add(url)

                    try:
                        discovered = await self._inspect_page(
                            page, url, d, domain, page_index
                        )
                        result.pages.append(discovered)
                        page_index += 1
                        if d < self.max_depth:
                            for link in discovered.links:
                                if link not in visited and _same_domain(link, domain):
                                    queue.append((link, d + 1))
                    except Exception as e:
                        result.errors.append(f"{url}: {e}")
            finally:
                await context.close()
                await browser.close()

        result.finished_at = datetime.now(timezone.utc).isoformat()
        return result

    async def _inspect_page(
        self, page, url: str, depth: int, domain: str, index: int
    ) -> DiscoveredPage:
        response = await page.goto(url, wait_until="domcontentloaded")
        status_code = response.status if response else None

        title = await page.title()
        meta_desc = None
        try:
            meta_desc = await page.locator('meta[name="description"]').first.get_attribute(
                "content"
            )
        except Exception:
            pass

        hrefs = await page.eval_on_selector_all(
            "a[href]",
            "els => els.map(e => e.getAttribute('href'))",
        )
        links: list[str] = []
        for href in hrefs or []:
            norm = _normalize_url(url, href)
            if norm and _same_domain(norm, domain):
                links.append(norm)
        links = list(dict.fromkeys(links))

        sections = await self._extract_sections(page)

        colors = await page.evaluate(
            """() => {
            const cs = window.getComputedStyle(document.body);
            return {
                background: cs.backgroundColor,
                color: cs.color,
                fontFamily: cs.fontFamily
            };
        }"""
        )

        screenshot_path = None
        if self.capture_screenshots:
            fname = _safe_filename(url, index)
            full = self.screenshot_dir / fname
            try:
                await page.screenshot(path=str(full), full_page=True, type="png")
                screenshot_path = str(full)
            except Exception as e:
                # non-fatal
                pass

        path = urlparse(url).path or "/"
        return DiscoveredPage(
            url=url,
            path=path,
            title=title,
            meta_description=meta_desc,
            depth=depth,
            status="analyzed" if status_code and status_code < 400 else "error",
            links=links[:50],
            screenshot_path=screenshot_path,
            analysis={
                "http_status": status_code,
                "sections": [
                    {
                        "name": s.name,
                        "order_index": s.order_index,
                        "selector": s.selector,
                        "text_preview": (s.text_content or "")[:500],
                        "position": s.position,
                        "background": s.background,
                        "component_count": len(s.components),
                    }
                    for s in sections
                ],
                "typography_hint": colors,
                "link_count": len(links),
                "screenshot": screenshot_path,
            },
        )

    async def _extract_sections(self, page) -> list[SectionInfo]:
        sections: list[SectionInfo] = []
        order = 0
        seen: set[str] = set()

        for name, selector in SECTION_SELECTORS:
            try:
                loc = page.locator(selector)
                count = await loc.count()
                for i in range(min(count, 8)):
                    el = loc.nth(i)
                    try:
                        box = await el.bounding_box()
                        text = await el.inner_text(timeout=2000)
                        text = re.sub(r"\s+", " ", (text or "")).strip()
                        bg = await el.evaluate(
                            "e => getComputedStyle(e).backgroundColor"
                        )
                        key = f"{selector}:{i}"
                        if key in seen:
                            continue
                        seen.add(key)
                        sections.append(
                            SectionInfo(
                                name=f"{name}_{i}" if count > 1 else name,
                                order_index=order,
                                selector=selector,
                                text_content=text[:2000] if text else None,
                                position=box,
                                background=bg,
                            )
                        )
                        order += 1
                    except Exception:
                        continue
            except Exception:
                continue
        return sections
