"""Endpoints for the PDF Security tools.

Passwords arrive in the request body, are handed straight to the processor, and
are never logged or returned.
"""

from fastapi import APIRouter

from app.processors.flatten_pdf import flatten_pdf_processor
from app.processors.protect_pdf import protect_pdf_processor
from app.processors.unlock_pdf import unlock_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.security import FlattenRequest, ProtectRequest, UnlockRequest
from app.services.file_service import file_service
from app.services.tool_service import resolve_inputs, run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/protect", response_model=ProcessResponse)
def protect_pdf(request: ProtectRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        protect_pdf_processor,
        f"{stored.path.stem}_protected.pdf",
        input_path=stored.path,
        password=request.password,
    )


@router.post("/unlock", response_model=ProcessResponse)
def unlock_pdf(request: UnlockRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        unlock_pdf_processor,
        f"{stored.path.stem}_unlocked.pdf",
        input_path=stored.path,
        password=request.password,
    )


@router.post("/flatten", response_model=ProcessResponse)
def flatten_pdf(request: FlattenRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id])
    return run_tool(flatten_pdf_processor, f"{input_path.stem}_flattened.pdf", input_path=input_path)
