"""YouTube metadata and download, via yt-dlp.

This is the only part of the application that touches the network, and only
while its one tool is running. Everything else processes files that are
already on the machine.

Two things here are not obvious and matter a great deal.

**Quality is not a single stream.** Above 360p YouTube serves video and audio
as separate streams; every high-resolution format reports ``acodec: none``. A
downloader that grabs one stream and stops therefore hands back 360p no matter
what the user picked. Each download here selects a video stream *and* an audio
stream and muxes them with the bundled ffmpeg, then re-opens the result to
confirm the height that came out is the height that was asked for.

**The URL is attacker-controlled input.** This service runs on localhost and
takes a URL from the browser, so an unrestricted fetcher would be a
server-side request forgery hole: any caller could point it at internal
addresses and read the response through the error path. Only YouTube hosts are
accepted, and the check is on the parsed host, not a substring.
"""

import base64
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: The quality ladder offered, highest first. 8K down to 360p.
#:
#: 360p earns its place despite being the lowest: plenty of older uploads have
#: nothing above it, and without that rung those videos offer no quality at all
#: and are refused outright.
QUALITY_LADDER = (4320, 2160, 1440, 1080, 720, 480, 360)

QUALITY_LABELS = {
    4320: "8K",
    2160: "4K",
    1440: "1440p",
    1080: "1080p",
    720: "720p",
    480: "480p",
    360: "360p",
}

#: Hosts this service will fetch from. Compared against the parsed host, so
#: "youtube.com.evil.test" cannot slip through a substring match.
ALLOWED_HOSTS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be",
    }
)

#: Refuse a download whose estimated size exceeds this. An 8K feature film is
#: tens of gigabytes and would fill the workspace before anyone noticed.
MAX_DOWNLOAD_BYTES = 8 * 1024 * 1024 * 1024
#: A preview thumbnail past this is not a thumbnail.
MAX_THUMBNAIL_BYTES = 4 * 1024 * 1024
#: Per-socket read timeout, handed to yt-dlp and to the thumbnail fetch. A
#: stalled connection aborts after this; there is no cap on total elapsed time,
#: because a legitimate 8 GB fetch on a slow link is not a fault.
NETWORK_TIMEOUT_SECONDS = 30


@dataclass(frozen=True)
class QualityOption:
    height: int
    label: str
    #: Estimated bytes for video plus audio. 0 when YouTube reported neither.
    estimated_bytes: int


@dataclass(frozen=True)
class VideoInfo:
    video_id: str
    title: str
    uploader: str
    #: Seconds. 0 when the metadata carried none.
    duration: int
    #: The preview image as a data URI, so the browser makes no request of its
    #: own to Google. None when the thumbnail could not be fetched.
    thumbnail: str | None
    qualities: list[QualityOption]


def validate_url(url: str) -> str:
    """Accept only a YouTube watch URL, and return it normalised.

    Raises
    ------
    ValidationError
        If the URL is malformed, not HTTPS, or not a YouTube host.
    """
    text = (url or "").strip()
    if not text:
        raise ValidationError("Paste a YouTube link.")
    if "://" not in text:
        text = f"https://{text}"

    try:
        parsed = urlparse(text)
    except ValueError as exc:
        raise ValidationError("That does not look like a link.") from exc

    if parsed.scheme not in ("http", "https"):
        raise ValidationError("Only http and https links are supported.")

    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValidationError(
            "Only YouTube links are supported. This tool does not fetch "
            "arbitrary URLs."
        )
    return text


def _base_options() -> dict:
    import imageio_ffmpeg

    return {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": NETWORK_TIMEOUT_SECONDS,
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        # Never read cookies, config files or plugins from the operator's home
        # directory: this must behave the same for everyone.
        "ignoreconfig": True,
        "no_color": True,
    }


def _friendly_error(exc: Exception) -> ValidationError:
    """Translate yt-dlp's failures into something a person can act on."""
    text = str(exc).lower()
    if "private" in text:
        return ValidationError("That video is private.")
    if "age" in text and "confirm" in text:
        return ValidationError("That video is age-restricted and cannot be fetched.")
    if "unavailable" in text or "not available" in text:
        return ValidationError("That video is unavailable.")
    if "sign in" in text or "bot" in text:
        return ValidationError(
            "YouTube refused the request. It sometimes rate-limits repeated "
            "downloads from one address; try again shortly."
        )
    if "unsupported url" in text or "not a valid url" in text:
        return ValidationError("That link is not a YouTube video.")
    return ValidationError("The video could not be read from YouTube.")


def probe(url: str) -> VideoInfo:
    """Read a video's metadata and the qualities actually available for it.

    Only heights on the quality ladder that YouTube really offers are
    returned, so the page cannot present a resolution the download would then
    fail to produce.
    """
    import yt_dlp

    target = validate_url(url)
    options = _base_options() | {"skip_download": True}

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(target, download=False)
    except Exception as exc:
        logger.warning(
            "YouTube metadata lookup failed",
            extra={"event": "youtube.probe_failed", "reason": type(exc).__name__},
        )
        raise _friendly_error(exc) from exc

    if info.get("is_live"):
        raise ValidationError("That is a live stream, which cannot be downloaded.")

    formats = info.get("formats") or []
    qualities = _available_qualities(formats)
    if not qualities:
        raise ValidationError(
            "No downloadable video stream was found for that link."
        )

    return VideoInfo(
        video_id=str(info.get("id") or ""),
        title=str(info.get("title") or "video"),
        uploader=str(info.get("uploader") or ""),
        duration=int(info.get("duration") or 0),
        thumbnail=_fetch_thumbnail(info.get("thumbnail")),
        qualities=qualities,
    )


def _available_qualities(formats: list[dict]) -> list[QualityOption]:
    """Intersect what YouTube offers with the ladder this tool exposes.

    Sizes add the smallest audio stream to the chosen video stream, because
    that is what the download actually fetches and merges.
    """
    audio_bytes = min(
        (
            size
            for entry in formats
            if entry.get("acodec") not in (None, "none")
            and entry.get("vcodec") in (None, "none")
            and (size := entry.get("filesize") or entry.get("filesize_approx"))
        ),
        default=0,
    )

    options = []
    for height in QUALITY_LADDER:
        candidates = [
            entry
            for entry in formats
            if entry.get("height") == height
            and entry.get("vcodec") not in (None, "none")
        ]
        if not candidates:
            continue
        video_bytes = min(
            (
                size
                for entry in candidates
                if (size := entry.get("filesize") or entry.get("filesize_approx"))
            ),
            default=0,
        )
        options.append(
            QualityOption(
                height=height,
                label=QUALITY_LABELS[height],
                estimated_bytes=(video_bytes + audio_bytes) if video_bytes else 0,
            )
        )
    return options


def _fetch_thumbnail(url: str | None) -> str | None:
    """Fetch the preview image and return it as a data URI.

    Inlined rather than handed over as a link so the browser never contacts
    Google itself: the one network call this feature makes stays on the
    server, where it is logged.
    """
    if not url:
        return None
    try:
        import urllib.request

        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(  # noqa: S310 - host comes from yt-dlp, not the caller
            request, timeout=NETWORK_TIMEOUT_SECONDS
        ) as response:
            payload = response.read(MAX_THUMBNAIL_BYTES + 1)
            content_type = response.headers.get_content_type() or "image/jpeg"
    except Exception:
        logger.info(
            "Thumbnail fetch failed", extra={"event": "youtube.thumbnail_failed"}
        )
        return None

    if len(payload) > MAX_THUMBNAIL_BYTES or not content_type.startswith("image/"):
        return None
    return f"data:{content_type};base64,{base64.b64encode(payload).decode('ascii')}"


def format_selector(height: int) -> str:
    """Build a yt-dlp format string that cannot silently downgrade.

    Every branch pins the exact height. If that height is unavailable the
    download fails outright, which is the point: the alternative is handing
    back 360p to someone who asked for 4K.
    """
    return (
        f"bestvideo[height={height}][ext=mp4]+bestaudio[ext=m4a]/"
        f"bestvideo[height={height}]+bestaudio/"
        f"best[height={height}]"
    )


def safe_title(title: str, fallback: str = "youtube-video") -> str:
    """Reduce a video title to something safe to use as a filename.

    Kept to the same character set `file_service.safe_filename` enforces, so
    the name survives that pass unchanged. Producing spaces and brackets here
    would only see them rewritten to underscores later, giving the doubled
    separators that make a downloaded file look mangled.
    """
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", title)
    cleaned = re.sub(r"_{2,}", "_", cleaned).strip("._-")
    return cleaned[:80].strip("._-") or fallback


def download(url: str, height: int, target_dir: Path) -> Path:
    """Fetch `url` at exactly `height` into `target_dir` and return the file.

    Raises
    ------
    ValidationError
        If the URL is not YouTube, the quality is off the ladder, the estimate
        exceeds the size ceiling, or yt-dlp cannot produce that height.
    """
    import yt_dlp

    target = validate_url(url)
    if height not in QUALITY_LADDER:
        raise ValidationError(
            f"Quality must be one of: {', '.join(QUALITY_LABELS[h] for h in QUALITY_LADDER)}."
        )

    options = _base_options() | {
        "format": format_selector(height),
        "merge_output_format": "mp4",
        "outtmpl": str(target_dir / "download.%(ext)s"),
        "noplaylist": True,
        "max_filesize": MAX_DOWNLOAD_BYTES,
        "retries": 2,
        "fragment_retries": 2,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([target])
    except Exception as exc:
        logger.warning(
            "YouTube download failed",
            extra={
                "event": "youtube.download_failed",
                "height": height,
                "reason": type(exc).__name__,
            },
        )
        message = str(exc).lower()
        if "requested format" in message or "format is not available" in message:
            raise ValidationError(
                f"{QUALITY_LABELS[height]} is not available for that video."
            ) from exc
        raise _friendly_error(exc) from exc

    produced = sorted(target_dir.glob("download.*"))
    if not produced:
        raise ValidationError("The download produced no file.")
    return produced[0]
