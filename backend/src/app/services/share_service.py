"""Share PDF: a public link to one uploaded PDF that stops working after 24 hours.

Shares live in their own bucket, apart from uploads and results, because they
must outlast the workspace's short TTL. The link id is a random UUID, so it
cannot be guessed; anyone holding it can open the PDF until it expires or its
owner revokes it.
"""

import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from app.logging_config import file_label
from app.services.auth_service import current_owner
from app.services.file_service import StoredFile
from app.services.validation_service import ValidationError
from app.services.workspace_service import workspace_service

logger = logging.getLogger(__name__)

SHARES = "shares"
SHARE_TTL_SECONDS = 24 * 60 * 60
MAX_SHARE_BYTES = 25 * 1024 * 1024
#: Live links one account may hold at once.
MAX_ACTIVE_SHARES = 10
NOT_FOUND = "This link has expired or does not exist."


@dataclass(frozen=True)
class Share:
    share_id: str
    filename: str
    path: Path
    expires_at: int


def _live(meta: dict | None, now: float) -> bool:
    return meta is not None and meta.get("expires_at", 0) > now


class ShareService:
    def __init__(self):
        self.workspace = workspace_service

    def _entries(self):
        """Every share directory with its metadata, live or not."""
        bucket = self.workspace.root / SHARES
        if not bucket.is_dir():
            return
        for entry_dir in bucket.iterdir():
            if entry_dir.is_dir():
                yield entry_dir, self.workspace.read_meta(entry_dir)

    def _count_active(self, owner: str | None) -> int:
        now = time.time()
        return sum(
            1 for _, meta in self._entries() if _live(meta, now) and meta.get("owner") == owner
        )

    def create(self, stored: StoredFile) -> Share:
        """Copy an uploaded PDF into a new share owned by the caller."""
        if stored.path.stat().st_size > MAX_SHARE_BYTES:
            raise ValidationError(
                f"Share PDF takes files up to {MAX_SHARE_BYTES // (1024 * 1024)} MB."
            )
        owner = current_owner.get()
        if self._count_active(owner) >= MAX_ACTIVE_SHARES:
            raise ValidationError(
                f"You already have {MAX_ACTIVE_SHARES} live links. Revoke one or wait "
                "for one to expire."
            )

        share_id, entry_dir = self.workspace.create_entry(SHARES)
        target = entry_dir / stored.filename
        try:
            with stored.path.open("rb") as source, self.workspace.secure_open(target) as sink:
                shutil.copyfileobj(source, sink)
            expires_at = int(time.time()) + SHARE_TTL_SECONDS
            self.workspace.write_meta(
                entry_dir,
                {"filename": stored.filename, "owner": owner, "expires_at": expires_at},
            )
        except Exception:
            self.workspace.delete_entry(entry_dir)
            raise

        logger.info(
            "Share link created",
            extra={
                "event": "share.created",
                "share_id": share_id,
                "file": file_label(stored.filename),
                "expires_at": expires_at,
            },
        )
        return Share(share_id, stored.filename, target, expires_at)

    def open(self, share_id: str) -> Share:
        """The shared PDF behind a link, for anyone holding it, until it expires."""
        entry_dir = self.workspace.entry_path(SHARES, share_id, touch=False)
        meta = self.workspace.read_meta(entry_dir) if entry_dir else None
        if not _live(meta, time.time()):
            raise ValidationError(NOT_FOUND)
        path = entry_dir / meta["filename"]
        if not path.is_file():
            raise ValidationError(NOT_FOUND)
        return Share(share_id, meta["filename"], path, meta["expires_at"])

    def revoke(self, share_id: str) -> None:
        """Delete a link now. Only its owner may; anyone else sees it as missing."""
        entry_dir = self.workspace.entry_path(SHARES, share_id, touch=False)
        meta = self.workspace.read_meta(entry_dir) if entry_dir else None
        if meta is None or meta.get("owner") != current_owner.get():
            raise ValidationError(NOT_FOUND)
        self.workspace.delete_entry(entry_dir)
        logger.info("Share link revoked", extra={"event": "share.revoked", "share_id": share_id})

    def purge_expired(self) -> int:
        """Delete expired or broken shares. Returns count removed."""
        now = time.time()
        removed = 0
        for entry_dir, meta in self._entries():
            if _live(meta, now):
                continue
            # No metadata yet: a share still being written, unless it is old.
            if meta is None and entry_dir.stat().st_mtime > now - SHARE_TTL_SECONDS:
                continue
            self.workspace.delete_entry(entry_dir)
            removed += 1
        if removed:
            logger.info(
                "Purged expired share links",
                extra={"event": "share.purged", "removed": removed},
            )
        return removed


share_service = ShareService()
