from typing import Literal

from pydantic import BaseModel, Field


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
