"""YouTube download. Library: yt-dlp for retrieval, the bundled ffmpeg to mux.

The tool's promise is that the quality you pick is the quality you get. That
takes two guarantees, not one.

The format selector pins an exact height, so yt-dlp fails rather than
substituting a lower stream. Then the produced file is re-opened and its real
height compared against what was asked for, because a format label is a claim
about a stream and this application does not report success on claims. A file
that decodes at the wrong height is deleted rather than handed over.
"""

import logging
import shutil
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.services import youtube_service
from app.services.validation_service import ValidationError, validation_service

logger = logging.getLogger(__name__)

#: Interlaced and anamorphic sources land a line or two off the nominal
#: height. Anything further away is a different quality, not a rounding.
HEIGHT_TOLERANCE = 8


def _format_bytes(count: int) -> str:
    if count >= 1024 * 1024 * 1024:
        return f"{count / (1024 * 1024 * 1024):.2f} GB"
    if count >= 1024 * 1024:
        return f"{count / (1024 * 1024):.1f} MB"
    return f"{max(count // 1024, 1)} KB"


class YouTubeDownloadProcessor(PDFProcessor):
    name = "youtube_download"

    def _run(
        self,
        output_path: Path,
        *,
        url: str,
        height: int,
    ) -> Outcome:
        # yt-dlp names the file itself, so it downloads beside the reserved
        # output and is moved onto it once there is something to move.
        work_dir = output_path.parent
        produced = youtube_service.download(url, height, work_dir)
        if produced != output_path:
            shutil.move(str(produced), str(output_path))

        info = validation_service.inspect_video(output_path)
        self._verify_height(output_path, info.height, height)

        return Outcome(
            details={
                "Quality": youtube_service.QUALITY_LABELS[height],
                "Resolution": f"{info.width}x{info.height}",
                "Duration": f"{info.duration:.0f}s" if info.duration else "unknown",
                "Size": _format_bytes(output_path.stat().st_size),
            }
        )

    def _verify_height(
        self, output_path: Path, delivered: int, requested: int
    ) -> None:
        """Refuse a file that is not the quality the user asked for."""
        if abs(delivered - requested) <= HEIGHT_TOLERANCE:
            return

        output_path.unlink(missing_ok=True)
        logger.error(
            "Downloaded quality did not match the request",
            extra={
                "event": "youtube.quality_mismatch",
                "requested_height": requested,
                "delivered_height": delivered,
            },
        )
        raise ValidationError(
            f"YouTube returned a {delivered}p stream for a "
            f"{youtube_service.QUALITY_LABELS[requested]} request. Nothing was "
            "saved. Pick a quality the video actually offers."
        )


youtube_download_processor = YouTubeDownloadProcessor()
