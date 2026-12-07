from typing import Literal

from fastapi import APIRouter, File, Query, UploadFile

from app.schemas.common import FileUploadResponse
from app.services.file_service import file_service

router = APIRouter(prefix="/files", tags=["files"])


@router.post("/upload", response_model=FileUploadResponse)
def upload_file(
    file: UploadFile = File(...),
    kind: Literal["pdf", "image", "video", "audio", "damaged_pdf", "any"] = Query(
        default="pdf",
        description=(
            "What the upload is validated as. 'image' for JPG to PDF, "
            "'video' for Video to GIF; 'damaged_pdf' checks the signature "
            "only, for Repair PDF; 'any' takes the file unchecked and "
            "unlimited, for Folder to ZIP."
        ),
    ),
) -> FileUploadResponse:
    stored = file_service.save_upload(
        file.file, file.filename or "document.pdf", kind=kind
    )
    return FileUploadResponse(
        file_id=stored.file_id,
        filename=stored.filename,
        page_count=stored.page_count,
        encrypted=stored.encrypted,
        kind=stored.kind,
        details=stored.details,
    )
