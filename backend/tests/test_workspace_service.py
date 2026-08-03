"""Workspace lifecycle: the TTL must expire abandoned work, not active work."""

import time
from pathlib import Path

from app.services.workspace_service import UPLOADS, WorkspaceService


def _entry_with_file(ws: WorkspaceService) -> tuple[str, Path]:
    entry_id, entry_dir = ws.create_entry(UPLOADS)
    (entry_dir / "doc.pdf").write_bytes(b"%PDF-1.4 payload")
    return entry_id, entry_dir


def test_purge_removes_abandoned_entries(tmp_path: Path):
    ws = WorkspaceService(root=tmp_path / "ws", ttl_seconds=1)
    entry_id, _ = _entry_with_file(ws)

    time.sleep(1.2)

    assert ws.purge_expired() == 1
    assert ws.entry_path(UPLOADS, entry_id) is None


def test_purge_keeps_an_entry_still_in_use(tmp_path: Path):
    """Reading a file must reset its clock.

    Otherwise the TTL means "created N seconds ago", and a user who spends
    longer than that reordering pages loses the document mid-session.
    """
    ws = WorkspaceService(root=tmp_path / "ws", ttl_seconds=1)
    entry_id, _ = _entry_with_file(ws)

    for _ in range(3):
        time.sleep(0.5)
        assert ws.entry_path(UPLOADS, entry_id) is not None  # the user is active

    assert ws.purge_expired() == 0
    assert ws.entry_path(UPLOADS, entry_id) is not None


def test_purge_distinguishes_active_from_abandoned(tmp_path: Path):
    ws = WorkspaceService(root=tmp_path / "ws", ttl_seconds=1)
    active, _ = _entry_with_file(ws)
    abandoned, _ = _entry_with_file(ws)

    for _ in range(3):
        time.sleep(0.5)
        ws.entry_path(UPLOADS, active)

    assert ws.purge_expired() == 1
    assert ws.entry_path(UPLOADS, active) is not None
    assert ws.entry_path(UPLOADS, abandoned) is None


def test_touch_can_be_declined(tmp_path: Path):
    """Purging must be able to look without resetting the clock it reads."""
    ws = WorkspaceService(root=tmp_path / "ws", ttl_seconds=1)
    entry_id, _ = _entry_with_file(ws)

    time.sleep(1.2)
    ws.entry_path(UPLOADS, entry_id, touch=False)

    assert ws.purge_expired() == 1


def test_traversal_ids_are_refused(tmp_path: Path):
    ws = WorkspaceService(root=tmp_path / "ws", ttl_seconds=60)
    _entry_with_file(ws)

    for evil in ("../../etc", "..", "../results", "/etc"):
        assert ws.entry_path(UPLOADS, evil) is None
