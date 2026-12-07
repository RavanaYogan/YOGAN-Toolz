"""The signed-in caller's session: when an open-seat sign-in ends."""

from fastapi import APIRouter, Request

from app.services.auth_service import session_expiry

router = APIRouter(prefix="/session", tags=["session"])


@router.get("")
def read_session(request: Request) -> dict[str, int | None]:
    """Epoch second the sign-in ends, so the site can sign out on time. None: no limit."""
    return {"expires_at": session_expiry(request)}
