from fastapi import APIRouter

from app.processors.merge_pdf import merge_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.merge import MergeRequest
from app.services.auth_service import download_token
from app.services.file_service import file_service

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/merge", response_model=ProcessResponse)
def merge_pdf(request: MergeRequest) -> ProcessResponse:
    inputs = [file_service.get_upload(fid).path for fid in request.file_ids]
    result_id, output_path = file_service.create_result_slot(request.output_filename)

    try:
        result = merge_pdf_processor.process(output_path, input_paths=inputs)
    except Exception:
        file_service.discard_result(result_id)
        raise

    stored = file_service.register_result(result_id, result.output_path)
    return ProcessResponse(
        status="completed",
        result_id=stored.result_id,
        filename=stored.filename,
        page_count=result.page_count,
        download_token=download_token(stored.result_id),
    )
