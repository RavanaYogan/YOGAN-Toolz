"""Pinterest and Instagram Reels download. Library: yt-dlp, the bundled ffmpeg to mux.

The produced file is re-opened before it is handed over, so a page that
yielded only audio, a still image or a truncated stream fails here instead of
arriving as a broken download.
"""

import shutil
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.processors.youtube_download import _format_bytes
from app.services import social_video_service
from app.services.validation_service import ValidationError, validation_service


class SocialVideoDownloadProcessor(PDFProcessor):
    name = "social_video_download"

    def _run(self, output_path: Path, *, platform: str, url: str) -> Outcome:
        source = social_video_service.PLATFORMS[platform]
        # yt-dlp names the file itself, so it downloads beside the reserved
        # output and is moved onto it once there is something to move.
        produced = social_video_service.download(source, url, output_path.parent)
        if produced != output_path:
            shutil.move(str(produced), str(output_path))

        try:
            info = validation_service.inspect_video(output_path)
        except ValidationError:
            output_path.unlink(missing_ok=True)
            raise ValidationError(
                f"{source.label} did not return a playable video. Nothing was saved."
            ) from None

        return Outcome(
            details={
                "Source": source.label,
                "Resolution": f"{info.width}x{info.height}",
                "Duration": f"{info.duration:.0f}s" if info.duration else "unknown",
                "Size": _format_bytes(output_path.stat().st_size),
            }
        )


social_video_download_processor = SocialVideoDownloadProcessor()
