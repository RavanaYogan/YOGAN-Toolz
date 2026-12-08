"""Endpoints for the media tools."""

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.processors.social_video_download import (
    instagram_post_download_processor,
    social_video_download_processor,
)
from app.processors.video_compress import video_compress_processor
from app.processors.video_convert import video_convert_processor
from app.processors.video_crop import video_crop_processor
from app.processors.video_extract_audio import video_extract_audio_processor
from app.processors.video_merge import video_merge_processor
from app.processors.video_reverse import video_reverse_processor
from app.processors.video_rotate import video_rotate_processor
from app.processors.video_speed import video_speed_processor
from app.processors.video_to_gif import video_to_gif_processor
from app.processors.video_trim import video_trim_processor
from app.processors.youtube_download import youtube_download_processor
from app.schemas.common import ProcessResponse
from app.schemas.media import (
    CompressVideoRequest,
    ConvertVideoRequest,
    CropVideoRequest,
    ExtractAudioRequest,
    InstagramPostInfoResponse,
    InstagramPostItem,
    MergeVideoRequest,
    ReverseVideoRequest,
    RotateVideoRequest,
    SocialVideoDownloadRequest,
    SocialVideoInfoRequest,
    SocialVideoInfoResponse,
    SpeedVideoRequest,
    TrimVideoRequest,
    VideoToGifRequest,
    YouTubeDownloadRequest,
    YouTubeInfoRequest,
    YouTubeInfoResponse,
    YouTubeQuality,
)
from app.services import social_video_service, youtube_service
from app.services.file_service import file_service
from app.services.tool_service import resolve_inputs, run_tool
from app.services.validation_service import ValidationError

router = APIRouter(prefix="/tools", tags=["tools"])


def _require_downloads() -> None:
    """Hosted deployments switch the networked download tools off entirely."""
    if not settings.enable_youtube:
        raise HTTPException(status_code=404, detail="Not found")


def _get_video(file_id: str):
    stored = file_service.get_upload(file_id)
    if stored.kind != "video":
        raise ValidationError(f"'{stored.filename}' was not uploaded as a video.")
    return stored


@router.post("/video-to-gif", response_model=ProcessResponse)
def video_to_gif(request: VideoToGifRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_to_gif_processor,
        f"{stored.path.stem}.gif",
        input_path=stored.path,
        start=request.start,
        duration=request.duration,
        fps=request.fps,
        width=request.width,
        max_colors=request.max_colors,
        dither=request.dither,
        loop=request.loop,
        reverse=request.reverse,
        boomerang=request.boomerang,
    )


@router.post("/trim-video", response_model=ProcessResponse)
def trim_video(request: TrimVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_trim_processor,
        f"{stored.path.stem}_trimmed.mp4",
        input_path=stored.path,
        start=request.start,
        duration=request.duration,
    )


@router.post("/compress-video", response_model=ProcessResponse)
def compress_video(request: CompressVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_compress_processor,
        f"{stored.path.stem}_compressed.mp4",
        input_path=stored.path,
        crf=request.crf,
        max_width=request.max_width,
    )


@router.post("/convert-video", response_model=ProcessResponse)
def convert_video(request: ConvertVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_convert_processor,
        f"{stored.path.stem}.{request.format}",
        input_path=stored.path,
        format=request.format,
    )


@router.post("/extract-audio", response_model=ProcessResponse)
def extract_audio(request: ExtractAudioRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_extract_audio_processor,
        f"{stored.path.stem}.{request.format}",
        input_path=stored.path,
        format=request.format,
    )


@router.post("/merge-video", response_model=ProcessResponse)
def merge_video(request: MergeVideoRequest) -> ProcessResponse:
    inputs = resolve_inputs(request.file_ids, kind="video")

    return run_tool(video_merge_processor, "merged.mp4", input_paths=inputs)


@router.post("/rotate-video", response_model=ProcessResponse)
def rotate_video(request: RotateVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_rotate_processor,
        f"{stored.path.stem}_rotated.mp4",
        input_path=stored.path,
        angle=request.angle,
    )


@router.post("/crop-video", response_model=ProcessResponse)
def crop_video(request: CropVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_crop_processor,
        f"{stored.path.stem}_cropped.mp4",
        input_path=stored.path,
        x=request.x,
        y=request.y,
        width=request.width,
        height=request.height,
    )


@router.post("/reverse-video", response_model=ProcessResponse)
def reverse_video(request: ReverseVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_reverse_processor,
        f"{stored.path.stem}_reversed.mp4",
        input_path=stored.path,
    )


@router.post("/speed-video", response_model=ProcessResponse)
def speed_video(request: SpeedVideoRequest) -> ProcessResponse:
    stored = _get_video(request.file_id)

    return run_tool(
        video_speed_processor,
        f"{stored.path.stem}_speed.mp4",
        input_path=stored.path,
        factor=request.factor,
    )


@router.post("/youtube-info", response_model=YouTubeInfoResponse)
def youtube_info(request: YouTubeInfoRequest) -> YouTubeInfoResponse:
    """Read a video's details and the qualities it actually offers.

    Separate from the download so the page can show a preview and a quality
    list without committing anyone to fetching gigabytes.
    """
    _require_downloads()
    info = youtube_service.probe(request.url)

    return YouTubeInfoResponse(
        video_id=info.video_id,
        title=info.title,
        uploader=info.uploader,
        duration=info.duration,
        thumbnail=info.thumbnail,
        qualities=[
            YouTubeQuality(
                height=option.height,
                label=option.label,
                estimated_bytes=option.estimated_bytes,
            )
            for option in info.qualities
        ],
    )


@router.post("/youtube-download", response_model=ProcessResponse)
def youtube_download(request: YouTubeDownloadRequest) -> ProcessResponse:
    _require_downloads()
    # Named from the video's own title so the saved file is recognisable,
    # rather than from an opaque id.
    info = youtube_service.probe(request.url)
    label = youtube_service.QUALITY_LABELS[request.height]
    filename = f"{youtube_service.safe_title(info.title)}-{label}.mp4"

    return run_tool(
        youtube_download_processor,
        filename,
        url=request.url,
        height=request.height,
    )


def _social_info(platform_key: str, url: str) -> SocialVideoInfoResponse:
    _require_downloads()
    info = social_video_service.probe(social_video_service.PLATFORMS[platform_key], url)
    return SocialVideoInfoResponse(
        title=info.title,
        uploader=info.uploader,
        duration=info.duration,
        thumbnail=info.thumbnail,
        height=info.height,
        kind=info.kind,
        width=info.width,
    )


def _social_download(platform_key: str, url: str) -> ProcessResponse:
    _require_downloads()
    platform = social_video_service.PLATFORMS[platform_key]
    info = social_video_service.probe(platform, url)
    suffix = ".jpg" if info.kind == "image" else ".mp4"
    filename = f"{social_video_service.safe_title(platform, info.title)}{suffix}"
    return run_tool(
        social_video_download_processor,
        filename,
        platform=platform_key,
        url=url,
    )


@router.post("/pinterest-info", response_model=SocialVideoInfoResponse)
def pinterest_info(request: SocialVideoInfoRequest) -> SocialVideoInfoResponse:
    return _social_info("pinterest", request.url)


@router.post("/pinterest-download", response_model=ProcessResponse)
def pinterest_download(request: SocialVideoDownloadRequest) -> ProcessResponse:
    return _social_download("pinterest", request.url)


@router.post("/instagram-reels-info", response_model=SocialVideoInfoResponse)
def instagram_reels_info(request: SocialVideoInfoRequest) -> SocialVideoInfoResponse:
    return _social_info("instagram", request.url)


@router.post("/instagram-reels-download", response_model=ProcessResponse)
def instagram_reels_download(request: SocialVideoDownloadRequest) -> ProcessResponse:
    return _social_download("instagram", request.url)


@router.post("/instagram-post-info", response_model=InstagramPostInfoResponse)
def instagram_post_info(request: SocialVideoInfoRequest) -> InstagramPostInfoResponse:
    """List the photos and videos in a post before anything is saved."""
    _require_downloads()
    info = social_video_service.probe_post(request.url)
    return InstagramPostInfoResponse(
        title=info.title,
        uploader=info.uploader,
        thumbnail=info.thumbnail,
        items=[
            InstagramPostItem(kind=item.kind, width=item.width, height=item.height)
            for item in info.items
        ],
    )


@router.post("/instagram-post-download", response_model=ProcessResponse)
def instagram_post_download(request: SocialVideoDownloadRequest) -> ProcessResponse:
    _require_downloads()
    info = social_video_service.probe_post(request.url)
    stem = social_video_service.safe_title(social_video_service.INSTAGRAM, info.title)
    if len(info.items) > 1:
        suffix = ".zip"
    else:
        suffix = ".mp4" if info.items[0].kind == "video" else ".jpg"
    return run_tool(instagram_post_download_processor, f"{stem}{suffix}", url=request.url)
