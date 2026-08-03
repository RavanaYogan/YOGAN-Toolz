from typing import Literal

from pydantic import BaseModel, Field

from app.processors.jpg_to_pdf import MAX_IMAGES


class JPGToPDFRequest(BaseModel):
    file_ids: list[str] = Field(min_length=1, max_length=MAX_IMAGES)
    page_size: Literal["auto", "a4", "letter"] = "auto"
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    margin: Literal["none", "small", "large"] = "none"


class WatermarkRequest(BaseModel):
    file_id: str
    text: str = Field(min_length=1, max_length=120)
    opacity: float = Field(default=0.15, ge=0.01, le=1.0)
    rotation: int = Field(default=45, ge=-180, le=180)
    font_size: int = Field(default=48, ge=6, le=200)
    pages: str | None = None


class PageNumbersRequest(BaseModel):
    file_id: str
    position: Literal[
        "top-left", "top-center", "top-right",
        "bottom-left", "bottom-center", "bottom-right",
    ] = "bottom-center"
    start_number: int = Field(default=1, ge=0)
    font_size: int = Field(default=11, ge=6, le=72)
    pages: str | None = None


class CropRequest(BaseModel):
    file_id: str
    #: Points to trim from each edge.
    left: float = Field(default=0, ge=0, le=2000)
    top: float = Field(default=0, ge=0, le=2000)
    right: float = Field(default=0, ge=0, le=2000)
    bottom: float = Field(default=0, ge=0, le=2000)
    pages: str | None = None
