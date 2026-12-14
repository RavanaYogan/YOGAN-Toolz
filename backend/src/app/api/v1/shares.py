"""Share PDF: create and revoke 24-hour public links, and serve them to anyone."""

import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.schemas.shares import RevokeResponse, ShareRequest, ShareResponse
from app.services.file_service import file_service
from app.services.share_service import share_service
from app.services.tool_service import resolve_inputs
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: Signed-in routes: making and revoking links.
router = APIRouter(prefix="/shares", tags=["shares"])
#: The link itself: no sign-in, the unguessable id is the key.
public_router = APIRouter(prefix="/shares", tags=["shares"])

PUBLIC_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex, nofollow",
}


@router.post("", response_model=ShareResponse)
def create_share(request: ShareRequest) -> ShareResponse:
    resolve_inputs([request.file_id])
    share = share_service.create(file_service.get_upload(request.file_id))
    return ShareResponse(
        share_id=share.share_id,
        filename=share.filename,
        expires_at=share.expires_at,
        path=f"/api/v1/shares/{share.share_id}",
    )


@router.post("/{share_id}/revoke", response_model=RevokeResponse)
def revoke_share(share_id: str) -> RevokeResponse:
    share_service.revoke(share_id)
    return RevokeResponse(revoked=True)


@public_router.get("/{share_id}")
def open_share(share_id: str) -> FileResponse:
    try:
        share = share_service.open(share_id)
    except ValidationError as missing:
        raise HTTPException(status_code=404, detail=str(missing)) from missing
    logger.info("Share link opened", extra={"event": "share.opened", "share_id": share_id})
    return FileResponse(
        path=share.path,
        media_type="application/pdf",
        filename=share.filename,
        content_disposition_type="inline",
        headers=PUBLIC_HEADERS,
    )
