"""YouTube tool tests.

The default suite is hermetic: yt-dlp is replaced with fakes, so nothing here
touches the network. The one test that really downloads is marked
`integration` and skips unless YOGAN_TEST_YOUTUBE is set, matching how the
rest of the suite gates on services it cannot assume are reachable.
"""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.processors.youtube_download import youtube_download_processor
from app.services import youtube_service
from app.services.validation_service import ValidationError


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _formats(*heights: int, with_audio: bool = True) -> list[dict]:
    """Mimic what YouTube really returns: video-only streams plus audio."""
    formats = [
        {
            "height": height,
            "vcodec": "avc1.4d401f",
            "acodec": "none",
            "ext": "mp4",
            "filesize": height * 10_000,
        }
        for height in heights
    ]
    if with_audio:
        formats.append(
            {
                "height": None,
                "vcodec": "none",
                "acodec": "mp4a.40.2",
                "ext": "m4a",
                "filesize": 500_000,
            }
        )
    return formats


class FakeYDL:
    """Stands in for yt_dlp.YoutubeDL."""

    info: dict = {}
    raised: Exception | None = None

    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        if type(self).raised:
            raise type(self).raised
        return type(self).info

    def download(self, urls):
        if type(self).raised:
            raise type(self).raised


@pytest.fixture
def fake_ydl(monkeypatch):
    """Point the service at FakeYDL and hand the test its knobs."""
    import yt_dlp

    FakeYDL.info = {
        "id": "abc123",
        "title": "A Test Video",
        "uploader": "Someone",
        "duration": 120,
        "thumbnail": None,
        "formats": _formats(480, 720, 1080),
    }
    FakeYDL.raised = None
    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)
    monkeypatch.setattr(youtube_service, "_fetch_thumbnail", lambda url: None)
    return FakeYDL


# --- URL validation: this endpoint takes a URL, so it must not fetch anything ---


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc",
        "https://youtu.be/abc",
        "https://m.youtube.com/watch?v=abc",
        "youtube.com/watch?v=abc",
    ],
)
def test_youtube_urls_are_accepted(url):
    assert youtube_service.validate_url(url).startswith("http")


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.test/watch?v=abc",
        "https://youtube.com.evil.test/watch?v=abc",
        "http://127.0.0.1:8000/health",
        "http://169.254.169.254/latest/meta-data/",
        "file:///etc/passwd",
        "https://vimeo.com/12345",
    ],
)
def test_non_youtube_urls_are_refused(url):
    """An unrestricted fetcher on localhost would be a request-forgery hole."""
    with pytest.raises(ValidationError):
        youtube_service.validate_url(url)


def test_an_empty_url_is_refused():
    with pytest.raises(ValidationError, match="Paste a YouTube link"):
        youtube_service.validate_url("   ")


# --- Quality ladder ---


def test_only_ladder_qualities_that_exist_are_offered(fake_ydl):
    info = youtube_service.probe("https://youtu.be/abc")

    assert [q.height for q in info.qualities] == [1080, 720, 480]
    assert [q.label for q in info.qualities] == ["1080p", "720p", "480p"]


def test_a_video_whose_best_is_360p_is_still_usable(fake_ydl):
    """Plenty of older uploads top out here. Without a 360p rung they would be
    refused outright rather than offered the only quality they have."""
    fake_ydl.info = fake_ydl.info | {"formats": _formats(144, 240, 360)}

    info = youtube_service.probe("https://youtu.be/abc")

    assert [q.label for q in info.qualities] == ["360p"]


def test_360p_is_the_lowest_rung_offered(fake_ydl):
    fake_ydl.info = fake_ydl.info | {"formats": _formats(360, 480, 720)}

    info = youtube_service.probe("https://youtu.be/abc")

    assert [q.label for q in info.qualities] == ["720p", "480p", "360p"]


def test_junk_heights_below_the_ladder_are_dropped(fake_ydl):
    """YouTube lists storyboard-ish tiny formats; they are not qualities."""
    fake_ydl.info = fake_ydl.info | {"formats": _formats(27, 45, 144, 240, 480)}

    info = youtube_service.probe("https://youtu.be/abc")

    assert [q.height for q in info.qualities] == [480]


def test_eight_k_is_offered_when_present(fake_ydl):
    fake_ydl.info = fake_ydl.info | {"formats": _formats(4320, 2160, 1080)}

    info = youtube_service.probe("https://youtu.be/abc")

    assert [q.label for q in info.qualities] == ["8K", "4K", "1080p"]


def test_size_estimate_adds_the_audio_stream(fake_ydl):
    """The download fetches video plus audio, so the estimate must say so."""
    fake_ydl.info = fake_ydl.info | {"formats": _formats(1080)}

    info = youtube_service.probe("https://youtu.be/abc")

    assert info.qualities[0].estimated_bytes == 1080 * 10_000 + 500_000


def test_a_video_with_nothing_at_or_above_360p_is_refused(fake_ydl):
    fake_ydl.info = fake_ydl.info | {"formats": _formats(144, 240)}

    with pytest.raises(ValidationError, match="No downloadable video stream"):
        youtube_service.probe("https://youtu.be/abc")


def test_a_live_stream_is_refused(fake_ydl):
    fake_ydl.info = fake_ydl.info | {"is_live": True}

    with pytest.raises(ValidationError, match="live stream"):
        youtube_service.probe("https://youtu.be/abc")


# --- The format selector is what stops a silent downgrade ---


@pytest.mark.parametrize("height", youtube_service.QUALITY_LADDER)
def test_format_selector_pins_the_exact_height(height):
    """`height<=N` would hand back 360p for a 4K request. Every branch is `=`."""
    selector = youtube_service.format_selector(height)

    assert f"height={height}" in selector
    assert "height<=" not in selector
    # A video-only stream plus an audio stream: above 360p YouTube has no
    # single stream carrying both.
    assert "+bestaudio" in selector


@pytest.mark.parametrize("height", [144, 240, 900, 2161])
def test_download_rejects_a_quality_off_the_ladder(tmp_path, fake_ydl, height):
    with pytest.raises(ValidationError, match="Quality must be one of"):
        youtube_service.download("https://youtu.be/abc", height, tmp_path)


# --- Delivered quality is verified, not trusted ---


def test_a_downgraded_download_is_rejected_and_deleted(tmp_path, make_video, monkeypatch):
    """The whole promise: asking for 1080p must never yield a 240p file."""
    output = tmp_path / "out.mp4"
    small = make_video("small.mp4", seconds=1.0, size="320x240")

    def fake_download(url, height, target_dir):
        import shutil

        produced = Path(target_dir) / "download.mp4"
        shutil.copy(small, produced)
        return produced

    monkeypatch.setattr(youtube_service, "download", fake_download)

    with pytest.raises(ValidationError, match="240p stream"):
        youtube_download_processor.process(
            output, url="https://youtu.be/abc", height=1080
        )

    assert not output.exists()


def test_a_matching_download_is_accepted(tmp_path, make_video, monkeypatch):
    output = tmp_path / "out.mp4"
    source = make_video("source.mp4", seconds=1.0, size="854x480")

    def fake_download(url, height, target_dir):
        import shutil

        produced = Path(target_dir) / "download.mp4"
        shutil.copy(source, produced)
        return produced

    monkeypatch.setattr(youtube_service, "download", fake_download)

    result = youtube_download_processor.process(
        output, url="https://youtu.be/abc", height=480
    )

    assert result.output_path.is_file()
    assert result.details["Quality"] == "480p"
    assert result.details["Resolution"] == "854x480"


# --- Filenames ---


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Normal Title", "Normal_Title"),
        ("../../etc/passwd", "etc_passwd"),
        ("Sla/she\\s: and *stars*", "Sla_she_s_and_stars"),
        ("", "youtube-video"),
        ("   ", "youtube-video"),
    ],
)
def test_titles_are_reduced_to_safe_filenames(title, expected):
    assert youtube_service.safe_title(title) == expected


def test_a_safe_title_survives_the_workspace_filename_policy():
    """Two sanitisers run in series; the second must have nothing left to do."""
    from app.services.file_service import safe_filename

    name = f"{youtube_service.safe_title('Hello There: Part 2')}-1080p.mp4"

    assert safe_filename(name) == name


# --- API ---


def test_info_endpoint_returns_preview_and_qualities(client, fake_ydl):
    body = client.post(
        "/api/v1/tools/youtube-info", json={"url": "https://youtu.be/abc"}
    ).json()

    assert body["title"] == "A Test Video"
    assert body["duration"] == 120
    assert [q["label"] for q in body["qualities"]] == ["1080p", "720p", "480p"]


def test_info_endpoint_refuses_a_non_youtube_url(client, fake_ydl):
    response = client.post(
        "/api/v1/tools/youtube-info", json={"url": "https://evil.test/x"}
    )

    assert response.status_code == 400
    assert "Only YouTube links" in response.json()["detail"]


@pytest.mark.parametrize("height", [240, 900, 5000])
def test_download_endpoint_refuses_a_quality_off_the_ladder(
    client, fake_ydl, height
):
    response = client.post(
        "/api/v1/tools/youtube-download",
        json={"url": "https://youtu.be/abc", "height": height},
    )

    assert response.status_code == 422


def test_download_endpoint_accepts_360p(client, fake_ydl, make_video, monkeypatch):
    source = make_video("source.mp4", seconds=1.0, size="640x360")

    def fake_download(url, height, target_dir):
        import shutil

        produced = Path(target_dir) / "download.mp4"
        shutil.copy(source, produced)
        return produced

    monkeypatch.setattr(youtube_service, "download", fake_download)

    body = client.post(
        "/api/v1/tools/youtube-download",
        json={"url": "https://youtu.be/abc", "height": 360},
    ).json()

    assert body["details"]["Quality"] == "360p"
    assert body["details"]["Resolution"] == "640x360"


def test_download_endpoint_names_the_file_after_the_video(
    client, fake_ydl, make_video, monkeypatch
):
    source = make_video("source.mp4", seconds=1.0, size="854x480")

    def fake_download(url, height, target_dir):
        import shutil

        produced = Path(target_dir) / "download.mp4"
        shutil.copy(source, produced)
        return produced

    monkeypatch.setattr(youtube_service, "download", fake_download)

    body = client.post(
        "/api/v1/tools/youtube-download",
        json={"url": "https://youtu.be/abc", "height": 480},
    ).json()

    assert body["filename"] == "A_Test_Video-480p.mp4"
    assert body["details"]["Resolution"] == "854x480"


@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("YOGAN_TEST_YOUTUBE"),
    reason="set YOGAN_TEST_YOUTUBE=1 to really download from YouTube",
)
def test_really_downloads_the_requested_quality(tmp_path):
    """Against the live site, using Blender's Creative Commons upload."""
    from app.services.validation_service import validation_service

    output = tmp_path / "real.mp4"
    youtube_download_processor.process(
        output, url="https://www.youtube.com/watch?v=YE7VzlLtp-4", height=480
    )

    assert abs(validation_service.inspect_video(output).height - 480) <= 8
