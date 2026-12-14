from typing import Literal

from pydantic import BaseModel, Field

from app.processors.txt_to_pdf import FONT_SIZE_RANGE


class TXTToPDFRequest(BaseModel):
    file_id: str
    page_size: Literal["a4", "letter"] = "a4"
    font: Literal["sans", "mono"] = "sans"
    font_size: float = Field(default=11, ge=FONT_SIZE_RANGE[0], le=FONT_SIZE_RANGE[1])


class CSVToPDFRequest(BaseModel):
    file_id: str
    page_size: Literal["a4", "letter"] = "a4"
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    #: True draws the first row as a bold header repeated on every page.
    header: bool = True


class ZipToPDFRequest(BaseModel):
    file_id: str


class HTMLToPDFRequest(BaseModel):
    file_id: str
    #: "auto" keeps the page size and margins the HTML's own CSS sets.
    page_size: Literal["auto", "a4", "a5", "letter"] = "auto"


class EpubToPDFRequest(BaseModel):
    file_id: str
    page_size: Literal["a5", "a4", "letter"] = "a5"
