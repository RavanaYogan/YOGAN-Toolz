from typing import Literal

from pydantic import BaseModel, Field


class PDFToImageRequest(BaseModel):
    file_id: str
    image_format: Literal["jpg", "png", "webp"] = "jpg"
    dpi: int = Field(default=150, ge=20, le=600)
    #: Ignored for PNG, which is lossless.
    quality: int = Field(default=85, ge=1, le=100)
    #: Page range, e.g. "1-5, 8". None converts every page.
    pages: str | None = None


class PDFToPDFARequest(BaseModel):
    file_id: str
    variant: Literal["pdfa-1", "pdfa-2", "pdfa-3"] = "pdfa-2"
