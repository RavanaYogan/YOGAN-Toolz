import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path, kind: str = "video", mime: str = "video/mp4"):
    with path.open("rb") as handle:
        return client.post(
            f"/api/v1/files/upload?kind={kind}",
            files={"file": (path.name, handle, mime)},
        )


def test_upload_reports_video_metadata(client, make_video):
    body = _upload(client, make_video("clip.mp4", seconds=2.0, size="320x240")).json()

    assert body["kind"] == "video"
    assert body["details"]["resolution"] == "320x240"
    assert float(body["details"]["duration_seconds"]) == pytest.approx(2.0, abs=0.2)


def test_convert_returns_a_downloadable_gif(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=2.0)).json()

    body = client.post(
        "/api/v1/tools/video-to-gif",
        json={"file_id": stored["file_id"], "fps": 10, "width": 160},
    ).json()

    assert body["status"] == "completed"
    assert body["filename"].endswith(".gif")

    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "image/gif"
    with Image.open(io.BytesIO(download.content)) as image:
        assert image.format == "GIF"
        assert image.n_frames > 1
        assert image.size[0] == 160


def test_inline_previews_are_audited_as_previews(client, make_video, caplog):
    """The UI renders a GIF inline; that must not read as a download."""
    import logging

    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()
    body = client.post(
        "/api/v1/tools/video-to-gif",
        json={"file_id": stored["file_id"], "fps": 8, "width": 120},
    ).json()

    with caplog.at_level(logging.INFO):
        client.get(f"/api/v1/results/{body['result_id']}/download?preview=true")
        client.get(f"/api/v1/results/{body['result_id']}/download")

    events = [getattr(record, "event", None) for record in caplog.records]
    assert "result.previewed" in events
    assert "result.downloaded" in events


def test_a_pdf_uploaded_as_video_is_rejected(client, make_pdf):
    response = _upload(client, make_pdf("doc.pdf"), mime="application/pdf")

    assert response.status_code == 400
    assert "video" in response.json()["detail"]


def test_a_pdf_upload_cannot_be_fed_to_the_gif_tool(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf"), kind="pdf", mime="application/pdf").json()

    response = client.post(
        "/api/v1/tools/video-to-gif", json={"file_id": stored["file_id"]}
    )

    assert response.status_code == 400
    assert "not uploaded as a video" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"fps": 0},
        {"fps": 200},
        {"width": 2},
        {"max_colors": 500},
        {"dither": "swirl"},
        {"duration": 0},
        {"duration": 120},
        {"start": -5},
    ],
)
def test_out_of_range_options_are_refused(client, make_video, payload):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()

    response = client.post(
        "/api/v1/tools/video-to-gif", json={"file_id": stored["file_id"], **payload}
    )

    assert response.status_code == 422


def test_an_impossible_clip_is_a_400_not_a_500(client, make_video):
    """The old failure path ran a whole encode and then 500ed on validation."""
    stored = _upload(client, make_video("clip.mp4", seconds=4.0)).json()

    response = client.post(
        "/api/v1/tools/video-to-gif",
        json={"file_id": stored["file_id"], "start": 3.9, "fps": 8},
    )

    assert response.status_code == 400
    assert "frame" in response.json()["detail"]


def test_unknown_file_id_is_a_client_error(client):
    response = client.post(
        "/api/v1/tools/video-to-gif", json={"file_id": "does-not-exist"}
    )

    assert response.status_code == 400
