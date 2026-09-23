import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.processors.folder_to_zip import FolderToZipProcessor, archive_name
from app.services.validation_service import ValidationError

processor = FolderToZipProcessor()


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, name: str, content: bytes):
    return client.post(
        "/api/v1/files/upload?kind=any",
        files={"file": (name, content, "application/octet-stream")},
    )


def test_archive_name_normalises_separators_and_dots():
    assert archive_name("docs\\./notes//a.txt") == "docs/notes/a.txt"


@pytest.mark.parametrize("bad", ["", "/", "../secret", "docs/../../etc/passwd"])
def test_archive_name_rejects_unusable_paths(bad):
    with pytest.raises(ValidationError):
        archive_name(bad)


def test_processor_keeps_folder_structure(tmp_path: Path):
    first = tmp_path / "a.txt"
    first.write_text("alpha")
    second = tmp_path / "empty.bin"
    second.write_bytes(b"")
    output = tmp_path / "out.zip"

    result = processor.process(
        output, entries=[(first, "top/a.txt"), (second, "top/sub/empty.bin")]
    )

    assert result.file_count == 2
    with zipfile.ZipFile(output) as archive:
        assert archive.namelist() == ["top/a.txt", "top/sub/empty.bin"]
        assert archive.read("top/a.txt") == b"alpha"


def test_processor_rejects_duplicate_paths(tmp_path: Path):
    source = tmp_path / "a.txt"
    source.write_text("alpha")

    with pytest.raises(ValidationError):
        processor.process(
            tmp_path / "out.zip", entries=[(source, "a.txt"), (source, "./a.txt")]
        )


def test_any_upload_skips_content_check_and_size_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 10)

    response = _upload(client, "notes.txt", b"well over ten bytes of plain text")

    assert response.status_code == 200
    assert response.json()["kind"] == "any"


def test_folder_to_zip_roundtrip(client, tmp_path: Path):
    readme = _upload(client, "readme.md", b"# hi").json()
    photo = _upload(client, "photo.jpg", b"not really a jpeg").json()

    response = client.post(
        "/api/v1/tools/folder-to-zip",
        json={
            "entries": [
                {"file_id": readme["file_id"], "path": "project/readme.md"},
                {"file_id": photo["file_id"], "path": "project/img/photo.jpg"},
            ],
            "output_filename": "project",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "project.zip"
    assert body["file_count"] == 2

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    archive_path = tmp_path / "download.zip"
    archive_path.write_bytes(download.content)
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.read("project/img/photo.jpg") == b"not really a jpeg"


def test_folder_to_zip_rejects_typed_uploads(client, make_pdf):
    with make_pdf("doc.pdf").open("rb") as handle:
        pdf = client.post(
            "/api/v1/files/upload", files={"file": ("doc.pdf", handle, "application/pdf")}
        ).json()

    response = client.post(
        "/api/v1/tools/folder-to-zip",
        json={"entries": [{"file_id": pdf["file_id"], "path": "doc.pdf"}]},
    )

    assert response.status_code == 400


def test_folder_to_zip_rejects_traversal_path(client):
    upload = _upload(client, "a.txt", b"alpha").json()

    response = client.post(
        "/api/v1/tools/folder-to-zip",
        json={"entries": [{"file_id": upload["file_id"], "path": "../a.txt"}]},
    )

    assert response.status_code == 400
