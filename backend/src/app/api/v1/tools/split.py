from fastapi import APIRouter

from app.processors.split_pdf import MODE_RANGES, split_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.split import SplitRequest
from app.services.file_service import file_service
from app.services.tool_service import run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/split", response_model=ProcessResponse)
def split_pdf(request: SplitRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    stem = stored.path.stem

    # Range mode yields one document; the other modes yield many, so they zip.
    output_filename = (
        f"{stem}_split.pdf" if request.mode == MODE_RANGES else f"{stem}_split.zip"
    )

    return run_tool(
        split_pdf_processor,
        output_filename,
        input_path=stored.path,
        mode=request.mode,
        pages=request.pages,
        every_n=request.every_n,
    )
