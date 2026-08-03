"""Endpoints for the Convert from PDF tools."""

from fastapi import APIRouter

from app.processors.pdf_to_image import FORMATS, pdf_to_image_processor
from app.processors.pdf_to_pdfa import pdf_to_pdfa_processor
from app.schemas.common import ProcessResponse
from app.schemas.convert import PDFToImageRequest, PDFToPDFARequest
from app.services.file_service import file_service
from app.services.page_selection import parse_page_selection
from app.services.tool_service import run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/pdf-to-image", response_model=ProcessResponse)
def pdf_to_image(request: PDFToImageRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    stem = stored.path.stem

    # One page comes back as a bare image; several are zipped. The endpoint must
    # know which before naming the output, so the page count is resolved here.
    selected = (
        len(parse_page_selection(request.pages, stored.page_count))
        if request.pages
        else stored.page_count
    )
    suffix = FORMATS[request.image_format][1] if selected == 1 else ".zip"

    return run_tool(
        pdf_to_image_processor,
        f"{stem}{suffix}" if selected == 1 else f"{stem}_images.zip",
        input_path=stored.path,
        image_format=request.image_format,
        dpi=request.dpi,
        quality=request.quality,
        pages=request.pages,
    )


@router.post("/pdf-to-pdfa", response_model=ProcessResponse)
def pdf_to_pdfa(request: PDFToPDFARequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        pdf_to_pdfa_processor,
        f"{stored.path.stem}_pdfa.pdf",
        input_path=stored.path,
        variant=request.variant,
    )
