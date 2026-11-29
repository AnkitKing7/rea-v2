"""OCR API — run on existing screenshot paths or uploaded images."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ocr.engine import extract_text_tesseract

router = APIRouter(prefix="/ocr", tags=["OCR"])


class OCRRequest(BaseModel):
    image_path: str = Field(..., description="Absolute path to a local image (screenshot)")
    page_url: str | None = None


@router.post("/extract")
async def ocr_extract(body: OCRRequest):
    """
    Extract text from an image path using Tesseract when available.
    Returns real status: ok | failed | not_installed.
    """
    result = extract_text_tesseract(body.image_path, page_url=body.page_url)
    payload = result.to_dict()
    if result.status == "not_installed":
        # 200 with status field — client can detect; not a server bug
        return payload
    if result.status == "failed" and result.error and "not found" in (result.error or "").lower():
        raise HTTPException(status_code=404, detail=payload)
    return payload
