from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path, kind: str = "pdf", mime: str = "application/pdf"):
    with path.open("rb") as handle:
        return client.post(
            f"/api/v1/files/upload?kind={kind}",
            files={"file": (path.name, handle, mime)},
        ).json()


def test_jpg_to_pdf_roundtrip(client, make_image):
    a = _upload(client, make_image("a.jpg"), kind="image", mime="image/jpeg")
    b = _upload(client, make_image("b.jpg"), kind="image", mime="image/jpeg")

    body = client.post(
        "/api/v1/tools/jpg-to-pdf",
        json={"file_ids": [a["file_id"], b["file_id"]], "page_size": "a4"},
    ).json()

    assert body["page_count"] == 2
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "application/pdf"


def test_jpg_to_pdf_rejects_a_pdf_upload(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))  # kind=pdf, wrong type

    response = client.post(
        "/api/v1/tools/jpg-to-pdf", json={"file_ids": [stored["file_id"]]}
    )

    assert response.status_code == 400
    assert "not the right file type" in response.json()["detail"]


def test_watermark_roundtrip(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=2))

    body = client.post(
        "/api/v1/tools/watermark",
        json={"file_id": stored["file_id"], "text": "CONFIDENTIAL", "opacity": 0.2},
    ).json()

    assert body["page_count"] == 2
    assert body["details"]["Watermarked"] == "2 of 2 pages"


def test_watermark_empty_text_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/watermark", json={"file_id": stored["file_id"], "text": ""}
    )

    assert response.status_code == 422


def test_page_numbers_roundtrip(client, make_pdf, tmp_path: Path):
    import fitz

    stored = _upload(client, make_pdf("doc.pdf", pages=3))

    body = client.post(
        "/api/v1/tools/page-numbers",
        json={"file_id": stored["file_id"], "position": "bottom-right", "start_number": 1},
    ).json()

    assert body["page_count"] == 3
    saved = tmp_path / "n.pdf"
    saved.write_bytes(client.get(f"/api/v1/results/{body['result_id']}/download").content)
    with fitz.open(saved) as doc:
        assert "1" in doc[0].get_text()


def test_page_numbers_bad_position_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/page-numbers",
        json={"file_id": stored["file_id"], "position": "middle"},
    )

    assert response.status_code == 422


def test_crop_roundtrip(client, make_pdf, tmp_path: Path):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    body = client.post(
        "/api/v1/tools/crop",
        json={"file_id": stored["file_id"], "left": 50, "right": 50},
    ).json()

    assert body["page_count"] == 1
    saved = tmp_path / "c.pdf"
    saved.write_bytes(client.get(f"/api/v1/results/{body['result_id']}/download").content)
    assert round(float(PdfReader(saved).pages[0].cropbox.width)) == 595 - 100


def test_crop_all_zero_is_400(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post("/api/v1/tools/crop", json={"file_id": stored["file_id"]})

    assert response.status_code == 400
    assert "at least one margin" in response.json()["detail"]
