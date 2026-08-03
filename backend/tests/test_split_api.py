import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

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


def test_split_ranges_returns_pdf(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=10))

    response = client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "ranges", "pages": "2-4"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["page_count"] == 3
    assert body["file_count"] is None
    assert body["filename"].endswith(".pdf")

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "application/pdf"


def test_split_every_page_returns_zip(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=4))

    body = client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "every_page"},
    ).json()

    assert body["file_count"] == 4
    assert body["page_count"] is None
    assert body["filename"].endswith(".zip")

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/zip"

    with zipfile.ZipFile(io.BytesIO(download.content)) as archive:
        assert len(archive.namelist()) == 4
        assert archive.testzip() is None


def test_split_every_n_returns_zip(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=9))

    body = client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "every_n", "every_n": 4},
    ).json()

    assert body["file_count"] == 3


def test_split_bad_range_is_400(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=3))

    response = client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "ranges", "pages": "50"},
    )

    assert response.status_code == 400
    assert "does not exist" in response.json()["detail"]


def test_split_unknown_mode_is_422(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf", pages=3))

    response = client.post(
        "/api/v1/tools/split",
        json={"file_id": stored["file_id"], "mode": "diagonally"},
    )

    assert response.status_code == 422


def test_split_unknown_file_is_400(client):
    response = client.post(
        "/api/v1/tools/split",
        json={"file_id": "nope", "mode": "every_page"},
    )

    assert response.status_code == 400
