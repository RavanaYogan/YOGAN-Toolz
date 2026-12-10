"""OCR PDF end to end: upload a scan, run the tool, download a searchable PDF."""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path) -> dict:
    with path.open("rb") as handle:
        return client.post(
            "/api/v1/files/upload?kind=pdf",
            files={"file": (path.name, handle, "application/pdf")},
        ).json()


def _scan_pdf(path: Path) -> Path:
    page_image = Image.new("L", (1000, 700), 255)
    ImageDraw.Draw(page_image).text(
        (80, 80),
        "Searchable invoice 1187",
        fill=0,
        font=ImageFont.load_default(size=32),
    )
    page_image.save(path, "PDF", resolution=150)
    return path


def test_ocr_pdf_roundtrip(client, tmp_path: Path):
    stored = _upload(client, _scan_pdf(tmp_path / "scan.pdf"))

    response = client.post("/api/v1/tools/ocr-pdf", json={"file_id": stored["file_id"]})

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "scan_ocr.pdf"
    assert body["page_count"] == 1
    assert body["details"]["Pages recognised"] == "1 of 1"
    assert body["text"].startswith("## Page 1\n\n")
    assert "Searchable invoice 1187" in body["text"]
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "application/pdf"
    text = PdfReader(io.BytesIO(download.content)).pages[0].extract_text()
    assert "Searchable invoice 1187" in text


def test_ocr_pdf_already_searchable_is_400(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("text.pdf", pages=1))

    response = client.post("/api/v1/tools/ocr-pdf", json={"file_id": stored["file_id"]})

    assert response.status_code == 400
    assert "already has searchable text" in response.json()["detail"]


def test_ocr_pdf_can_recognise_every_page(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("text.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/ocr-pdf",
        json={"file_id": stored["file_id"], "skip_text_pages": False},
    )

    assert response.status_code == 200
    assert response.json()["details"]["Pages recognised"] == "1 of 1"


def test_ocr_pdf_password_protected_is_400(client, make_pdf):
    stored = _upload(client, make_pdf("locked.pdf", pages=1, password="secret"))

    response = client.post("/api/v1/tools/ocr-pdf", json={"file_id": stored["file_id"]})

    assert response.status_code == 400
    assert "password protected" in response.json()["detail"]
