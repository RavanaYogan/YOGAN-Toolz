import zipfile
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path, kind: str = "audio", mime: str = "audio/mpeg"):
    with path.open("rb") as handle:
        response = client.post(
            f"/api/v1/files/upload?kind={kind}",
            files={"file": (path.name, handle, mime)},
        )
    return response


def test_upload_reports_audio_details(client, make_audio):
    body = _upload(client, make_audio("tone.wav", seconds=3.0)).json()
    assert body["kind"] == "audio"
    assert body["details"]["format"] == "WAV"
    assert float(body["details"]["duration_seconds"]) == pytest.approx(3.0, abs=0.1)


def test_a_pdf_uploaded_as_audio_is_rejected(client, make_pdf):
    response = _upload(client, make_pdf("doc.pdf"), mime="application/pdf")
    assert response.status_code == 400
    assert "not readable audio" in response.json()["detail"]


def test_cut_keeps_the_upload_format(client, make_audio):
    stored = _upload(client, make_audio("tone.wav", seconds=4.0)).json()
    body = client.post(
        "/api/v1/tools/cut-audio",
        json={"file_id": stored["file_id"], "start": 1, "duration": 1.5},
    ).json()
    assert body["filename"] == "tone_cut.wav"
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.content[:4] == b"RIFF"


def test_split_returns_a_zip(client, make_audio):
    stored = _upload(client, make_audio(seconds=4.0)).json()
    body = client.post(
        "/api/v1/tools/split-audio",
        json={"file_id": stored["file_id"], "parts": 2, "format": "mp3"},
    ).json()
    assert body["file_count"] == 2
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    with zipfile.ZipFile(io.BytesIO(download.content)) as archive:
        assert len(archive.namelist()) == 2


@pytest.mark.parametrize(
    "tool, payload",
    [
        ("audio-volume", {"percent": 150}),
        ("fade-audio", {"fade_in": 1, "fade_out": 1}),
        ("audio-speed", {"factor": 1.25}),
    ],
)
def test_single_file_tools_return_audio(client, make_audio, tool, payload):
    stored = _upload(client, make_audio(seconds=3.0)).json()
    response = client.post(f"/api/v1/tools/{tool}", json={"file_id": stored["file_id"], **payload})
    assert response.status_code == 200, response.text
    assert response.json()["filename"].endswith(".mp3")


@pytest.mark.parametrize(
    "tool, payload",
    [
        ("audio-volume", {"percent": 500}),
        ("audio-speed", {"factor": 10}),
        ("fade-audio", {"fade_in": 60}),
        ("split-audio", {"parts": 1}),
        ("cut-audio", {"format": "flac"}),
    ],
)
def test_out_of_range_options_are_refused(client, make_audio, tool, payload):
    stored = _upload(client, make_audio(seconds=2.0)).json()
    response = client.post(f"/api/v1/tools/{tool}", json={"file_id": stored["file_id"], **payload})
    assert response.status_code == 422


def test_merge_audio(client, make_audio):
    ids = [
        _upload(client, make_audio(name, seconds=1.5)).json()["file_id"]
        for name in ("a.mp3", "b.mp3")
    ]
    body = client.post("/api/v1/tools/merge-audio", json={"file_ids": ids}).json()
    assert body["filename"] == "merged.mp3"


def test_a_video_upload_cannot_be_fed_to_an_audio_tool(client, make_video):
    stored = _upload(client, make_video("clip.mp4", audio=True), kind="video", mime="video/mp4").json()
    response = client.post("/api/v1/tools/cut-audio", json={"file_id": stored["file_id"]})
    assert response.status_code == 400
    assert "not uploaded as audio" in response.json()["detail"]


def test_images_to_video(client, make_image, make_audio):
    image = _upload(client, make_image("pic.jpg", (320, 240)), kind="image", mime="image/jpeg")
    audio = _upload(client, make_audio(seconds=3.0))
    body = client.post(
        "/api/v1/tools/images-to-video",
        json={"image_ids": [image.json()["file_id"]], "audio_id": audio.json()["file_id"], "duration": 2},
    )
    assert body.status_code == 200, body.text
    assert body.json()["filename"] == "slideshow.mp4"


@pytest.mark.parametrize(
    "tool, extra",
    [
        ("replace-video-audio", {}),
        ("add-audio-to-video", {"original_volume": 50, "added_volume": 120}),
    ],
)
def test_video_audio_tools(client, make_video, make_audio, tool, extra):
    video = _upload(client, make_video("clip.mp4", seconds=2.0, audio=True), kind="video", mime="video/mp4")
    audio = _upload(client, make_audio(seconds=1.0))
    response = client.post(
        f"/api/v1/tools/{tool}",
        json={"video_id": video.json()["file_id"], "audio_id": audio.json()["file_id"], **extra},
    )
    assert response.status_code == 200, response.text
    assert response.json()["filename"].endswith(".mp4")
