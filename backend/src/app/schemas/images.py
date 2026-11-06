from typing import Literal

from pydantic import BaseModel, Field

from app.processors.image_compare import MAX_LABEL_LENGTH
from app.processors.image_denoise import STRENGTH_RANGE as DENOISE_STRENGTH_RANGE
from app.processors.image_remove_watermark import RADIUS_RANGE
from app.processors.image_resize import DIMENSION_RANGE
from app.services.image_service import QUALITY_RANGE

ImageFormat = Literal["jpg", "png", "webp", "tiff", "bmp"]


class ResizeImageRequest(BaseModel):
    file_id: str
    #: At least one of width or height. "fit" scales to whichever is tighter.
    width: int | None = Field(
        default=None, ge=DIMENSION_RANGE[0], le=DIMENSION_RANGE[1]
    )
    height: int | None = Field(
        default=None, ge=DIMENSION_RANGE[0], le=DIMENSION_RANGE[1]
    )
    mode: Literal["fit", "exact"] = "fit"
    quality: int = Field(default=90, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class CompareImagesRequest(BaseModel):
    """`left_file_id` is drawn on the left, e.g. the "before" picture."""

    left_file_id: str
    right_file_id: str
    #: Small label: the left one in the top-left corner, the right one in the
    #: top-right corner. Empty draws none.
    left_label: str = Field(default="", max_length=MAX_LABEL_LENGTH)
    right_label: str = Field(default="", max_length=MAX_LABEL_LENGTH)
    quality: int = Field(default=90, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class CompressImageRequest(BaseModel):
    file_id: str
    quality: int = Field(default=75, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class ConvertImageRequest(BaseModel):
    file_id: str
    image_format: ImageFormat = "png"
    quality: int = Field(default=90, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class CropImageRequest(BaseModel):
    file_id: str
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    quality: int = Field(default=90, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class RotateFlipImageRequest(BaseModel):
    file_id: str
    angle: Literal[0, 90, 180, 270] = 0
    flip: Literal["none", "horizontal", "vertical"] = "none"
    quality: int = Field(default=90, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class UpscaleImageRequest(BaseModel):
    file_id: str
    scale: Literal[2, 3, 4] = 2
    #: Restores the edge contrast that any resampling softens.
    sharpen: bool = True
    quality: int = Field(default=92, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class RemoveBackgroundRequest(BaseModel):
    file_id: str
    method: Literal["auto", "colour"] = "auto"
    #: Colour method only: how far from the target colour still counts as background.
    tolerance: int = Field(default=40, ge=0, le=255)
    #: Colour method only. None takes the median of the frame's border.
    background_colour: str | None = None


class RemoveWatermarkRequest(BaseModel):
    file_id: str
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    radius: int = Field(default=5, ge=RADIUS_RANGE[0], le=RADIUS_RANGE[1])
    method: Literal["telea", "navier-stokes"] = "telea"
    quality: int = Field(default=92, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class AutoEnhanceRequest(BaseModel):
    file_id: str
    strength: float = Field(default=0.6, ge=0.0, le=1.0)
    quality: int = Field(default=92, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])


class DenoiseImageRequest(BaseModel):
    file_id: str
    strength: int = Field(
        default=6, ge=DENOISE_STRENGTH_RANGE[0], le=DENOISE_STRENGTH_RANGE[1]
    )
    quality: int = Field(default=92, ge=QUALITY_RANGE[0], le=QUALITY_RANGE[1])
