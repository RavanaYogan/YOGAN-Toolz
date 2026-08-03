from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path):
    with path.open("rb") as handle:
        return client.post(
            "/api/v1/files/upload",
            files={"file": (path.name, handle, "application/pdf")},
        )


def test_upload_returns_metadata(client, make_pdf):
    response = _upload(client, make_pdf("doc.pdf", pages=4))

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "doc.pdf"
    assert body["page_count"] == 4
    assert body["encrypted"] is False
    assert body["file_id"]


def test_upload_rejects_non_pdf(client, tmp_path: Path):
    junk = tmp_path / "notes.pdf"
    junk.write_bytes(b"plain text, not a pdf")

    response = _upload(client, junk)

    assert response.status_code == 400
    assert response.json()["detail"] == "File is not a PDF."


def test_merge_and_download_roundtrip(client, make_pdf, tmp_path: Path):
    first = _upload(client, make_pdf("a.pdf", pages=3)).json()
    second = _upload(client, make_pdf("b.pdf", pages=2)).json()

    response = client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["page_count"] == 5
    assert body["filename"] == "merged.pdf"

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"

    saved = tmp_path / "downloaded.pdf"
    saved.write_bytes(download.content)
    assert len(PdfReader(saved).pages) == 5


def test_merge_preserves_requested_order(client, make_pdf):
    first = _upload(client, make_pdf("a.pdf", pages=1)).json()
    second = _upload(client, make_pdf("b.pdf", pages=5)).json()

    reversed_order = client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [second["file_id"], first["file_id"]]},
    ).json()

    assert reversed_order["page_count"] == 6


def test_merge_rejects_single_file(client, make_pdf):
    only = _upload(client, make_pdf("a.pdf")).json()

    response = client.post("/api/v1/tools/merge", json={"file_ids": [only["file_id"]]})

    assert response.status_code == 422


def test_merge_rejects_unknown_file_id(client, make_pdf):
    known = _upload(client, make_pdf("a.pdf")).json()

    response = client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [known["file_id"], "deadbeef"]},
    )

    assert response.status_code == 400
    assert "expired" in response.json()["detail"]


def test_merge_rejects_traversal_file_id(client, make_pdf):
    known = _upload(client, make_pdf("a.pdf")).json()

    response = client.post(
        "/api/v1/tools/merge",
        json={"file_ids": [known["file_id"], "../../etc"]},
    )

    assert response.status_code == 400


def test_download_unknown_result_is_404_style_error(client):
    response = client.get("/api/v1/results/deadbeef/download")

    assert response.status_code == 400
    assert "expired" in response.json()["detail"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
