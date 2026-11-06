import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.processors.image_compare import ImageCompareProcessor
from app.services.validation_service import ValidationError

processor = ImageCompareProcessor()


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _dark_pixels(image: Image.Image, box: tuple[int, int, int, int]) -> int:
    return sum(image.crop(box).convert("L").histogram()[:128])


def _dark_bounds(image: Image.Image, box: tuple[int, int, int, int]):
    """Bounding box of the dark pixels in `box`, relative to it."""
    return image.crop(box).convert("L").point(lambda v: 255 if v < 128 else 0).getbbox()


# make_photo draws its subject in the middle half, so the top quarter of every
# test image is plain white: anything dark there is a label.


def test_unlabelled_pair_matches_the_shorter_height(make_photo, tmp_path: Path):
    left = make_photo("left.png", size=(400, 300))
    right = make_photo("right.png", size=(200, 600))
    output = tmp_path / "out.png"

    result = processor.process(output, left_path=left, right_path=right)

    with Image.open(output) as image:
        # Right is scaled from 200x600 to 100x300, and the two touch: no gap.
        assert image.size == (400 + 100, 300)
        assert _dark_pixels(image, (0, 0, 500, 75)) == 0
    assert result.details["Output size"] == "500x300"


def test_labels_sit_small_in_the_outer_top_corners(make_photo, tmp_path: Path):
    left = make_photo("left.png", size=(400, 300))
    right = make_photo("right.png", size=(400, 300))
    output = tmp_path / "out.png"

    processor.process(
        output,
        left_path=left,
        right_path=right,
        left_label="Old logo",
        right_label="New logo",
    )

    with Image.open(output) as image:
        # Drawn over the images, so the output keeps their size.
        assert image.size == (800, 300)
        # Small pills: the left one in the left image's top-left corner...
        x0, y0, x1, y1 = _dark_bounds(image, (0, 0, 400, 75))
        assert x0 < 20 and y0 < 20 and x1 < 120 and y1 < 40
        # ...and the right one in the right image's top-right corner.
        x0, y0, x1, y1 = _dark_bounds(image, (400, 0, 800, 75))
        assert x1 > 380 and y0 < 20 and x0 > 280 and y1 < 40


def test_one_label_only_marks_its_own_image(make_photo, tmp_path: Path):
    left = make_photo("left.png", size=(400, 300))
    right = make_photo("right.png", size=(400, 300))
    output = tmp_path / "out.png"

    processor.process(output, left_path=left, right_path=right, right_label="After")

    with Image.open(output) as image:
        assert _dark_pixels(image, (0, 0, 400, 75)) == 0
        assert _dark_pixels(image, (400, 0, 800, 75)) > 0


def test_long_label_wraps_inside_its_image(make_photo, tmp_path: Path):
    left = make_photo("left.png", size=(120, 300))
    right = make_photo("right.png", size=(120, 300))
    output = tmp_path / "out.png"

    processor.process(
        output,
        left_path=left,
        right_path=right,
        left_label="A rather long label for a narrow image",
    )

    with Image.open(output) as image:
        x0, y0, x1, y1 = _dark_bounds(image, (0, 0, 120, 75))
        # Several lines of 12px text, so the pill is taller than two lines.
        assert y1 - y0 > 2 * 15
        assert x1 < 120
        # Nothing spills into the right-hand image.
        assert _dark_pixels(image, (120, 0, 240, 75)) == 0


def test_transparency_lands_on_white(make_photo, tmp_path: Path):
    left = make_photo("left.png", size=(200, 200), alpha=True)
    right = make_photo("right.png", size=(200, 200))
    output = tmp_path / "out.png"

    processor.process(output, left_path=left, right_path=right)

    with Image.open(output) as image:
        assert image.mode == "RGB"


def test_label_over_the_limit_is_rejected(make_photo, tmp_path: Path):
    left = make_photo("left.png")
    right = make_photo("right.png")

    with pytest.raises(ValidationError):
        processor.process(
            tmp_path / "out.png", left_path=left, right_path=right, left_label="x" * 61
        )


def _upload(client: TestClient, path: Path, kind: str = "image"):
    with path.open("rb") as handle:
        return client.post(
            f"/api/v1/files/upload?kind={kind}",
            files={"file": (path.name, handle, "image/png")},
        ).json()


def test_compare_images_roundtrip(client, make_photo):
    left = _upload(client, make_photo("before.png", size=(300, 200)))
    right = _upload(client, make_photo("after.png", size=(300, 200)))

    response = client.post(
        "/api/v1/tools/compare-images",
        json={
            "left_file_id": left["file_id"],
            "right_file_id": right["file_id"],
            "left_label": "Before",
            "right_label": "After",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "before_compare.png"
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    with Image.open(io.BytesIO(download.content)) as image:
        assert image.size == (300 + 300, 200)


def test_compare_images_rejects_a_non_image_upload(client, make_photo):
    left = _upload(client, make_photo("before.png"))
    other = client.post(
        "/api/v1/files/upload?kind=any",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    ).json()

    response = client.post(
        "/api/v1/tools/compare-images",
        json={"left_file_id": left["file_id"], "right_file_id": other["file_id"]},
    )

    assert response.status_code == 400
