import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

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
        ).json()


def test_single_page_downloads_as_an_image(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("doc.pdf", pages=3))

    body = client.post(
        "/api/v1/tools/pdf-to-image",
        json={"file_id": stored["file_id"], "pages": "2"},
    ).json()

    assert body["file_count"] is None
    assert body["filename"].endswith(".jpg")

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "image/jpeg"
    with Image.open(io.BytesIO(download.content)) as image:
        assert image.format == "JPEG"


def test_many_pages_download_as_zip(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("doc.pdf", pages=3))

    body = client.post(
        "/api/v1/tools/pdf-to-image",
        json={"file_id": stored["file_id"], "image_format": "png"},
    ).json()

    assert body["file_count"] == 3
    assert body["filename"].endswith(".zip")

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(download.content)) as archive:
        assert len(archive.namelist()) == 3


def test_webp_download_has_right_content_type(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("doc.pdf", pages=1))

    body = client.post(
        "/api/v1/tools/pdf-to-image",
        json={"file_id": stored["file_id"], "image_format": "webp"},
    ).json()

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "image/webp"


def test_bad_dpi_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/pdf-to-image",
        json={"file_id": stored["file_id"], "dpi": 9000},
    )

    assert response.status_code == 422


def test_pdfa_conversion(client, make_labelled_pdf):
    stored = _upload(client, make_labelled_pdf("doc.pdf", pages=2))

    response = client.post(
        "/api/v1/tools/pdf-to-pdfa",
        json={"file_id": stored["file_id"], "variant": "pdfa-2"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["page_count"] == 2
    assert body["details"]["Standard"] == "PDF/A-2"

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "application/pdf"


def test_pdfa_bad_variant_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=1))

    response = client.post(
        "/api/v1/tools/pdf-to-pdfa",
        json={"file_id": stored["file_id"], "variant": "pdfa-7"},
    )

    assert response.status_code == 422
