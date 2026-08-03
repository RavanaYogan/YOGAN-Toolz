from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app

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


def _download(client: TestClient, result_id: str, target: Path) -> Path:
    response = client.get(f"/api/v1/results/{result_id}/download")
    target.write_bytes(response.content)
    return target


# --- Rotate ---


def test_rotate_all_pages(client, make_pdf, tmp_path: Path):
    stored = _upload(client, make_pdf("doc.pdf", pages=3))

    body = client.post(
        "/api/v1/tools/rotate",
        json={"file_id": stored["file_id"], "rotation": 90},
    ).json()

    assert body["page_count"] == 3
    saved = _download(client, body["result_id"], tmp_path / "r.pdf")
    assert [p.get("/Rotate", 0) for p in PdfReader(saved).pages] == [90, 90, 90]


def test_rotate_selected_pages(client, make_pdf, tmp_path: Path):
    stored = _upload(client, make_pdf("doc.pdf", pages=4))

    body = client.post(
        "/api/v1/tools/rotate",
        json={"file_id": stored["file_id"], "rotation": 270, "pages": "1,4"},
    ).json()

    saved = _download(client, body["result_id"], tmp_path / "r.pdf")
    assert [p.get("/Rotate", 0) for p in PdfReader(saved).pages] == [270, 0, 0, 270]


def test_rotate_bad_angle_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/rotate",
        json={"file_id": stored["file_id"], "rotation": 45},
    )

    assert response.status_code == 422


# --- Protect / Unlock ---


def test_protect_then_unlock_over_the_api(client, make_pdf, tmp_path: Path):
    stored = _upload(client, make_pdf("doc.pdf", pages=2))

    protected = client.post(
        "/api/v1/tools/protect",
        json={"file_id": stored["file_id"], "password": PASSWORD},
    ).json()
    assert protected["details"]["Protected"] == "AES-256"

    locked = _download(client, protected["result_id"], tmp_path / "locked.pdf")
    assert PdfReader(locked).is_encrypted

    # Feed the protected file back in as a fresh upload and unlock it.
    relocked = _upload(client, locked)
    assert relocked["encrypted"] is True

    unlocked = client.post(
        "/api/v1/tools/unlock",
        json={"file_id": relocked["file_id"], "password": PASSWORD},
    ).json()
    assert unlocked["page_count"] == 2

    opened = _download(client, unlocked["result_id"], tmp_path / "open.pdf")
    assert not PdfReader(opened).is_encrypted


def test_unlock_wrong_password_is_400(client, make_pdf):
    stored = _upload(client, make_pdf("locked.pdf", pages=1, password="secret"))

    response = client.post(
        "/api/v1/tools/unlock",
        json={"file_id": stored["file_id"], "password": "guess"},
    )

    assert response.status_code == 400
    assert "did not open this PDF" in response.json()["detail"]


def test_short_password_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/protect",
        json={"file_id": stored["file_id"], "password": "ab"},
    )

    assert response.status_code == 422


def test_validation_errors_never_echo_the_password(client, make_pdf):
    """FastAPI's default 422 replays the submitted value. Ours must not."""
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/protect",
        json={"file_id": stored["file_id"], "password": "xy"},
    )

    assert response.status_code == 422
    assert "xy" not in response.text
    assert "input" not in response.text
    # The field and reason still reach the user.
    assert response.json()["detail"][0]["loc"] == ["body", "password"]


def test_error_responses_never_echo_the_password(client, make_pdf):
    stored = _upload(client, make_pdf("locked.pdf", pages=1, password="secret"))

    response = client.post(
        "/api/v1/tools/unlock",
        json={"file_id": stored["file_id"], "password": "topsecretguess"},
    )

    assert "topsecretguess" not in response.text
    assert "secret" not in response.json()["detail"]
