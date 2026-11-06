"""Endpoints for the image tools."""

from fastapi import APIRouter

from app.processors.image_auto_enhance import image_auto_enhance_processor
from app.processors.image_compare import image_compare_processor
from app.processors.image_compress import image_compress_processor, plan_output
from app.processors.image_convert import image_convert_processor
from app.processors.image_crop import image_crop_processor
from app.processors.image_denoise import image_denoise_processor
from app.processors.image_remove_background import (
    image_remove_background_processor,
)
from app.processors.image_remove_watermark import (
    image_remove_watermark_processor,
)
from app.processors.image_resize import image_resize_processor
from app.processors.image_rotate_flip import image_rotate_flip_processor
from app.processors.image_upscale import image_upscale_processor
from app.schemas.common import ProcessResponse
from app.schemas.images import (
    AutoEnhanceRequest,
    CompareImagesRequest,
    CompressImageRequest,
    ConvertImageRequest,
    CropImageRequest,
    DenoiseImageRequest,
    RemoveBackgroundRequest,
    RemoveWatermarkRequest,
    ResizeImageRequest,
    RotateFlipImageRequest,
    UpscaleImageRequest,
)
from app.services import image_service
from app.services.file_service import file_service
from app.services.tool_service import run_tool
from app.services.validation_service import ValidationError

router = APIRouter(prefix="/tools", tags=["tools"])


def _get_image(file_id: str):
    stored = file_service.get_upload(file_id)
    if stored.kind != "image":
        raise ValidationError(f"'{stored.filename}' was not uploaded as an image.")
    return stored


def _same_suffix_name(stored, tag: str) -> str:
    """Name an output that keeps the input's format, e.g. photo_resized.jpg.

    The suffix comes from decoding the file, not from the uploaded name: an
    upload called "photo" or "photo.txt" still holds a real PNG, and naming
    the result from the name would hand back a file whose extension lies
    about its contents.
    """
    suffix = image_service.suffix_for(image_service.source_format(stored.path))
    return f"{stored.path.stem}_{tag}{suffix}"


@router.post("/resize-image", response_model=ProcessResponse)
def resize_image(request: ResizeImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_resize_processor,
        _same_suffix_name(stored, "resized"),
        input_path=stored.path,
        width=request.width,
        height=request.height,
        mode=request.mode,
        quality=request.quality,
    )


@router.post("/compare-images", response_model=ProcessResponse)
def compare_images(request: CompareImagesRequest) -> ProcessResponse:
    left = _get_image(request.left_file_id)
    right = _get_image(request.right_file_id)

    return run_tool(
        image_compare_processor,
        _same_suffix_name(left, "compare"),
        left_path=left.path,
        right_path=right.path,
        left_label=request.left_label,
        right_label=request.right_label,
        quality=request.quality,
    )


@router.post("/compress-image", response_model=ProcessResponse)
def compress_image(request: CompressImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)
    # Compress picks its own encoder, so the suffix cannot be taken from the
    # input: a PNG comes back as a JPEG, or a WEBP when it carries alpha.
    _, suffix = plan_output(stored.path)

    return run_tool(
        image_compress_processor,
        f"{stored.path.stem}_compressed{suffix}",
        input_path=stored.path,
        quality=request.quality,
    )


@router.post("/convert-image", response_model=ProcessResponse)
def convert_image(request: ConvertImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)
    _, suffix = image_service.resolve_format(request.image_format)

    return run_tool(
        image_convert_processor,
        f"{stored.path.stem}{suffix}",
        input_path=stored.path,
        image_format=request.image_format,
        quality=request.quality,
    )


@router.post("/crop-image", response_model=ProcessResponse)
def crop_image(request: CropImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_crop_processor,
        _same_suffix_name(stored, "cropped"),
        input_path=stored.path,
        x=request.x,
        y=request.y,
        width=request.width,
        height=request.height,
        quality=request.quality,
    )


@router.post("/rotate-flip-image", response_model=ProcessResponse)
def rotate_flip_image(request: RotateFlipImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_rotate_flip_processor,
        _same_suffix_name(stored, "rotated"),
        input_path=stored.path,
        angle=request.angle,
        flip=request.flip,
        quality=request.quality,
    )


@router.post("/upscale-image", response_model=ProcessResponse)
def upscale_image(request: UpscaleImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_upscale_processor,
        _same_suffix_name(stored, "upscaled"),
        input_path=stored.path,
        scale=request.scale,
        sharpen=request.sharpen,
        quality=request.quality,
    )


@router.post("/remove-background", response_model=ProcessResponse)
def remove_background(request: RemoveBackgroundRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)
    # Always PNG: the result is its alpha channel, which JPEG would discard.

    return run_tool(
        image_remove_background_processor,
        f"{stored.path.stem}_cutout.png",
        input_path=stored.path,
        method=request.method,
        tolerance=request.tolerance,
        background_colour=request.background_colour,
    )


@router.post("/remove-watermark", response_model=ProcessResponse)
def remove_watermark(request: RemoveWatermarkRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_remove_watermark_processor,
        _same_suffix_name(stored, "cleaned"),
        input_path=stored.path,
        x=request.x,
        y=request.y,
        width=request.width,
        height=request.height,
        radius=request.radius,
        method=request.method,
        quality=request.quality,
    )


@router.post("/auto-enhance", response_model=ProcessResponse)
def auto_enhance(request: AutoEnhanceRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_auto_enhance_processor,
        _same_suffix_name(stored, "enhanced"),
        input_path=stored.path,
        strength=request.strength,
        quality=request.quality,
    )


@router.post("/denoise-image", response_model=ProcessResponse)
def denoise_image(request: DenoiseImageRequest) -> ProcessResponse:
    stored = _get_image(request.file_id)

    return run_tool(
        image_denoise_processor,
        _same_suffix_name(stored, "denoised"),
        input_path=stored.path,
        strength=request.strength,
        quality=request.quality,
    )
