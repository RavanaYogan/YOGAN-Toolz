"""Endpoints for JPG to PDF, Add watermark, Add page numbers, Crop PDF."""

from fastapi import APIRouter

from app.processors.crop_pdf import crop_pdf_processor
from app.processors.jpg_to_pdf import jpg_to_pdf_processor
from app.processors.page_numbers import page_numbers_processor
from app.processors.watermark_pdf import watermark_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.edit_more import (
    CropRequest,
    JPGToPDFRequest,
    PageNumbersRequest,
    WatermarkRequest,
)
from app.services.file_service import file_service
from app.services.tool_service import resolve_inputs, run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/jpg-to-pdf", response_model=ProcessResponse)
def jpg_to_pdf(request: JPGToPDFRequest) -> ProcessResponse:
    inputs = resolve_inputs(request.file_ids, kind="image")
    return run_tool(
        jpg_to_pdf_processor,
        "images.pdf",
        input_paths=inputs,
        page_size=request.page_size,
        orientation=request.orientation,
        margin=request.margin,
    )


@router.post("/watermark", response_model=ProcessResponse)
def watermark_pdf(request: WatermarkRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        watermark_pdf_processor,
        f"{stored.path.stem}_watermarked.pdf",
        input_path=stored.path,
        text=request.text,
        opacity=request.opacity,
        rotation=request.rotation,
        font_size=request.font_size,
        pages=request.pages,
    )


@router.post("/page-numbers", response_model=ProcessResponse)
def page_numbers(request: PageNumbersRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        page_numbers_processor,
        f"{stored.path.stem}_numbered.pdf",
        input_path=stored.path,
        position=request.position,
        start_number=request.start_number,
        font_size=request.font_size,
        pages=request.pages,
    )


@router.post("/crop", response_model=ProcessResponse)
def crop_pdf(request: CropRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        crop_pdf_processor,
        f"{stored.path.stem}_cropped.pdf",
        input_path=stored.path,
        left=request.left,
        top=request.top,
        right=request.right,
        bottom=request.bottom,
        pages=request.pages,
    )
