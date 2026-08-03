from typing import Literal

from pydantic import BaseModel, Field

class CompressRequest(BaseModel):
    file_id: str
    level: Literal["low", "balanced", "maximum"] = "balanced"


class RepairRequest(BaseModel):
    file_id: str


class OCRRequest(BaseModel):
    file_id: str
    #: tesseract language code, e.g. "eng". Extra languages need their apt package.
    language: str = Field(default="eng", pattern=r"^[a-z]{3}(\+[a-z]{3})*$")
    #: Re-OCR pages that already contain text.
    force: bool = False
    deskew: bool = True
