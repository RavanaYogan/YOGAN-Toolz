"""Endpoints for the media tools."""

from fastapi import APIRouter

from app.processors.video_to_gif import video_to_gif_processor
from app.schemas.common import ProcessResponse
from app.schemas.media import VideoToGifRequest
from app.services.file_service import file_service
from app.services.tool_service import run_tool
from app.services.validation_service import ValidationError

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/video-to-gif", response_model=ProcessResponse)
def video_to_gif(request: VideoToGifRequest) -> ProcessResponse:
    stored = file_service.get_upload(request.file_id)
    if stored.kind != "video":
        raise ValidationError(f"'{stored.filename}' was not uploaded as a video.")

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
