import logging

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.logging_config import file_label
from app.services.file_service import file_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/results", tags=["results"])

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".zip": "application/zip",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


@router.get("/{result_id}/download")
def download_result(
    result_id: str,
    preview: bool = Query(
        default=False,
        description=(
            "Set by the UI when it renders a result inline. Recorded as a "
            "preview rather than a download, so the audit trail is not filled "
            "with downloads the user never asked for."
        ),
    ),
) -> FileResponse:
    result = file_service.get_result(result_id)

    # The moment data leaves the app. Worth an audit record of its own.
    logger.info(
        "Result previewed" if preview else "Result downloaded",
        extra={
            "event": "result.previewed" if preview else "result.downloaded",
            "result_id": result_id,
            "file": file_label(result.filename),
            "bytes": result.path.stat().st_size,
        },
    )
    return FileResponse(
        path=result.path,
        media_type=MEDIA_TYPES.get(result.path.suffix, "application/octet-stream"),
        filename=result.filename,
    )
