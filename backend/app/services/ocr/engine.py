"""OCR extraction from screenshots / images.

Phase 3 scaffold: real Tesseract path when installed; clear status otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class OCRBlock:
    text: str
    confidence: float
    bbox: Optional[tuple[int, int, int, int]] = None  # x, y, w, h


@dataclass
class OCRResult:
    source_path: str
    page_url: Optional[str] = None
    blocks: list[OCRBlock] = field(default_factory=list)
    full_text: str = ""
    engine: str = "none"
    status: str = "pending"  # pending | ok | failed | not_installed
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "page_url": self.page_url,
            "full_text": self.full_text,
            "engine": self.engine,
            "status": self.status,
            "error": self.error,
            "blocks": [
                {"text": b.text, "confidence": b.confidence, "bbox": b.bbox}
                for b in self.blocks
            ],
        }


def extract_text_tesseract(image_path: str, page_url: Optional[str] = None) -> OCRResult:
    result = OCRResult(source_path=image_path, page_url=page_url)
    path = Path(image_path)
    if not path.exists():
        result.status = "failed"
        result.error = f"File not found: {image_path}"
        return result

    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        result.status = "not_installed"
        result.error = "Install: pip install pytesseract pillow && system tesseract-ocr"
        result.engine = "tesseract"
        return result

    try:
        img = Image.open(path)
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        blocks: list[OCRBlock] = []
        texts: list[str] = []
        n = len(data.get("text", []))
        for i in range(n):
            t = (data["text"][i] or "").strip()
            if not t:
                continue
            conf = float(data["conf"][i]) if data["conf"][i] != "-1" else 0.0
            bbox = (
                int(data["left"][i]),
                int(data["top"][i]),
                int(data["width"][i]),
                int(data["height"][i]),
            )
            blocks.append(OCRBlock(text=t, confidence=conf, bbox=bbox))
            texts.append(t)
        result.blocks = blocks
        result.full_text = " ".join(texts)
        result.engine = "tesseract"
        result.status = "ok"
    except Exception as e:
        result.status = "failed"
        result.error = str(e)
        result.engine = "tesseract"
    return result
