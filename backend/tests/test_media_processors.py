from pathlib import Path

import pytest
from PIL import Image

from app.processors.video_to_gif import video_to_gif_processor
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
