from pathlib import Path

import pytest
from PIL import Image

from app.processors.image_auto_enhance import image_auto_enhance_processor
from app.processors.image_compress import image_compress_processor, plan_output
from app.processors.image_convert import image_convert_processor
from app.processors.image_crop import image_crop_processor
from app.processors.image_denoise import image_denoise_processor
from app.processors.image_remove_background import image_remove_background_processor
from app.processors.image_remove_watermark import image_remove_watermark_processor
from app.processors.image_resize import image_resize_processor
from app.processors.image_rotate_flip import image_rotate_flip_processor
from app.processors.image_upscale import image_upscale_processor
from app.services.validation_service import ValidationError


def _size(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        return image.size


def _format(path: Path) -> str:
    with Image.open(path) as image:
        return image.format


def _pixel(path: Path, x: int, y: int):
    with Image.open(path) as image:
        return image.convert("RGBA").getpixel((x, y))


# --- Resize ---


def test_resize_fit_preserves_aspect_ratio(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_resize_processor.process(
        output, input_path=make_photo("in.png", size=(400, 200)), width=100
    )

    assert _size(output) == (100, 50)


def test_resize_fit_uses_the_tighter_axis(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_resize_processor.process(
        output,
        input_path=make_photo("in.png", size=(400, 200)),
        width=200,
        height=50,
        mode="fit",
    )

    assert _size(output) == (100, 50)


def test_resize_exact_forces_both_dimensions(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_resize_processor.process(
        output,
        input_path=make_photo("in.png", size=(400, 200)),
        width=120,
        height=120,
        mode="exact",
    )

    assert _size(output) == (120, 120)


def test_resize_exact_needs_both_dimensions(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="both a width and a height"):
        image_resize_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png"),
            width=100,
            mode="exact",
        )


def test_resize_needs_at_least_one_dimension(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="width, a height, or both"):
        image_resize_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png")
        )


def test_a_truncated_image_is_a_validation_error(make_photo, tmp_path):
    complete = make_photo("in.jpg", size=(800, 600), noise=40)
    truncated = tmp_path / "truncated.jpg"
    truncated.write_bytes(complete.read_bytes()[:4000])

    with pytest.raises(ValidationError, match="damaged or incomplete"):
        image_resize_processor.process(
            tmp_path / "out.jpg", input_path=truncated, width=100
        )


def test_resize_refuses_an_output_beyond_the_pixel_budget(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="too large to produce"):
        image_resize_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png", size=(100, 100)),
            width=20000,
            height=20000,
            mode="exact",
        )


# --- Compress ---


def test_compress_shrinks_a_jpeg(make_photo, tmp_path):
    source = make_photo("in.jpg", size=(600, 400), noise=40)
    output = tmp_path / "out.jpg"

    result = image_compress_processor.process(output, input_path=source, quality=30)

    assert output.stat().st_size < source.stat().st_size
    assert result.details["Saved"].endswith("%")


def test_compress_turns_a_png_into_a_jpeg(make_photo, tmp_path):
    """PNG has no quality dial, so compressing one has to re-encode it."""
    pil_format, suffix = plan_output(make_photo("probe.png"))

    assert (pil_format, suffix) == ("JPEG", ".jpg")


def test_compress_keeps_alpha_by_choosing_webp(make_photo, tmp_path):
    pil_format, suffix = plan_output(make_photo("probe.png", alpha=True))

    assert (pil_format, suffix) == ("WEBP", ".webp")


def test_compress_rejects_a_bad_quality(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Quality"):
        image_compress_processor.process(
            tmp_path / "out.jpg", input_path=make_photo("in.jpg"), quality=0
        )


# --- Convert ---


@pytest.mark.parametrize(
    "image_format, expected",
    [("png", "PNG"), ("jpg", "JPEG"), ("webp", "WEBP"), ("bmp", "BMP")],
)
def test_convert_writes_each_format(make_photo, tmp_path, image_format, expected):
    output = tmp_path / f"out.{image_format}"

    image_convert_processor.process(
        output, input_path=make_photo("in.png"), image_format=image_format
    )

    assert _format(output) == expected


def test_convert_flattens_alpha_for_jpeg(make_photo, tmp_path):
    """JPEG has no alpha channel; the transparency must be matted, not fatal."""
    output = tmp_path / "out.jpg"

    image_convert_processor.process(
        output, input_path=make_photo("in.png", alpha=True), image_format="jpg"
    )

    assert _format(output) == "JPEG"


def test_convert_rejects_an_unknown_format(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Unsupported format"):
        image_convert_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), image_format="heic"
        )


# --- Crop ---


def test_crop_produces_the_requested_box(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_crop_processor.process(
        output,
        input_path=make_photo("in.png", size=(240, 180)),
        x=20,
        y=10,
        width=100,
        height=80,
    )

    assert _size(output) == (100, 80)


def test_crop_outside_the_frame_is_rejected(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="outside the image"):
        image_crop_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png", size=(240, 180)),
            x=200,
            y=0,
            width=100,
            height=50,
        )


# --- Rotate and flip ---


def test_rotate_90_swaps_dimensions(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_rotate_flip_processor.process(
        output, input_path=make_photo("in.png", size=(240, 180)), angle=90
    )

    assert _size(output) == (180, 240)


def test_rotate_90_turns_clockwise(make_photo, tmp_path):
    """A clockwise quarter turn sends the top-left corner to the top-right."""
    source = tmp_path / "corner.png"
    image = Image.new("RGB", (10, 10), "white")
    image.putpixel((0, 0), (255, 0, 0))
    image.save(source)
    image.close()

    output = tmp_path / "out.png"
    image_rotate_flip_processor.process(output, input_path=source, angle=90)

    assert _pixel(output, 9, 0)[:3] == (255, 0, 0)


def test_flip_horizontal_mirrors_the_image(make_photo, tmp_path):
    source = tmp_path / "corner.png"
    image = Image.new("RGB", (10, 10), "white")
    image.putpixel((0, 0), (255, 0, 0))
    image.save(source)
    image.close()

    output = tmp_path / "out.png"
    image_rotate_flip_processor.process(output, input_path=source, flip="horizontal")

    assert _pixel(output, 9, 0)[:3] == (255, 0, 0)


def test_rotate_flip_needs_something_to_do(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="rotation, a flip, or both"):
        image_rotate_flip_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), angle=0, flip="none"
        )


def test_rotate_flip_rejects_a_bad_angle(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="0, 90, 180 or 270"):
        image_rotate_flip_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), angle=45
        )


# --- Upscale ---


@pytest.mark.parametrize("scale", [2, 3, 4])
def test_upscale_multiplies_both_dimensions(make_photo, tmp_path, scale):
    output = tmp_path / "out.png"

    image_upscale_processor.process(
        output, input_path=make_photo("in.png", size=(60, 40)), scale=scale
    )

    assert _size(output) == (60 * scale, 40 * scale)


def test_upscale_rejects_an_unsupported_scale(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Scale must be"):
        image_upscale_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), scale=8
        )


def test_upscale_keeps_alpha(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_upscale_processor.process(
        output, input_path=make_photo("in.png", alpha=True), scale=2
    )

    with Image.open(output) as image:
        assert image.mode == "RGBA"


# --- Remove background ---


def test_remove_background_by_colour_cuts_the_backdrop(make_photo, tmp_path):
    """The corner is backdrop and must end transparent; the centre must not."""
    output = tmp_path / "out.png"

    image_remove_background_processor.process(
        output,
        input_path=make_photo("in.png", size=(240, 180), background=(255, 255, 255)),
        method="colour",
        tolerance=40,
    )

    assert _pixel(output, 2, 2)[3] == 0
    assert _pixel(output, 120, 90)[3] == 255


def test_remove_background_auto_keeps_the_subject(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_remove_background_processor.process(
        output,
        input_path=make_photo("in.png", size=(240, 180)),
        method="auto",
    )

    assert _pixel(output, 120, 90)[3] == 255
    assert _pixel(output, 2, 2)[3] == 0


def test_remove_background_auto_segments_large_photos_on_a_smaller_copy(
    make_photo, tmp_path, monkeypatch
):
    import cv2

    from app.processors import image_remove_background

    segmented_sizes = []
    real_grabcut = cv2.grabCut

    def recording_grabcut(image, *args, **kwargs):
        segmented_sizes.append(image.shape[:2])
        return real_grabcut(image, *args, **kwargs)

    monkeypatch.setattr(cv2, "grabCut", recording_grabcut)
    monkeypatch.setattr(image_remove_background, "GRABCUT_MAX_PIXELS", 20_000)
    output = tmp_path / "out.png"

    image_remove_background_processor.process(
        output,
        input_path=make_photo("in.png", size=(480, 360)),
        method="auto",
    )

    height, width = segmented_sizes[0]
    assert height * width <= 20_000
    assert _size(output) == (480, 360)
    assert _pixel(output, 240, 180)[3] == 255
    assert _pixel(output, 3, 3)[3] == 0


def test_remove_background_accepts_an_explicit_colour(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_remove_background_processor.process(
        output,
        input_path=make_photo("in.png", background=(255, 255, 255)),
        method="colour",
        background_colour="#ffffff",
        tolerance=30,
    )

    assert _pixel(output, 2, 2)[3] == 0


def test_remove_background_rejects_a_bad_colour(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="hex value"):
        image_remove_background_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png"),
            method="colour",
            background_colour="red",
        )


def test_remove_background_rejects_an_unknown_method(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Unknown method"):
        image_remove_background_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), method="magic"
        )


def test_remove_background_output_is_always_png(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_remove_background_processor.process(
        output, input_path=make_photo("in.jpg"), method="colour"
    )

    assert _format(output) == "PNG"


# --- Remove watermark ---


def test_remove_watermark_replaces_the_marked_region(make_photo, tmp_path):
    """A red blob on a white field must be gone after inpainting over it."""
    source = tmp_path / "marked.png"
    image = Image.new("RGB", (200, 200), "white")
    for x in range(90, 110):
        for y in range(90, 110):
            image.putpixel((x, y), (255, 0, 0))
    image.save(source)
    image.close()

    output = tmp_path / "out.png"
    image_remove_watermark_processor.process(
        output, input_path=source, x=85, y=85, width=30, height=30
    )

    red, green, blue = _pixel(output, 100, 100)[:3]
    assert red > 200 and green > 200 and blue > 200


def test_remove_watermark_region_outside_the_frame_is_rejected(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="outside the image"):
        image_remove_watermark_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png", size=(240, 180)),
            x=200,
            y=0,
            width=100,
            height=50,
        )


def test_remove_watermark_refuses_to_repaint_half_the_image(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="covers"):
        image_remove_watermark_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png", size=(240, 180)),
            x=0,
            y=0,
            width=240,
            height=170,
        )


def test_remove_watermark_rejects_an_unknown_method(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Unknown method"):
        image_remove_watermark_processor.process(
            tmp_path / "out.png",
            input_path=make_photo("in.png"),
            x=0,
            y=0,
            width=10,
            height=10,
            method="deep",
        )


# --- Auto enhance ---


def test_auto_enhance_widens_the_tonal_range(make_photo, tmp_path):
    """A low-contrast image should come back using more of the 0-255 range."""
    import numpy as np

    source = tmp_path / "flat.png"
    array = np.full((120, 160, 3), 110, dtype="uint8")
    array[30:90, 40:120] = 145
    Image.fromarray(array, "RGB").save(source)

    output = tmp_path / "out.png"
    image_auto_enhance_processor.process(output, input_path=source, strength=1.0)

    with Image.open(output) as image:
        enhanced = np.asarray(image.convert("RGB"))
    assert np.ptp(enhanced) > np.ptp(array)


def test_auto_enhance_rejects_a_bad_strength(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Strength"):
        image_auto_enhance_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), strength=5.0
        )


def test_auto_enhance_keeps_size_and_alpha(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_auto_enhance_processor.process(
        output, input_path=make_photo("in.png", size=(240, 180), alpha=True)
    )

    with Image.open(output) as image:
        assert image.size == (240, 180)
        assert image.mode == "RGBA"


# --- Denoise ---


def test_denoise_reduces_pixel_variation(make_photo, tmp_path):
    """Noise is high-frequency variation; denoising must lower it."""
    import numpy as np

    source = make_photo("noisy.png", size=(160, 120), noise=45)
    output = tmp_path / "out.png"

    image_denoise_processor.process(output, input_path=source, strength=12)

    def roughness(path):
        with Image.open(path) as image:
            array = np.asarray(image.convert("L")).astype(float)
        return float(np.abs(np.diff(array, axis=1)).mean())

    assert roughness(output) < roughness(source)


def test_denoise_rejects_a_bad_strength(make_photo, tmp_path):
    with pytest.raises(ValidationError, match="Strength"):
        image_denoise_processor.process(
            tmp_path / "out.png", input_path=make_photo("in.png"), strength=99
        )


def test_denoise_keeps_the_image_size(make_photo, tmp_path):
    output = tmp_path / "out.png"

    image_denoise_processor.process(
        output, input_path=make_photo("in.png", size=(160, 120), noise=20), strength=5
    )

    assert _size(output) == (160, 120)


# --- Shared behaviour ---


def test_no_output_survives_a_failed_run(make_photo, tmp_path):
    output = tmp_path / "out.png"

    with pytest.raises(ValidationError):
        image_resize_processor.process(
            output, input_path=make_photo("in.png"), width=0, mode="fit"
        )

    assert not output.exists()


def test_exif_orientation_is_applied_on_load(tmp_path):
    """A photo tagged sideways must be processed upright, not as stored."""
    from app.services import image_service

    source = tmp_path / "rotated.jpg"
    image = Image.new("RGB", (100, 50), "white")
    exif = image.getexif()
    # Tag 274 is Orientation; 6 means "rotate 90 degrees clockwise to view".
    exif[274] = 6
    image.save(source, "JPEG", exif=exif)
    image.close()

    loaded = image_service.load(source)
    try:
        assert loaded.size == (50, 100)
    finally:
        loaded.close()
