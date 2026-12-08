from typing import Literal

from pydantic import BaseModel, Field

from app.processors.video_compress import CRF_RANGE, WIDTH_RANGE
from app.processors.video_merge import MAX_FILES, MIN_FILES
from app.processors.video_speed import FACTOR_RANGE


class VideoToGifRequest(BaseModel):
    file_id: str
    #: Seconds into the video where the GIF starts.
    start: float = Field(default=0.0, ge=0)
    #: Clip length in seconds. None takes everything after `start`.
    duration: float | None = Field(default=None, gt=0, le=60)
    fps: int = Field(default=15, ge=1, le=50)
    #: Output width in pixels. Height follows the source aspect ratio.
    width: int = Field(default=480, ge=16, le=1920)
    max_colors: int = Field(default=256, ge=2, le=256)
    dither: Literal["sierra2_4a", "bayer", "none"] = "sierra2_4a"
    loop: bool = True
    reverse: bool = False
    #: Play forward then backward, for a seamless back-and-forth loop.
    boomerang: bool = False


class TrimVideoRequest(BaseModel):
    file_id: str
    start: float = Field(default=0.0, ge=0)
    #: Clip length in seconds. None keeps everything after `start`.
    duration: float | None = Field(default=None, gt=0)


class CompressVideoRequest(BaseModel):
    file_id: str
    #: Lower is higher quality and a bigger file.
    crf: int = Field(default=28, ge=CRF_RANGE[0], le=CRF_RANGE[1])
    #: Downscale to at most this width. None keeps the source resolution.
    max_width: int | None = Field(default=None, ge=WIDTH_RANGE[0], le=WIDTH_RANGE[1])


class ConvertVideoRequest(BaseModel):
    file_id: str
    format: Literal["mp4", "mov", "mkv", "webm", "avi"] = "mp4"


class ExtractAudioRequest(BaseModel):
    file_id: str
    format: Literal["mp3", "wav", "aac", "m4a"] = "mp3"


class MergeVideoRequest(BaseModel):
    """File order in `file_ids` is the merge order."""

    file_ids: list[str] = Field(min_length=MIN_FILES, max_length=MAX_FILES)


class RotateVideoRequest(BaseModel):
    file_id: str
    angle: Literal[90, 180, 270] = 90


class CropVideoRequest(BaseModel):
    file_id: str
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class ReverseVideoRequest(BaseModel):
    file_id: str


class SpeedVideoRequest(BaseModel):
    file_id: str
    factor: float = Field(default=1.0, ge=FACTOR_RANGE[0], le=FACTOR_RANGE[1])


class YouTubeInfoRequest(BaseModel):
    #: A YouTube watch link. Other hosts are refused by the service.
    url: str = Field(min_length=1, max_length=2048)


class YouTubeQuality(BaseModel):
    height: int
    label: str
    #: Estimated bytes for the merged video and audio. 0 when unknown.
    estimated_bytes: int


class YouTubeInfoResponse(BaseModel):
    video_id: str
    title: str
    uploader: str
    duration: int
    #: The preview image inlined as a data URI, so the browser never has to
    #: request anything from Google itself.
    thumbnail: str | None = None
    qualities: list[YouTubeQuality]


class YouTubeDownloadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    height: Literal[4320, 2160, 1440, 1080, 720, 480, 360]


class SocialVideoInfoRequest(BaseModel):
    #: A Pinterest pin or Instagram Reel link. Other hosts are refused.
    url: str = Field(min_length=1, max_length=2048)


class SocialVideoInfoResponse(BaseModel):
    title: str
    uploader: str
    duration: int
    #: The preview image inlined as a data URI, so the browser never has to
    #: request anything from the platform itself.
    thumbnail: str | None = None
    #: Height of the best rendition on offer, or of the photo. 0 when unknown.
    height: int
    #: "video", or "image" for a Pinterest photo pin.
    kind: str = "video"
    #: Width of the best rendition or of the photo. 0 when unknown.
    width: int = 0


class SocialVideoDownloadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class InstagramPostItem(BaseModel):
    #: "video" or "image".
    kind: str
    width: int
    height: int


class InstagramPostInfoResponse(BaseModel):
    title: str
    uploader: str
    thumbnail: str | None = None
    items: list[InstagramPostItem]
