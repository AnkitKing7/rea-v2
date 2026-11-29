"""Website reconstruction API — Phase 4."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.project import Project, Website, WebsitePage
from app.services.reconstruction.generator import generate_static_page

router = APIRouter(prefix="/reconstruction", tags=["Reconstruction"])


class ReconstructRequest(BaseModel):
    project_id: str
    website_id: str | None = None
    output_dir: str | None = Field(
        default=None,
        description="Optional output directory; default ~/.rea/reconstructions/<project_id>",
    )


@router.post("/generate")
async def generate_reconstruction(body: ReconstructRequest, db: AsyncSession = Depends(get_db)):
    """
    Generate static HTML reconstruction from stored analysis sections.
    Does not claim visual parity — structural scaffold only.
    """
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.websites))
        .where(Project.id == body.project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    website: Website | None = None
    if body.website_id:
        website = next((w for w in project.websites if w.id == body.website_id), None)
    elif project.websites:
        website = project.websites[0]
    if not website:
        raise HTTPException(status_code=400, detail="No website on project")

    pages_result = await db.execute(
        select(WebsitePage).where(WebsitePage.website_id == website.id)
    )
    pages = list(pages_result.scalars().all())
    if not pages:
        raise HTTPException(
            status_code=400,
            detail="No analyzed pages. Run /analysis/start first.",
        )

    base = Path(body.output_dir) if body.output_dir else (
        Path.home() / ".rea" / "reconstructions" / project.id
    )
    base.mkdir(parents=True, exist_ok=True)

    generated: list[dict] = []
    for page in pages:
        safe = (page.path or "index").strip("/").replace("/", "_") or "index"
        out_dir = base / safe
        page_dict = {
            "title": page.title,
            "url": page.url,
            "analysis": page.analysis or {},
        }
        path = generate_static_page(page_dict, out_dir)
        generated.append({"page_url": page.url, "path": str(path)})

    # index linking all pages
    index_links = "\n".join(
        f'<li><a href="{Path(g["path"]).parent.name}/index.html">{g["page_url"]}</a></li>'
        for g in generated
    )
    (base / "INDEX.html").write_text(
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>REA Reconstruction — {project.name}</title>
<style>body{{font-family:system-ui;background:#0a0e1a;color:#e2e8f0;padding:2rem}}
a{{color:#a78bfa}}</style></head>
<body><h1>REA Reconstruction</h1>
<p>Project: {project.name} · Source: {website.url}</p>
<p class="meta">Structural scaffold from public analysis — not visual parity.</p>
<ul>{index_links}</ul>
</body></html>""",
        encoding="utf-8",
    )

    project.status = "reconstructed"
    await db.commit()

    return {
        "ok": True,
        "project_id": project.id,
        "website_id": website.id,
        "output_dir": str(base),
        "pages_generated": len(generated),
        "files": generated,
        "index": str(base / "INDEX.html"),
    }
