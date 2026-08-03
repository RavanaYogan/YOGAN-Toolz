"""Endpoints for the Edit PDF tools."""

from fastapi import APIRouter

from app.processors.rotate_pdf import rotate_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.edit import RotateRequest
from app.services.file_service import file_service
from app.services.tool_service import run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/rotate", response_model=ProcessResponse)
def rotate_pdf(request: RotateRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        rotate_pdf_processor,
        f"{stored.path.stem}_rotated.pdf",
        input_path=stored.path,
        rotation=request.rotation,
        pages=request.pages,
    )
