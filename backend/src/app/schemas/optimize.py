from typing import Literal

from pydantic import BaseModel

class CompressRequest(BaseModel):
    file_id: str
    level: Literal["low", "balanced", "maximum"] = "balanced"


class RepairRequest(BaseModel):
    file_id: str


class OCRRequest(BaseModel):
    file_id: str
    #: Leave pages that already carry text as they are.
    skip_text_pages: bool = True
