"""Endpoints for Compress, Repair and OCR."""

from fastapi import APIRouter

from app.processors.compress_pdf import compress_pdf_processor
from app.processors.ocr_pdf import ocr_pdf_processor
from app.processors.repair_pdf import repair_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.optimize import CompressRequest, OCRRequest, RepairRequest
from app.services.file_service import file_service
from app.services.tool_service import run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/compress", response_model=ProcessResponse)
def compress_pdf(request: CompressRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        compress_pdf_processor,
        f"{stored.path.stem}_compressed.pdf",
        input_path=stored.path,
        level=request.level,
    )


@router.post("/repair", response_model=ProcessResponse)
def repair_pdf(request: RepairRequest) -> ProcessResponse:
    # Uploaded as kind="damaged_pdf", so it never passed the readable-PDF check.
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        repair_pdf_processor,
        f"{stored.path.stem}_repaired.pdf",
        input_path=stored.path,
    )


@router.post("/ocr", response_model=ProcessResponse)
def ocr_pdf(request: OCRRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    return run_tool(
        ocr_pdf_processor,
        f"{stored.path.stem}_ocr.pdf",
        input_path=stored.path,
        language=request.language,
        force=request.force,
        deskew=request.deskew,
    )
