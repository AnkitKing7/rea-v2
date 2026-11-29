"""Website analysis API."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.analysis.runner import run_website_analysis

router = APIRouter(prefix="/analysis", tags=["Analysis"])


class StartAnalysisRequest(BaseModel):
    project_id: str
    website_id: str | None = None
    depth: str = Field(default="standard", pattern="^(shallow|standard|deep|ultra)$")
    run_ocr: bool = True


@router.post("/start")
async def start_analysis(body: StartAnalysisRequest, db: AsyncSession = Depends(get_db)):
    """
    Start Playwright analysis: pages, sections, screenshots, optional OCR.
    Persists results. Returns real counts / errors.
    """
    summary = await run_website_analysis(
        db,
        project_id=body.project_id,
        website_id=body.website_id,
        depth=body.depth,
        run_ocr=body.run_ocr,
    )
    if not summary.get("ok"):
        raise HTTPException(status_code=400, detail=summary)
    return summary
