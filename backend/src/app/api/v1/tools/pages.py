"""Endpoints for the page-selection tools: remove, extract, organize."""

from fastapi import APIRouter

from app.processors.extract_pages import extract_pages_processor
from app.processors.organize_pdf import organize_pdf_processor
from app.processors.remove_pages import remove_pages_processor
from app.schemas.common import ProcessResponse
from app.schemas.pages import OrganizeRequest, PageSelectionRequest
from app.services.file_service import file_service
from app.services.tool_service import run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/remove-pages", response_model=ProcessResponse)
def remove_pages(request: PageSelectionRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        remove_pages_processor,
        f"{stored.path.stem}_edited.pdf",
        input_path=stored.path,
        pages=request.pages,
    )


@router.post("/extract-pages", response_model=ProcessResponse)
def extract_pages(request: PageSelectionRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        extract_pages_processor,
        f"{stored.path.stem}_extracted.pdf",
        input_path=stored.path,
        pages=request.pages,
    )


@router.post("/organize", response_model=ProcessResponse)
def organize_pdf(request: OrganizeRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        organize_pdf_processor,
        f"{stored.path.stem}_organized.pdf",
        input_path=stored.path,
        order=request.order,
    )
