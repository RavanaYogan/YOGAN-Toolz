from typing import Literal

from pydantic import BaseModel, Field

from app.processors.audio_fade import MAX_FADE_SECONDS
from app.processors.audio_merge import MAX_FILES, MIN_FILES
from app.processors.audio_speed import FACTOR_RANGE
from app.processors.audio_split import PARTS_RANGE
from app.processors.audio_volume import PERCENT_RANGE
from app.processors.images_audio_to_video import MAX_IMAGES, MIN_IMAGES
from app.processors.video_add_audio import PERCENT_RANGE as MIX_PERCENT_RANGE

#: "same" keeps the upload's own format when it can be written, else MP3.
AudioFormat = Literal["same", "mp3", "wav", "m4a", "aac"]


class CutAudioRequest(BaseModel):
    file_id: str
    start: float = Field(default=0.0, ge=0)
    #: Clip length in seconds. None keeps everything after `start`.
    duration: float | None = Field(default=None, gt=0)
    format: AudioFormat = "same"


class SplitAudioRequest(BaseModel):
    file_id: str
    mode: Literal["parts", "every"] = "parts"
    parts: int = Field(default=2, ge=PARTS_RANGE[0], le=PARTS_RANGE[1])
    every_seconds: float = Field(default=60.0, ge=1)
    format: AudioFormat = "same"


class MergeAudioRequest(BaseModel):
    """File order in `file_ids` is the merge order."""

    file_ids: list[str] = Field(min_length=MIN_FILES, max_length=MAX_FILES)
    format: Literal["mp3", "wav", "m4a", "aac"] = "mp3"


class AudioVolumeRequest(BaseModel):
    file_id: str
    percent: int = Field(default=150, ge=PERCENT_RANGE[0], le=PERCENT_RANGE[1])
    format: AudioFormat = "same"


class FadeAudioRequest(BaseModel):
    file_id: str
    fade_in: float = Field(default=2.0, ge=0, le=MAX_FADE_SECONDS)
    fade_out: float = Field(default=2.0, ge=0, le=MAX_FADE_SECONDS)
    format: AudioFormat = "same"


class AudioSpeedRequest(BaseModel):
    file_id: str
    factor: float = Field(default=1.5, ge=FACTOR_RANGE[0], le=FACTOR_RANGE[1])
    format: AudioFormat = "same"


class ImagesToVideoRequest(BaseModel):
    """Image order in `image_ids` is the slideshow order."""

    image_ids: list[str] = Field(min_length=MIN_IMAGES, max_length=MAX_IMAGES)
    audio_id: str
    start: float = Field(default=0.0, ge=0)
    #: Audio length to use in seconds. None runs to the end of the audio.
    duration: float | None = Field(default=None, gt=0)


class ReplaceVideoAudioRequest(BaseModel):
    video_id: str
    audio_id: str
    audio_start: float = Field(default=0.0, ge=0)


class AddAudioToVideoRequest(BaseModel):
    video_id: str
    audio_id: str
    audio_start: float = Field(default=0.0, ge=0)
    original_volume: int = Field(default=100, ge=MIX_PERCENT_RANGE[0], le=MIX_PERCENT_RANGE[1])
    added_volume: int = Field(default=100, ge=MIX_PERCENT_RANGE[0], le=MIX_PERCENT_RANGE[1])
