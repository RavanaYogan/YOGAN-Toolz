"""Pinterest and Instagram Reels metadata and download, via yt-dlp.

Same safety model as `youtube_service`: the URL is attacker-controlled input,
so only each platform's own hosts are accepted, checked on the parsed host. On
top of that, yt-dlp is limited to the one extractor for the platform, so a
redirect or an unexpected page can never fall through to the generic extractor
and fetch an arbitrary address.

There is no quality ladder. Both platforms serve a handful of renditions of a
single upload, so the download takes the best one, joins its video and audio,
and reports the resolution that actually came out.
"""

import http.client
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse

from app.services import youtube_service
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: How many redirects a pin.it share link may take to reach a pin.
MAX_SHORT_LINK_HOPS = 4


@dataclass(frozen=True)
class Platform:
    key: str
    label: str
    #: The only yt-dlp extractor allowed to run, matched on its exact name.
    extractor: str
    #: Full-match pattern for accepted hosts, so "pinterest.com.evil.test"
    #: cannot slip through.
    host_pattern: re.Pattern[str]
    #: Share-link hosts that redirect to the platform. Resolved here, one hop
    #: at a time, and every hop must land back on an accepted host.
    short_hosts: frozenset[str]
    #: A share link is followed until its path contains this.
    resolved_path_marker: str
    example: str
    fallback_title: str


PINTEREST = Platform(
    key="pinterest",
    label="Pinterest",
    extractor="pinterest",
    host_pattern=re.compile(
        r"(?:[a-z0-9-]+\.)?pinterest\.(?:com|co\.uk|ca|de|fr|es|it|jp|com\.au|"
        r"nz|ie|at|ch|pt|dk|se|nl|be|com\.mx|mx|cl|ph|co\.kr|kr|in|co\.in|ru)"
    ),
    short_hosts=frozenset({"pin.it"}),
    resolved_path_marker="/pin/",
    example="https://www.pinterest.com/pin/...",
    fallback_title="pinterest-video",
)

INSTAGRAM = Platform(
    key="instagram",
    label="Instagram",
    extractor="instagram",
    host_pattern=re.compile(r"(?:www\.)?instagram\.com"),
    short_hosts=frozenset(),
    resolved_path_marker="",
    example="https://www.instagram.com/reel/...",
    fallback_title="instagram-reel",
)

PLATFORMS = {platform.key: platform for platform in (PINTEREST, INSTAGRAM)}


@dataclass(frozen=True)
class MediaInfo:
    title: str
    uploader: str
    #: Seconds. 0 when the metadata carried none.
    duration: int
    #: The preview image as a data URI, so the browser makes no request of its
    #: own to the platform. None when the thumbnail could not be fetched.
    thumbnail: str | None
    #: Height of the best rendition on offer. 0 when the platform reported none.
    height: int


def _host_allowed(platform: Platform, host: str) -> bool:
    return bool(platform.host_pattern.fullmatch(host))


def _parse(platform: Platform, url: str):
    text = (url or "").strip()
    if not text:
        raise ValidationError(f"Paste a {platform.label} link.")
    if "://" not in text:
        text = f"https://{text}"
    try:
        parsed = urlparse(text)
    except ValueError as exc:
        raise ValidationError("That does not look like a link.") from exc
    if parsed.scheme not in ("http", "https"):
        raise ValidationError("Only http and https links are supported.")
    return text, parsed


def _resolve_short_link(platform: Platform, url: str) -> str:
    """Follow a share link's redirects by hand, checking every hop's host."""
    current = url
    for _ in range(MAX_SHORT_LINK_HOPS):
        parsed = urlparse(current)
        host = (parsed.hostname or "").lower()
        on_platform = _host_allowed(platform, host)
        if on_platform and platform.resolved_path_marker in parsed.path:
            return current
        if not on_platform and host not in platform.short_hosts:
            break
        if parsed.scheme != "https":
            break
        connection = http.client.HTTPSConnection(
            host, timeout=youtube_service.NETWORK_TIMEOUT_SECONDS
        )
        try:
            connection.request(
                "HEAD", parsed.path or "/", headers={"User-Agent": "Mozilla/5.0"}
            )
            response = connection.getresponse()
            location = response.getheader("Location")
        except (OSError, http.client.HTTPException) as exc:
            raise ValidationError(
                f"That {platform.label} share link could not be opened."
            ) from exc
        finally:
            connection.close()
        if not location:
            break
        current = urljoin(current, location)
    raise ValidationError(
        f"That share link does not lead to a {platform.label} video."
    )


def validate_url(platform: Platform, url: str) -> str:
    """Accept only a link on the platform's own hosts, and return it normalised.

    A share link (pin.it) is resolved to the pin it points at, so yt-dlp only
    ever sees an accepted host.
    """
    text, parsed = _parse(platform, url)
    host = (parsed.hostname or "").lower()
    if _host_allowed(platform, host):
        return text
    if host in platform.short_hosts:
        return _resolve_short_link(platform, text)
    raise ValidationError(
        f"Only {platform.label} links are supported. This tool does not fetch "
        "arbitrary URLs."
    )


def _options(platform: Platform) -> dict:
    return youtube_service._base_options() | {"allowed_extractors": [platform.extractor]}


def _friendly_error(platform: Platform, exc: Exception) -> ValidationError:
    """Translate yt-dlp's failures into something a person can act on."""
    text = str(exc).lower()
    if "no suitable extractor" in text or "unsupported url" in text:
        if platform is INSTAGRAM:
            return ValidationError("That link is not an Instagram Reel or video post.")
        return ValidationError("That link is not a Pinterest pin.")
    if "no video formats" in text or "no video" in text:
        return ValidationError(f"That {platform.label} post has no video.")
    if "private" in text:
        return ValidationError(f"That {platform.label} post is private.")
    if any(marker in text for marker in ("login", "log in", "rate-limit", "rate limit", "cookies")):
        return ValidationError(
            f"{platform.label} asked for a login before serving this video. Only "
            "public posts work, and repeated requests from one address get "
            "blocked for a while; try again later."
        )
    if "not found" in text or "unavailable" in text or "404" in text:
        return ValidationError(f"That {platform.label} post is unavailable.")
    return ValidationError(f"The video could not be read from {platform.label}.")


def probe(platform: Platform, url: str) -> MediaInfo:
    """Read a post's details and confirm it carries a video."""
    import yt_dlp

    target = validate_url(platform, url)
    options = _options(platform) | {"skip_download": True}

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(target, download=False)
    except Exception as exc:
        logger.warning(
            "Social video metadata lookup failed",
            extra={
                "event": "social_video.probe_failed",
                "platform": platform.key,
                "reason": type(exc).__name__,
            },
        )
        raise _friendly_error(platform, exc) from exc

    if info.get("_type") == "playlist":
        entries = [entry for entry in info.get("entries") or [] if entry]
        info = entries[0] if entries else {}

    formats = info.get("formats") or ([info] if info.get("url") else [])
    video_formats = [
        entry
        for entry in formats
        if entry.get("height") or entry.get("vcodec") not in (None, "none")
    ]
    if not video_formats:
        raise ValidationError(f"That {platform.label} post has no video.")

    return MediaInfo(
        title=str(info.get("title") or info.get("description") or platform.fallback_title)[:200],
        uploader=str(info.get("uploader") or info.get("channel") or ""),
        duration=int(info.get("duration") or 0),
        thumbnail=youtube_service._fetch_thumbnail(info.get("thumbnail")),
        height=max((int(entry.get("height") or 0) for entry in video_formats), default=0),
    )


def safe_title(platform: Platform, title: str) -> str:
    """Reduce a post title to something safe to use as a filename."""
    return youtube_service.safe_title(title, fallback=platform.fallback_title)


def download(platform: Platform, url: str, target_dir: Path) -> Path:
    """Fetch the best rendition of `url` into `target_dir` and return the file."""
    import yt_dlp

    target = validate_url(platform, url)
    options = _options(platform) | {
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "outtmpl": str(target_dir / "download.%(ext)s"),
        "noplaylist": True,
        "playlist_items": "1",
        "max_filesize": youtube_service.MAX_DOWNLOAD_BYTES,
        "retries": 2,
        "fragment_retries": 2,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([target])
    except Exception as exc:
        logger.warning(
            "Social video download failed",
            extra={
                "event": "social_video.download_failed",
                "platform": platform.key,
                "reason": type(exc).__name__,
            },
        )
        raise _friendly_error(platform, exc) from exc

    produced = sorted(target_dir.glob("download.*"))
    if not produced:
        raise ValidationError("The download produced no file.")
    return produced[0]
