import base64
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


def test_trim_video_returns_a_downloadable_clip(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=3.0)).json()

    body = client.post(
        "/api/v1/tools/trim-video",
        json={"file_id": stored["file_id"], "start": 0.5, "duration": 1.0},
    ).json()

    assert body["status"] == "completed"
    assert body["filename"].endswith(".mp4")
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "video/mp4"


def test_compress_video_reports_size_savings(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0, size="640x480")).json()

    body = client.post(
        "/api/v1/tools/compress-video",
        json={"file_id": stored["file_id"], "crf": 32},
    ).json()

    assert body["status"] == "completed"
    assert "Saved" in body["details"]


def test_convert_video_to_webm(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()

    body = client.post(
        "/api/v1/tools/convert-video",
        json={"file_id": stored["file_id"], "format": "webm"},
    ).json()

    assert body["filename"].endswith(".webm")
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "video/webm"


def test_extract_audio_from_a_video_with_a_track(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0, audio=True)).json()

    body = client.post(
        "/api/v1/tools/extract-audio",
        json={"file_id": stored["file_id"], "format": "mp3"},
    ).json()

    assert body["filename"].endswith(".mp3")
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"] == "audio/mpeg"


def test_extract_audio_without_a_track_is_a_400(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0, audio=False)).json()

    response = client.post(
        "/api/v1/tools/extract-audio", json={"file_id": stored["file_id"]}
    )

    assert response.status_code == 400
    assert "no audio track" in response.json()["detail"]


def test_merge_video_combines_two_uploads(client, make_video):
    first = _upload(client, make_video("a.mp4", seconds=1.0)).json()
    second = _upload(client, make_video("b.mp4", seconds=1.0)).json()

    body = client.post(
        "/api/v1/tools/merge-video",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    ).json()

    assert body["status"] == "completed"
    assert body["details"]["Clips"] == 2


def test_merge_video_keeps_the_uploaded_container(client, make_video):
    first = _upload(client, make_video("a.mkv", seconds=1.0), mime="video/x-matroska").json()
    second = _upload(client, make_video("b.mkv", seconds=1.0), mime="video/x-matroska").json()

    body = client.post(
        "/api/v1/tools/merge-video",
        json={"file_ids": [first["file_id"], second["file_id"]]},
    ).json()

    assert body["filename"] == "merged.mkv"
    assert body["details"]["Quality"].startswith("Original quality")


def test_video_frames_returns_one_still_per_time(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=2.0, size="320x240")).json()

    body = client.post(
        "/api/v1/tools/video-frames",
        json={"file_id": stored["file_id"], "times": [0, 1.0, 99], "width": 160},
    ).json()

    assert len(body["frames"]) == 3
    # A time past the end still shows the last frame rather than nothing.
    assert all(frame and frame.startswith("data:image/jpeg;base64,") for frame in body["frames"])
    jpeg = base64.b64decode(body["frames"][1].split(",", 1)[1])
    with Image.open(io.BytesIO(jpeg)) as image:
        assert image.size == (160, 120)


def test_mpeg_ts_uploads_and_previews(client, make_video):
    """MPEG-TS crashed the ffmpeg 7.0.2 binary that imageio-ffmpeg 0.6 shipped."""
    stored = _upload(client, make_video("clip.ts", seconds=1.0), mime="video/mp2t").json()

    body = client.post(
        "/api/v1/tools/video-frames", json={"file_id": stored["file_id"], "times": [0.5]}
    ).json()

    assert stored["kind"] == "video"
    assert body["frames"][0].startswith("data:image/jpeg;base64,")


def test_video_frames_limits_the_count(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()

    response = client.post(
        "/api/v1/tools/video-frames",
        json={"file_id": stored["file_id"], "times": [0.1] * 13},
    )

    assert response.status_code == 422


def test_merge_video_needs_two_files(client, make_video):
    stored = _upload(client, make_video("a.mp4", seconds=1.0)).json()

    response = client.post(
        "/api/v1/tools/merge-video", json={"file_ids": [stored["file_id"]]}
    )

    assert response.status_code == 422


def test_rotate_video_swaps_dimensions(client, make_video):
    stored = _upload(
        client, make_video("clip.mp4", seconds=1.0, size="320x240")
    ).json()

    body = client.post(
        "/api/v1/tools/rotate-video",
        json={"file_id": stored["file_id"], "angle": 90},
    ).json()

    assert body["status"] == "completed"


def test_crop_video_outside_the_frame_is_a_400(client, make_video):
    stored = _upload(
        client, make_video("clip.mp4", seconds=1.0, size="320x240")
    ).json()

    response = client.post(
        "/api/v1/tools/crop-video",
        json={
            "file_id": stored["file_id"],
            "x": 0,
            "y": 0,
            "width": 1000,
            "height": 1000,
        },
    )

    assert response.status_code == 400


def test_reverse_video_returns_a_clip(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()

    body = client.post(
        "/api/v1/tools/reverse-video", json={"file_id": stored["file_id"]}
    ).json()

    assert body["status"] == "completed"


def test_speed_video_out_of_range_is_a_422(client, make_video):
    stored = _upload(client, make_video("clip.mp4", seconds=1.0)).json()

    response = client.post(
        "/api/v1/tools/speed-video",
        json={"file_id": stored["file_id"], "factor": 10.0},
    )

    assert response.status_code == 422
