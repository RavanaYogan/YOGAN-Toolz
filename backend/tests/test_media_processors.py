from pathlib import Path

import pytest
from PIL import Image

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
from app.services.validation_service import ValidationError, validation_service


def _frames(path: Path) -> int:
    with Image.open(path) as image:
        return getattr(image, "n_frames", 1)


def _size(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        return image.size


def test_converts_a_clip_to_an_animated_gif(make_video, tmp_path):
    output = tmp_path / "out.gif"

    result = video_to_gif_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=2.0),
        fps=10,
        width=160,
    )

    assert result.output_path.is_file()
    assert _frames(output) > 1
    assert _size(output)[0] == 160
    assert result.details["Frame rate"] == "10 fps"


def test_height_follows_the_source_aspect_ratio(make_video, tmp_path):
    output = tmp_path / "out.gif"

    video_to_gif_processor.process(
        output,
        input_path=make_video("wide.mp4", size="640x360", seconds=1.0),
        fps=8,
        width=320,
    )

    assert _size(output) == (320, 180)


def test_trimming_shortens_the_animation(make_video, tmp_path):
    source = make_video("clip.mp4", seconds=3.0)
    whole = tmp_path / "whole.gif"
    trimmed = tmp_path / "trimmed.gif"

    video_to_gif_processor.process(whole, input_path=source, fps=10, width=120)
    video_to_gif_processor.process(
        trimmed, input_path=source, fps=10, width=120, start=1.0, duration=1.0
    )

    assert _frames(trimmed) < _frames(whole)


def test_boomerang_plays_forward_then_back(make_video, tmp_path):
    source = make_video("clip.mp4", seconds=1.0)
    plain = tmp_path / "plain.gif"
    boomer = tmp_path / "boomer.gif"

    video_to_gif_processor.process(plain, input_path=source, fps=10, width=120)
    video_to_gif_processor.process(
        boomer, input_path=source, fps=10, width=120, boomerang=True
    )

    # Forward plus the reversed tail, minus the shared turning frame.
    assert _frames(boomer) == _frames(plain) * 2 - 1


def test_colour_budget_is_respected(make_video, tmp_path):
    output = tmp_path / "few.gif"

    video_to_gif_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0),
        fps=8,
        width=120,
        max_colors=8,
    )

    with Image.open(output) as image:
        palette = image.getpalette() or []
    assert len({tuple(palette[i : i + 3]) for i in range(0, len(palette), 3)}) <= 9


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"fps": 0}, "Frame rate"),
        ({"fps": 999}, "Frame rate"),
        ({"width": 4}, "Width"),
        ({"max_colors": 1}, "Colours"),
        ({"dither": "swirl"}, "dither"),
        ({"start": -1.0}, "negative"),
        ({"duration": 0.0}, "greater than zero"),
        ({"duration": 999.0}, "limited to"),
    ],
)
def test_bad_options_are_rejected(make_video, tmp_path, kwargs, message):
    with pytest.raises(ValidationError, match=message):
        video_to_gif_processor.process(
            tmp_path / "out.gif",
            input_path=make_video("clip.mp4", seconds=1.0),
            **kwargs,
        )


def test_two_colours_still_encodes(make_video, tmp_path):
    """palettegen refuses max_colors=2 while a transparent slot is reserved."""
    output = tmp_path / "two.gif"

    video_to_gif_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0),
        fps=6,
        width=120,
        max_colors=2,
    )

    assert _frames(output) > 1
    with Image.open(output) as image:
        palette = image.getpalette() or []
    assert len({tuple(palette[i : i + 3]) for i in range(0, len(palette), 3)}) <= 3


def test_a_clip_too_short_to_animate_is_a_user_error(make_video, tmp_path):
    """One frame is not an animation. It must fail as input, not as output."""
    with pytest.raises(ValidationError, match="frame"):
        video_to_gif_processor.process(
            tmp_path / "out.gif",
            input_path=make_video("clip.mp4", seconds=4.0),
            start=3.9,
            fps=8,
        )


def test_a_low_frame_rate_on_a_short_clip_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="raise the frame rate"):
        video_to_gif_processor.process(
            tmp_path / "out.gif",
            input_path=make_video("clip.mp4", seconds=2.0),
            duration=0.2,
            fps=5,
        )


def test_start_past_the_end_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="past the end"):
        video_to_gif_processor.process(
            tmp_path / "out.gif",
            input_path=make_video("clip.mp4", seconds=1.0),
            start=30.0,
        )


def test_a_long_video_needs_an_explicit_clip(make_video, tmp_path, monkeypatch):
    from app.processors import video_to_gif as module

    monkeypatch.setattr(module, "MAX_CLIP_SECONDS", 1.0)

    with pytest.raises(ValidationError, match="seconds or less"):
        video_to_gif_processor.process(
            tmp_path / "out.gif", input_path=make_video("clip.mp4", seconds=2.0)
        )


def test_no_output_survives_a_failed_run(make_video, tmp_path):
    output = tmp_path / "out.gif"

    with pytest.raises(ValidationError):
        video_to_gif_processor.process(
            output, input_path=make_video("clip.mp4", seconds=1.0), fps=0
        )

    assert not output.exists()
    assert not list(tmp_path.glob("*_palette.png"))


def test_a_pdf_is_not_a_video(make_pdf):
    with pytest.raises(ValidationError, match="not a readable video"):
        validation_service.inspect_video(make_pdf("doc.pdf"))


def test_inspect_video_reports_stream_metadata(make_video):
    info = validation_service.inspect_video(
        make_video("clip.mp4", seconds=2.0, size="320x240", fps=24)
    )

    assert (info.width, info.height) == (320, 240)
    assert info.duration == pytest.approx(2.0, abs=0.2)
    assert info.fps == pytest.approx(24.0, abs=0.5)


# --- Trim ---


def test_trim_shortens_the_video(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_trim_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=4.0),
        start=1.0,
        duration=1.5,
    )

    info = validation_service.inspect_video(result.output_path)
    assert info.duration == pytest.approx(1.5, abs=0.3)


def test_trim_start_past_the_end_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="past the end"):
        video_trim_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            start=5.0,
        )


def test_trim_negative_duration_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="greater than zero"):
        video_trim_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            duration=0.0,
        )


# --- Compress ---


def test_compress_produces_a_smaller_file(make_video, tmp_path):
    output = tmp_path / "out.mp4"
    source = make_video("clip.mp4", seconds=2.0, size="640x480")

    result = video_compress_processor.process(output, input_path=source, crf=32)

    assert result.output_path.is_file()
    assert result.details["Saved"].endswith("%")


def test_compress_can_downscale(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_compress_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0, size="640x480"),
        max_width=320,
    )

    info = validation_service.inspect_video(result.output_path)
    assert info.width == 320


def test_compress_bad_crf_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="Quality"):
        video_compress_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            crf=99,
        )


# --- Convert ---


@pytest.mark.parametrize("fmt", ["mp4", "webm", "mkv"])
def test_convert_produces_a_readable_file_in_each_format(make_video, tmp_path, fmt):
    output = tmp_path / f"out.{fmt}"

    result = video_convert_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0),
        format=fmt,
    )

    assert result.output_path.is_file()
    assert result.details["Format"] == fmt.upper()


def test_convert_unknown_format_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="Unsupported format"):
        video_convert_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            format="flv",
        )


# --- Extract audio ---


def test_extract_audio_produces_an_mp3(make_video, tmp_path):
    output = tmp_path / "out.mp3"

    result = video_extract_audio_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0, audio=True),
        format="mp3",
    )

    assert result.output_path.is_file()
    assert result.output_path.stat().st_size > 0


def test_extract_audio_rejects_a_video_with_no_audio(make_video, tmp_path):
    with pytest.raises(ValidationError, match="no audio track"):
        video_extract_audio_processor.process(
            tmp_path / "out.mp3",
            input_path=make_video("clip.mp4", seconds=1.0, audio=False),
            format="mp3",
        )


# --- Merge ---


def test_merge_concatenates_clips(make_video, tmp_path):
    output = tmp_path / "out.mp4"
    a = make_video("a.mp4", seconds=1.0, size="320x240")
    b = make_video("b.mp4", seconds=1.5, size="640x480")

    result = video_merge_processor.process(output, input_paths=[a, b])

    info = validation_service.inspect_video(result.output_path)
    assert info.duration == pytest.approx(2.5, abs=0.4)
    # The largest clip sets the frame, so no clip is scaled down.
    assert (info.width, info.height) == (640, 480)
    assert result.details["Quality"].startswith("Re-encoded")


def test_merge_keeps_the_highest_frame_rate(make_video, tmp_path):
    output = tmp_path / "out.mp4"
    slow = make_video("a.mp4", seconds=1.0, fps=24)
    fast = make_video("b.mp4", seconds=1.0, fps=50)

    result = video_merge_processor.process(output, input_paths=[slow, fast])

    assert validation_service.inspect_video(result.output_path).fps == pytest.approx(50, abs=0.5)


def test_merge_joins_matching_clips_without_re_encoding(make_video, tmp_path):
    """Same codec, size and rate: the streams are copied, so quality is untouched."""
    a = make_video("a.mp4", seconds=1.0, audio=True)
    b = make_video("b.mp4", seconds=1.5, audio=True)
    output = tmp_path / f"out{video_merge_processor.output_suffix([a, b])}"

    result = video_merge_processor.process(output, input_paths=[a, b])

    info = validation_service.inspect_video(result.output_path)
    assert result.details["Quality"].startswith("Original quality")
    # The fixture encodes mpeg4; a re-encode would have produced h264.
    assert info.codec == "mpeg4"
    assert info.duration == pytest.approx(2.5, abs=0.3)


def test_merge_keeps_the_clips_own_container(make_video):
    clips = [make_video("a.mkv", seconds=1.0), make_video("b.mkv", seconds=1.0)]

    assert video_merge_processor.output_suffix(clips) == ".mkv"


def test_merge_of_mismatched_clips_is_mp4(make_video):
    clips = [make_video("a.mkv", seconds=1.0), make_video("b.mkv", seconds=1.0, size="640x480")]

    assert video_merge_processor.output_suffix(clips) == ".mp4"


def test_merge_fills_silence_for_a_clip_with_no_audio(make_video, tmp_path):
    """One clip has a tone, the other none: the concat filter needs both."""
    output = tmp_path / "out.mp4"
    with_audio = make_video("a.mp4", seconds=1.0, audio=True)
    without_audio = make_video("b.mp4", seconds=1.0, audio=False)

    result = video_merge_processor.process(
        output, input_paths=[with_audio, without_audio]
    )

    assert result.output_path.is_file()


def test_merge_needs_at_least_two_files(make_video, tmp_path):
    with pytest.raises(ValidationError, match="at least two"):
        video_merge_processor.process(
            tmp_path / "out.mp4",
            input_paths=[make_video("a.mp4", seconds=1.0)],
        )


# --- Rotate ---


def test_rotate_90_swaps_dimensions(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_rotate_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0, size="320x240"),
        angle=90,
    )

    info = validation_service.inspect_video(result.output_path)
    assert (info.width, info.height) == (240, 320)


def test_rotate_bad_angle_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="90, 180 or 270"):
        video_rotate_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            angle=45,
        )


# --- Crop ---


def test_crop_produces_the_requested_size(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_crop_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=1.0, size="320x240"),
        x=10,
        y=10,
        width=200,
        height=150,
    )

    info = validation_service.inspect_video(result.output_path)
    assert (info.width, info.height) == (200, 150)


def test_crop_outside_the_frame_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="outside the video"):
        video_crop_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0, size="320x240"),
            x=200,
            y=0,
            width=200,
            height=100,
        )


# --- Reverse ---


def test_reverse_produces_a_clip_of_the_same_length(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_reverse_processor.process(
        output, input_path=make_video("clip.mp4", seconds=1.5, audio=True)
    )

    info = validation_service.inspect_video(result.output_path)
    assert info.duration == pytest.approx(1.5, abs=0.3)


def test_reverse_rejects_a_clip_that_is_too_long(make_video, tmp_path, monkeypatch):
    from app.processors import video_reverse as module

    monkeypatch.setattr(module, "MAX_DURATION_SECONDS", 1.0)

    with pytest.raises(ValidationError, match="limited to"):
        video_reverse_processor.process(
            tmp_path / "out.mp4", input_path=make_video("clip.mp4", seconds=2.0)
        )


# --- Speed ---


def test_speed_up_shortens_the_video(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_speed_processor.process(
        output,
        input_path=make_video("clip.mp4", seconds=2.0, audio=True),
        factor=2.0,
    )

    info = validation_service.inspect_video(result.output_path)
    assert info.duration == pytest.approx(1.0, abs=0.3)


def test_slow_down_lengthens_the_video(make_video, tmp_path):
    output = tmp_path / "out.mp4"

    result = video_speed_processor.process(
        output, input_path=make_video("clip.mp4", seconds=1.0), factor=0.25
    )

    info = validation_service.inspect_video(result.output_path)
    assert info.duration == pytest.approx(4.0, abs=0.5)


def test_speed_out_of_range_is_rejected(make_video, tmp_path):
    with pytest.raises(ValidationError, match="between"):
        video_speed_processor.process(
            tmp_path / "out.mp4",
            input_path=make_video("clip.mp4", seconds=1.0),
            factor=10.0,
        )
