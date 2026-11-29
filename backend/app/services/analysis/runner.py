"""Run analysis, capture screenshots, optional OCR, persist to DB."""

from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project, Website, WebsitePage, PageSection
from app.services.analysis.playwright_engine import PlaywrightAnalysisEngine, AnalysisResult
from app.services.ocr.engine import extract_text_tesseract


async def run_website_analysis(
    db: AsyncSession,
    project_id: str,
    website_id: Optional[str] = None,
    depth: str = "standard",
    run_ocr: bool = True,
) -> dict[str, Any]:
    """
    Load project/website, run Playwright analysis (+ screenshots),
    optional OCR on screenshots, persist pages & sections.
    """
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.websites))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        return {"ok": False, "error": "Project not found"}

    website: Optional[Website] = None
    if website_id:
        website = next((w for w in project.websites if w.id == website_id), None)
    elif project.websites:
        website = project.websites[0]

    if not website:
        return {"ok": False, "error": "No website on project"}

    project.status = "analyzing"
    website.status = "analyzing"
    await db.commit()

    engine = PlaywrightAnalysisEngine(capture_screenshots=True)
    analysis: AnalysisResult = await engine.analyze(website.url, depth=depth)

    if analysis.errors and not analysis.pages:
        website.status = "failed"
        project.status = "failed"
        website.meta = {**(website.meta or {}), "last_errors": analysis.errors}
        await db.commit()
        return {
            "ok": False,
            "error": "Analysis failed",
            "errors": analysis.errors,
            "engine": analysis.engine,
        }

    # Reload website with pages
    result = await db.execute(
        select(Website)
        .options(selectinload(Website.pages).selectinload(WebsitePage.sections))
        .where(Website.id == website.id)
    )
    website = result.scalar_one()

    # Remove previous pages
    for old in list(website.pages):
        await db.delete(old)
    await db.flush()

    ocr_summaries: list[dict] = []
    pages_with_shots = 0

    for dp in analysis.pages:
        page = WebsitePage(
            website_id=website.id,
            url=dp.url,
            path=dp.path,
            title=dp.title,
            meta_description=dp.meta_description,
            status=dp.status,
            depth=dp.depth,
            screenshot_path=dp.screenshot_path,
            analysis=dp.analysis,
        )
        db.add(page)
        await db.flush()

        if dp.screenshot_path:
            pages_with_shots += 1

        for sec in dp.analysis.get("sections") or []:
            section = PageSection(
                page_id=page.id,
                name=sec.get("name") or "section",
                order_index=sec.get("order_index") or 0,
                selector=sec.get("selector"),
                text_content=sec.get("text_preview"),
                position=sec.get("position"),
                background=sec.get("background"),
                components=[],
            )
            db.add(section)

        # OCR on screenshot
        if run_ocr and dp.screenshot_path:
            ocr = extract_text_tesseract(dp.screenshot_path, page_url=dp.url)
            ocr_dict = ocr.to_dict()
            # attach to page analysis without overwriting structure
            page.analysis = {
                **(page.analysis or {}),
                "ocr": {
                    "status": ocr.status,
                    "engine": ocr.engine,
                    "full_text_preview": (ocr.full_text or "")[:2000],
                    "block_count": len(ocr.blocks),
                    "error": ocr.error,
                },
            }
            ocr_summaries.append(
                {
                    "url": dp.url,
                    "status": ocr.status,
                    "engine": ocr.engine,
                    "blocks": len(ocr.blocks),
                }
            )

    website.page_count = len(analysis.pages)
    website.status = "analyzed"
    website.domain = website.domain or analysis.domain or urlparse(website.url).hostname
    website.title = analysis.pages[0].title if analysis.pages else website.title
    website.meta = {
        **(website.meta or {}),
        "analysis_finished_at": analysis.finished_at,
        "errors": analysis.errors,
        "engine": analysis.engine,
        "screenshot_dir": analysis.screenshot_dir,
        "screenshots_captured": pages_with_shots,
        "ocr_run": run_ocr,
    }
    project.status = "analyzed"
    await db.commit()

    return {
        "ok": True,
        "project_id": project_id,
        "website_id": website.id,
        "pages_found": len(analysis.pages),
        "screenshots_captured": pages_with_shots,
        "screenshot_dir": analysis.screenshot_dir,
        "ocr": ocr_summaries,
        "errors": analysis.errors,
        "engine": analysis.engine,
        "finished_at": analysis.finished_at,
    }
