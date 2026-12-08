"""Pinterest and Instagram Reels download tests.

Hermetic like the YouTube suite: yt-dlp is replaced with a fake, and the pin.it
redirect is stubbed, so nothing here touches the network.
"""

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.processors.social_video_download import social_video_download_processor
from app.services import social_video_service
from app.services.social_video_service import INSTAGRAM, PINTEREST
from app.services.validation_service import ValidationError


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


class FakeYDL:
    """Stands in for yt_dlp.YoutubeDL and records the options it was given."""

    info: dict = {}
    raised: Exception | None = None
    last_options: dict = {}

    def __init__(self, options):
        type(self).last_options = options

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
    import yt_dlp

    FakeYDL.info = {
        "id": "123",
        "title": "A Test Reel",
        "uploader": "someone",
        "duration": 15,
        "thumbnail": None,
        "formats": [
            {"height": 1280, "width": 720, "vcodec": "avc1", "acodec": "none"},
            {"height": None, "vcodec": "none", "acodec": "mp4a.40.2"},
        ],
    }
    FakeYDL.raised = None
    FakeYDL.last_options = {}
    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)
    monkeypatch.setattr(social_video_service.youtube_service, "_fetch_thumbnail", lambda url: None)
    return FakeYDL


def _fake_download_from(source: Path):
    def fake_download(platform, url, target_dir):
        produced = Path(target_dir) / "download.mp4"
        shutil.copy(source, produced)
        return produced

    return fake_download


# --- URL validation: these endpoints take a URL, so they must not fetch anything ---


@pytest.mark.parametrize(
    "url",
    [
        "https://www.pinterest.com/pin/123456789/",
        "https://in.pinterest.com/pin/123456789/",
        "https://pinterest.co.uk/pin/123/",
        "pinterest.com/pin/123/",
    ],
)
def test_pinterest_urls_are_accepted(url):
    assert social_video_service.validate_url(PINTEREST, url).startswith("http")


@pytest.mark.parametrize(
    "url",
    [
        "https://www.instagram.com/reel/AbC123/",
        "https://instagram.com/reels/AbC123/",
        "https://www.instagram.com/p/AbC123/",
    ],
)
def test_instagram_urls_are_accepted(url):
    assert social_video_service.validate_url(INSTAGRAM, url).startswith("http")


HOSTILE_URLS = [
    "https://evil.test/pin/123",
    "https://pinterest.com.evil.test/pin/123",
    "https://instagram.com.evil.test/reel/abc",
    "https://evilpinterest.com/pin/123",
    "http://127.0.0.1:8000/health",
    "http://169.254.169.254/latest/meta-data/",
    "file:///etc/passwd",
    "https://www.youtube.com/watch?v=abc",
]


@pytest.mark.parametrize("platform", [PINTEREST, INSTAGRAM])
@pytest.mark.parametrize("url", HOSTILE_URLS)
def test_other_hosts_are_refused(platform, url):
    """An unrestricted fetcher on localhost would be a request-forgery hole."""
    with pytest.raises(ValidationError):
        social_video_service.validate_url(platform, url)


def test_each_platform_refuses_the_other():
    with pytest.raises(ValidationError, match="Only Pinterest links"):
        social_video_service.validate_url(PINTEREST, "https://www.instagram.com/reel/abc/")
    with pytest.raises(ValidationError, match="Only Instagram links"):
        social_video_service.validate_url(INSTAGRAM, "https://www.pinterest.com/pin/1/")


def test_an_empty_url_is_refused():
    with pytest.raises(ValidationError, match="Paste a Pinterest link"):
        social_video_service.validate_url(PINTEREST, "  ")


class FakeRedirect:
    """Stands in for http.client.HTTPSConnection, answering from a host map."""

    locations: dict[str, str | None] = {}

    def __init__(self, host, timeout=None):
        self.host = host

    def request(self, method, path, headers=None):
        self.key = f"{self.host}{path}"

    def getresponse(self):
        location = type(self).locations.get(self.key)

        class Response:
            def getheader(self, name):
                return location

        return Response()

    def close(self):
        pass


@pytest.fixture
def fake_redirect(monkeypatch):
    monkeypatch.setattr(social_video_service.http.client, "HTTPSConnection", FakeRedirect)
    return FakeRedirect


def test_a_pin_it_share_link_resolves_to_the_pin(fake_redirect):
    fake_redirect.locations = {
        "pin.it/abc": "https://api.pinterest.com/url_shortener/abc/redirect/",
        "api.pinterest.com/url_shortener/abc/redirect/": "https://www.pinterest.com/pin/1/",
    }

    resolved = social_video_service.validate_url(PINTEREST, "https://pin.it/abc")

    assert resolved == "https://www.pinterest.com/pin/1/"


def test_a_pin_it_link_that_redirects_off_pinterest_is_refused(fake_redirect):
    fake_redirect.locations = {"pin.it/abc": "http://169.254.169.254/latest/"}

    with pytest.raises(ValidationError, match="does not lead to a Pinterest video"):
        social_video_service.validate_url(PINTEREST, "https://pin.it/abc")


def test_a_pin_it_link_with_no_redirect_is_refused(fake_redirect):
    fake_redirect.locations = {}

    with pytest.raises(ValidationError):
        social_video_service.validate_url(PINTEREST, "https://pin.it/abc")


# --- yt-dlp is limited to the platform's own extractor ---


@pytest.mark.parametrize("platform", [PINTEREST, INSTAGRAM])
def test_only_the_platform_extractor_is_allowed(platform, fake_ydl):
    url = {"pinterest": "https://www.pinterest.com/pin/1/", "instagram": "https://www.instagram.com/reel/a/"}
    social_video_service.probe(platform, url[platform.key])

    assert fake_ydl.last_options["allowed_extractors"] == [platform.extractor]
    assert fake_ydl.last_options["ignoreconfig"] is True


def test_the_extractor_names_exist_in_yt_dlp():
    """A typo here would silently refuse every link, so check the real names."""
    from yt_dlp.extractor import gen_extractor_classes

    names = {extractor.IE_NAME.lower() for extractor in gen_extractor_classes()}

    assert PINTEREST.extractor in names
    assert INSTAGRAM.extractor in names


# --- Probe ---


def test_probe_reports_the_post_and_its_best_height(fake_ydl):
    info = social_video_service.probe(INSTAGRAM, "https://www.instagram.com/reel/a/")

    assert info.title == "A Test Reel"
    assert info.uploader == "someone"
    assert info.duration == 15
    assert info.height == 1280


def test_a_post_without_video_is_refused(fake_ydl):
    fake_ydl.info = {"title": "Just a picture", "formats": []}

    with pytest.raises(ValidationError, match="has no video"):
        social_video_service.probe(PINTEREST, "https://www.pinterest.com/pin/1/")


@pytest.mark.parametrize(
    "message, expected",
    [
        ("No suitable extractor found for URL", "not an Instagram Reel"),
        ("Requested content is not available, rate-limit reached or login required", "asked for a login"),
        ("This video is private", "is private"),
    ],
)
def test_yt_dlp_failures_become_readable(fake_ydl, message, expected):
    fake_ydl.raised = Exception(message)

    with pytest.raises(ValidationError, match=expected):
        social_video_service.probe(INSTAGRAM, "https://www.instagram.com/reel/a/")


def test_titles_fall_back_per_platform():
    assert social_video_service.safe_title(INSTAGRAM, "") == "instagram-reel"
    assert social_video_service.safe_title(PINTEREST, "../My Pin!") == "My_Pin"


# --- Processor ---


def test_a_downloaded_video_is_verified_and_described(tmp_path, make_video, monkeypatch):
    output = tmp_path / "out.mp4"
    source = make_video("source.mp4", seconds=1.0, size="360x640")
    monkeypatch.setattr(social_video_service, "download", _fake_download_from(source))

    result = social_video_download_processor.process(
        output, platform="instagram", url="https://www.instagram.com/reel/a/"
    )

    assert result.output_path.is_file()
    assert result.details["Source"] == "Instagram"
    assert result.details["Resolution"] == "360x640"


def test_a_file_that_is_not_a_video_is_deleted(tmp_path, monkeypatch):
    output = tmp_path / "out.mp4"
    junk = tmp_path / "junk.mp4"
    junk.write_bytes(b"not a video at all")
    monkeypatch.setattr(social_video_service, "download", _fake_download_from(junk))

    with pytest.raises(ValidationError, match="did not return a playable video"):
        social_video_download_processor.process(
            output, platform="pinterest", url="https://www.pinterest.com/pin/1/"
        )

    assert not output.exists()


# --- API ---


@pytest.mark.parametrize(
    "path, url",
    [
        ("pinterest-info", "https://www.pinterest.com/pin/1/"),
        ("instagram-reels-info", "https://www.instagram.com/reel/a/"),
    ],
)
def test_info_endpoints_return_the_preview(client, fake_ydl, path, url):
    body = client.post(f"/api/v1/tools/{path}", json={"url": url}).json()

    assert body["title"] == "A Test Reel"
    assert body["height"] == 1280


def test_info_endpoint_refuses_another_host(client, fake_ydl):
    response = client.post(
        "/api/v1/tools/instagram-reels-info", json={"url": "https://evil.test/reel/a"}
    )

    assert response.status_code == 400
    assert "Only Instagram links" in response.json()["detail"]


@pytest.mark.parametrize(
    "path, url",
    [
        ("pinterest-download", "https://www.pinterest.com/pin/1/"),
        ("instagram-reels-download", "https://www.instagram.com/reel/a/"),
    ],
)
def test_download_endpoints_name_the_file_after_the_post(
    client, fake_ydl, make_video, monkeypatch, path, url
):
    source = make_video("source.mp4", seconds=1.0, size="360x640")
    monkeypatch.setattr(social_video_service, "download", _fake_download_from(source))

    body = client.post(f"/api/v1/tools/{path}", json={"url": url}).json()

    assert body["filename"] == "A_Test_Reel.mp4"
    assert body["details"]["Resolution"] == "360x640"


def test_a_pin_it_link_that_loops_is_refused(fake_redirect):
    fake_redirect.locations = {"pin.it/abc": "https://pin.it/abc"}

    with pytest.raises(ValidationError, match="does not lead to a Pinterest video"):
        social_video_service.validate_url(PINTEREST, "https://pin.it/abc")
