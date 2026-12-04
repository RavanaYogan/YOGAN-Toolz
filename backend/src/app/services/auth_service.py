"""Hosted-mode identity: who is calling, and which files are theirs.

Off unless `auth_required` is set. Then every /api/v1 request carries a
Supabase access token, and the verified user id becomes the owner that
file_service stamps on uploads and results and checks on every read.

The owner travels in a context variable rather than through every endpoint.
`require_user` is async on purpose: it runs in the request's own task, so the
value it sets is copied into the threadpool that runs the sync endpoints.

Downloads cannot carry a header when the browser follows a link or loads a
preview, so a result can also be fetched with a short-lived signed token that
names the result and its owner.
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from contextvars import ContextVar
from functools import lru_cache

import jwt
from fastapi import HTTPException, Request

from app.config import settings

logger = logging.getLogger(__name__)

SIGN_IN_REQUIRED = "Sign in to use this tool."
NOT_INVITED = "This account does not have access yet. Ask the site owner for an invite."
TOO_MANY_REQUESTS = "Too many requests. Wait a minute and try again."
RATE_WINDOW_SECONDS = 60

#: The verified user id for the request in flight. None when auth is off.
current_owner: ContextVar[str | None] = ContextVar("current_owner", default=None)

_generated_download_secret = secrets.token_urlsafe(32)


@lru_cache(maxsize=4)
def _jwks_client(jwks_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(jwks_url, cache_keys=True)


def _issuer() -> str:
    return f"{(settings.supabase_url or '').rstrip('/')}/auth/v1"


class AccessDenied(Exception):
    """A valid sign-in whose email is not on the invite list."""


def _email_matches(email: str, entries: list[str]) -> bool:
    email = email.strip().lower()
    for entry in entries:
        entry = entry.strip().lower()
        if entry.startswith("@") and email.endswith(entry):
            return True
        if email == entry:
            return True
    return False


def email_allowed(email: str | None) -> bool:
    """True when invites are off, or the email matches an address or @domain entry."""
    if not settings.allowed_emails:
        return True
    if not email:
        return False
    return _email_matches(email, settings.allowed_emails)


class SeatRegistry:
    """Open seats beyond the invite list, first come, first served, kept on disk."""

    def __init__(self):
        self._lock = threading.Lock()
        self._holders: dict[str, str] | None = None

    def _load(self) -> dict[str, str]:
        if self._holders is None:
            try:
                self._holders = json.loads(settings.seat_file.read_text())
            except FileNotFoundError:
                self._holders = {}
        return self._holders

    def _save(self, holders: dict[str, str]) -> None:
        settings.seat_file.parent.mkdir(parents=True, exist_ok=True)
        staging = settings.seat_file.with_suffix(".tmp")
        descriptor = os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w") as handle:
            json.dump(holders, handle, indent=1)
        os.replace(staging, settings.seat_file)

    def admit(self, owner: str, email: str | None) -> bool:
        """True when this user holds a seat, or takes one of those still free."""
        if settings.open_seats <= 0 or not email:
            return False
        if settings.seat_emails and not _email_matches(email, settings.seat_emails):
            return False
        with self._lock:
            holders = self._load()
            if owner in holders:
                return True
            if len(holders) >= settings.open_seats:
                return False
            holders = {**holders, owner: email.strip().lower()}
            self._save(holders)
            self._holders = holders
        logger.info(
            "Open seat taken",
            extra={"event": "auth.seat_taken", "owner": owner, "seats_used": len(holders)},
        )
        return True

    def reset(self) -> None:
        with self._lock:
            self._holders = None


seat_registry = SeatRegistry()


def verify_access_token(token: str) -> str:
    """Return the user id in a Supabase access token.

    Raises jwt.PyJWTError for a bad token and AccessDenied for an uninvited email.
    """
    if settings.supabase_jwt_secret:
        key = settings.supabase_jwt_secret
        algorithms = ["HS256"]
    else:
        if not settings.supabase_url:
            raise jwt.InvalidTokenError("No Supabase project configured.")
        key = _jwks_client(f"{_issuer()}/.well-known/jwks.json").get_signing_key_from_jwt(
            token
        )
        algorithms = ["RS256", "ES256"]

    claims = jwt.decode(
        token,
        key,
        algorithms=algorithms,
        audience="authenticated",
        issuer=_issuer(),
        options={"require": ["exp", "sub"]},
    )
    email = claims.get("email")
    if not email_allowed(email) and not seat_registry.admit(claims["sub"], email):
        raise AccessDenied(claims["sub"])
    return claims["sub"]


def bearer_owner(request: Request) -> str | None:
    """The user id from a valid Authorization header, or None. Raises AccessDenied."""
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    try:
        return verify_access_token(token.strip())
    except jwt.PyJWTError as exc:
        logger.info(
            "Access token rejected",
            extra={"event": "auth.rejected", "reason": type(exc).__name__},
        )
        return None


class RateLimiter:
    """Sliding one-minute window per user, in memory. One API instance only."""

    def __init__(self):
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, owner: str, limit: int) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[owner]
            while hits and hits[0] <= now - RATE_WINDOW_SECONDS:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()


async def require_user(request: Request) -> None:
    """Router dependency: in hosted mode, insist on a signed-in, unthrottled user."""
    if not settings.auth_required:
        current_owner.set(None)
        return

    # JWKS lookups can hit the network on a key refresh; keep them off the loop.
    try:
        owner = await asyncio.to_thread(bearer_owner, request)
    except AccessDenied as denied:
        logger.warning(
            "Uninvited account refused",
            extra={"event": "auth.not_invited", "owner": str(denied)},
        )
        raise HTTPException(status_code=403, detail=NOT_INVITED) from denied
    if owner is None:
        raise HTTPException(
            status_code=401,
            detail=SIGN_IN_REQUIRED,
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not rate_limiter.allow(owner, settings.rate_limit_per_minute):
        logger.warning(
            "Rate limit hit", extra={"event": "auth.rate_limited", "owner": owner}
        )
        raise HTTPException(status_code=429, detail=TOO_MANY_REQUESTS)
    current_owner.set(owner)


def _download_secret() -> bytes:
    return (settings.download_token_secret or _generated_download_secret).encode()


def _signature(result_id: str, owner: str | None, expiry: int) -> str:
    message = f"{result_id}:{owner}:{expiry}".encode()
    return hmac.new(_download_secret(), message, hashlib.sha256).hexdigest()


def download_token(result_id: str) -> str | None:
    """A link token for the current owner's result. None when auth is off."""
    if not settings.auth_required:
        return None
    expiry = int(time.time()) + settings.workspace_ttl_seconds
    return f"{expiry}.{_signature(result_id, current_owner.get(), expiry)}"


def verify_download_token(result_id: str, owner: str | None, token: str) -> bool:
    expiry_text, _, signature = token.partition(".")
    try:
        expiry = int(expiry_text)
    except ValueError:
        return False
    if expiry < time.time():
        return False
    return hmac.compare_digest(signature, _signature(result_id, owner, expiry))
