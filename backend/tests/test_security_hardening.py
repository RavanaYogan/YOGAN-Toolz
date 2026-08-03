"""Proves the confidentiality rules hold: permissions, redaction, no secrets.

These tests exist because the app handles documents that must not leak. Each one
asserts a property that a future refactor could quietly break.
"""

import json
import logging
import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.logging_config import JSONFormatter, file_label
from app.main import app
from app.services.workspace_service import DIR_MODE, FILE_MODE

PASSWORD = "correct horse battery staple"


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path):
    with path.open("rb") as handle:
        return client.post(
            "/api/v1/files/upload",
            files={"file": (path.name, handle, "application/pdf")},
        ).json()


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


# --- File permissions ---


def test_uploaded_document_is_owner_only(client, make_pdf, workspace):
    """A confidential upload must not be readable by other accounts."""
    _upload(client, make_pdf("secret.pdf", pages=1))

    uploads = list((workspace.root / "uploads").iterdir())
    assert uploads, "no upload entry was created"
    for entry in uploads:
        assert _mode(entry) == DIR_MODE, f"{entry} is {oct(_mode(entry))}"
        for child in entry.iterdir():
            assert _mode(child) == FILE_MODE, f"{child} is {oct(_mode(child))}"
            assert not _mode(child) & stat.S_IROTH, "world-readable document"
            assert not _mode(child) & stat.S_IRGRP, "group-readable document"


def test_result_document_is_owner_only(client, make_pdf, workspace):
    first = _upload(client, make_pdf("a.pdf", pages=1))
    second = _upload(client, make_pdf("b.pdf", pages=1))

    client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    )

    results = list((workspace.root / "results").iterdir())
    assert results, "no result entry was created"
    for entry in results:
        assert _mode(entry) == DIR_MODE
        for child in entry.iterdir():
            assert _mode(child) == FILE_MODE, f"{child} is {oct(_mode(child))}"


def test_workspace_buckets_are_owner_only(client, make_pdf, workspace):
    first = _upload(client, make_pdf("a.pdf", pages=1))
    second = _upload(client, make_pdf("b.pdf", pages=1))
    # Merge so the results bucket exists too, not just uploads.
    client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    )

    assert _mode(workspace.root) == DIR_MODE
    for bucket in ("uploads", "results"):
        assert _mode(workspace.root / bucket) == DIR_MODE


# --- Filename redaction ---


def test_filenames_are_redacted_by_default(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "log_filenames", False)

    label = file_label("Q4_Redundancies_Legal.pdf")

    assert "Redundancies" not in label
    assert label.endswith(".pdf")
    assert len(label) == 12  # 8 hex chars + ".pdf"


def test_redaction_is_stable_for_the_same_name(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "log_filenames", False)

    assert file_label("report.pdf") == file_label("report.pdf")
    assert file_label("report.pdf") != file_label("other.pdf")


def test_operator_can_opt_in_to_real_filenames(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "log_filenames", True)

    assert file_label("Q4_Redundancies_Legal.pdf") == "Q4_Redundancies_Legal.pdf"


def test_upload_log_does_not_contain_the_filename(client, make_pdf, caplog, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "log_filenames", False)
    caplog.set_level(logging.INFO)

    _upload(client, make_pdf("Q4_Redundancies_Legal.pdf", pages=1))

    blob = "\n".join(str(record.__dict__) for record in caplog.records)
    assert "Redundancies" not in blob


# --- Secrets never reach a log ---


def test_formatter_redacts_forbidden_keys():
    """Defence in depth: if any future code logs a password, it is scrubbed."""
    record = logging.LogRecord(
        "t", logging.INFO, __file__, 1, "attempt", (), None
    )
    record.password = "hunter2"
    record.api_key = "sk-secret"
    record.operation = "unlock_pdf"

    payload = json.loads(JSONFormatter().format(record))

    assert payload["password"] == "[redacted]"
    assert payload["api_key"] == "[redacted]"
    assert payload["operation"] == "unlock_pdf"
    assert "hunter2" not in json.dumps(payload)


def test_no_password_reaches_logs_through_the_api(client, make_pdf, caplog):
    caplog.set_level(logging.DEBUG)
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    protected = client.post(
        "/api/v1/tools/protect",
        json={"file_id": stored["file_id"], "password": PASSWORD},
    ).json()

    locked = client.get(f"/api/v1/results/{protected['result_id']}/download").content

    blob = "\n".join(
        [r.getMessage() for r in caplog.records] + [str(r.__dict__) for r in caplog.records]
    )
    assert PASSWORD not in blob
    assert locked[:5] == b"%PDF-"


def test_wrong_password_is_audited_without_the_value(client, make_pdf, caplog):
    caplog.set_level(logging.INFO)
    stored = _upload(client, make_pdf("locked.pdf", pages=1, password="secret"))

    client.post(
        "/api/v1/tools/unlock",
        json={"file_id": stored["file_id"], "password": "guessguess"},
    )

    events = [getattr(r, "event", None) for r in caplog.records]
    assert "unlock.rejected" in events

    blob = "\n".join(str(r.__dict__) for r in caplog.records)
    assert "guessguess" not in blob
    assert "secret" not in blob


# --- Audit trail ---


def test_every_operation_emits_an_audit_event(client, make_pdf, caplog):
    caplog.set_level(logging.INFO)
    first = _upload(client, make_pdf("a.pdf", pages=1))
    second = _upload(client, make_pdf("b.pdf", pages=1))

    merged = client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    ).json()
    client.get(f"/api/v1/results/{merged['result_id']}/download")

    events = [getattr(r, "event", None) for r in caplog.records]
    for expected in (
        "upload.stored",
        "tool.started",
        "tool.completed",
        "result.downloaded",
    ):
        assert expected in events, f"missing audit event: {expected}"


def test_completed_event_carries_duration_and_size(client, make_pdf, caplog):
    caplog.set_level(logging.INFO)
    first = _upload(client, make_pdf("a.pdf", pages=1))
    second = _upload(client, make_pdf("b.pdf", pages=1))

    client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    )

    completed = next(
        r for r in caplog.records if getattr(r, "event", None) == "tool.completed"
    )
    assert isinstance(completed.duration_ms, int)
    assert completed.output_bytes > 0
    assert completed.operation == "merge_pdf"


def test_failure_emits_a_failed_event_with_a_reason(client, make_pdf, caplog):
    caplog.set_level(logging.INFO)
    stored = _upload(client, make_pdf("doc.pdf", pages=2))

    client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "ranges", "pages": "99"},
    )

    failed = next(
        r for r in caplog.records if getattr(r, "event", None) == "tool.failed"
    )
    assert failed.reason == "ValidationError"
    assert failed.operation == "split_pdf"
