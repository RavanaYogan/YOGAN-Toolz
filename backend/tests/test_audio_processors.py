import zipfile
from pathlib import Path

import pytest

from app.processors.audio_cut import audio_cut_processor
from app.processors.audio_fade import audio_fade_processor
from app.processors.audio_merge import audio_merge_processor
from app.processors.audio_speed import audio_speed_processor
from app.processors.audio_split import audio_split_processor
from app.processors.audio_volume import audio_volume_processor
from app.processors.images_audio_to_video import images_audio_to_video_processor
from app.processors.video_add_audio import video_add_audio_processor
from app.processors.video_replace_audio import video_replace_audio_processor
from app.services import audio_service, ffmpeg_service
from app.services.validation_service import ValidationError, validation_service


def _length(path: Path) -> float:
    return validation_service.inspect_audio(path).duration


def test_cut_keeps_only_the_window(make_audio, tmp_path):
    output = tmp_path / "cut.mp3"
    audio_cut_processor.process(
        output, input_path=make_audio(seconds=6.0), output_format="mp3", start=1.0, duration=2.0
    )
    assert _length(output) == pytest.approx(2.0, abs=0.15)


def test_cut_without_length_runs_to_the_end(make_audio, tmp_path):
    output = tmp_path / "cut.wav"
    audio_cut_processor.process(
        output, input_path=make_audio("tone.wav", seconds=5.0), output_format="wav", start=2.0
    )
    assert _length(output) == pytest.approx(3.0, abs=0.1)


def test_cut_past_the_end_is_refused(make_audio, tmp_path):
    with pytest.raises(ValidationError, match="past the end"):
        audio_cut_processor.process(
            tmp_path / "cut.mp3", input_path=make_audio(seconds=2.0), output_format="mp3", start=5.0
        )


def test_split_into_equal_parts(make_audio, tmp_path):
    output = tmp_path / "parts.zip"
    result = audio_split_processor.process(
        output, input_path=make_audio(seconds=6.0), output_format="mp3", mode="parts", parts=3
    )
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
    assert len(names) == 3
    assert names[0].endswith("_part01.mp3")
    assert result.details["Parts"] == 3


def test_split_every_n_seconds_keeps_the_remainder(make_audio, tmp_path):
    output = tmp_path / "parts.zip"
    audio_split_processor.process(
        output,
        input_path=make_audio("tone.wav", seconds=5.0),
        output_format="wav",
        mode="every",
        every_seconds=2.0,
    )
    with zipfile.ZipFile(output) as archive:
        assert len(archive.namelist()) == 3


def test_merge_adds_up_the_lengths(make_audio, tmp_path):
    first = make_audio("one.mp3", seconds=2.0)
    second = make_audio("two.wav", seconds=3.0, frequency=660)
    output = tmp_path / "merged.mp3"
    audio_merge_processor.process(output, input_paths=[first, second], output_format="mp3")
    assert _length(output) == pytest.approx(5.0, abs=0.2)


def test_merge_needs_two_files(make_audio, tmp_path):
    with pytest.raises(ValidationError, match="between 2 and 20"):
        audio_merge_processor.process(
            tmp_path / "merged.mp3", input_paths=[make_audio()], output_format="mp3"
        )


@pytest.mark.parametrize("percent", [50, 200])
def test_volume_changes_keep_the_length(make_audio, tmp_path, percent):
    output = tmp_path / "loud.m4a"
    audio_volume_processor.process(
        output, input_path=make_audio(seconds=2.0), output_format="m4a", percent=percent
    )
    assert _length(output) == pytest.approx(2.0, abs=0.15)


def test_fade_longer_than_the_audio_is_refused(make_audio, tmp_path):
    with pytest.raises(ValidationError, match="longer than the audio"):
        audio_fade_processor.process(
            tmp_path / "faded.mp3",
            input_path=make_audio(seconds=3.0),
            output_format="mp3",
            fade_in=2.0,
            fade_out=2.0,
        )


def test_fade_writes_audio(make_audio, tmp_path):
    output = tmp_path / "faded.m4a"
    audio_fade_processor.process(
        output, input_path=make_audio(seconds=4.0), output_format="m4a", fade_in=1.0, fade_out=1.0
    )
    assert _length(output) == pytest.approx(4.0, abs=0.2)


@pytest.mark.parametrize("factor, expected", [(2.0, 2.0), (0.5, 8.0), (4.0, 1.0)])
def test_speed_changes_the_length(make_audio, tmp_path, factor, expected):
    output = tmp_path / "fast.mp3"
    audio_speed_processor.process(
        output, input_path=make_audio(seconds=4.0), output_format="mp3", factor=factor
    )
    assert _length(output) == pytest.approx(expected, abs=0.2)


def test_same_format_falls_back_to_mp3_for_unwritable_inputs(tmp_path):
    assert audio_service.resolve_format("same", tmp_path / "a.flac") == "mp3"
    assert audio_service.resolve_format("same", tmp_path / "a.WAV") == "wav"


def test_images_and_trimmed_audio_become_a_video(make_image, make_audio, tmp_path):
    images = [make_image("one.jpg", (640, 480)), make_image("two.png", (480, 640))]
    output = tmp_path / "slides.mp4"
    images_audio_to_video_processor.process(
        output, image_paths=images, audio_path=make_audio(seconds=6.0), start=1.0, duration=3.0
    )
    video = validation_service.inspect_video(output)
    assert (video.width, video.height) == (640, 480)
    assert video.duration == pytest.approx(3.0, abs=0.2)
    assert ffmpeg_service.has_audio_stream(output)


def test_replace_audio_matches_the_video_length(make_video, make_audio, tmp_path):
    output = tmp_path / "new.mp4"
    video_replace_audio_processor.process(
        output,
        video_path=make_video("clip.mp4", seconds=3.0, audio=True),
        audio_path=make_audio(seconds=1.0),
    )
    assert validation_service.inspect_video(output).duration == pytest.approx(3.0, abs=0.2)
    assert _length(output) == pytest.approx(3.0, abs=0.2)


def test_add_audio_to_a_silent_video(make_video, make_audio, tmp_path):
    output = tmp_path / "mixed.mp4"
    video_add_audio_processor.process(
        output,
        video_path=make_video("silent.mp4", seconds=2.0),
        audio_path=make_audio(seconds=5.0),
        added_volume=80,
    )
    assert ffmpeg_service.has_audio_stream(output)
    assert _length(output) == pytest.approx(2.0, abs=0.2)


def test_add_audio_mixes_with_existing_sound(make_video, make_audio, tmp_path):
    output = tmp_path / "mixed.mp4"
    video_add_audio_processor.process(
        output,
        video_path=make_video("clip.mp4", seconds=2.0, audio=True),
        audio_path=make_audio(seconds=1.0, frequency=880),
        original_volume=50,
    )
    assert _length(output) == pytest.approx(2.0, abs=0.2)
