import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(
    client: TestClient, path: Path, kind: str = "image", mime: str = "image/png"
):
    with path.open("rb") as handle:
        return client.post(
            f"/api/v1/files/upload?kind={kind}",
            files={"file": (path.name, handle, mime)},
        )


def _download(client: TestClient, result_id: str):
    response = client.get(f"/api/v1/results/{result_id}/download")
    assert response.status_code == 200
    return response


def _opened(response):
    return Image.open(io.BytesIO(response.content))


def test_resize_image_returns_a_downloadable_image(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(400, 200))).json()

    body = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": stored["file_id"], "width": 100},
    ).json()

    assert body["status"] == "completed"
    download = _download(client, body["result_id"])
    assert download.headers["content-type"] == "image/png"
    with _opened(download) as image:
        assert image.size == (100, 50)


def test_compress_image_reports_savings(client, make_photo):
    stored = _upload(
        client, make_photo("in.jpg", size=(600, 400), noise=40), mime="image/jpeg"
    ).json()

    body = client.post(
        "/api/v1/tools/compress-image",
        json={"file_id": stored["file_id"], "quality": 30},
    ).json()

    assert "Saved" in body["details"]
    assert body["filename"].endswith(".jpg")


def test_compress_a_png_comes_back_as_a_jpeg(client, make_photo):
    stored = _upload(client, make_photo("in.png")).json()

    body = client.post(
        "/api/v1/tools/compress-image", json={"file_id": stored["file_id"]}
    ).json()

    assert body["filename"].endswith(".jpg")
    download = _download(client, body["result_id"])
    assert download.headers["content-type"] == "image/jpeg"


def test_convert_image_to_webp(client, make_photo):
    stored = _upload(client, make_photo("in.png")).json()

    body = client.post(
        "/api/v1/tools/convert-image",
        json={"file_id": stored["file_id"], "image_format": "webp"},
    ).json()

    assert body["filename"].endswith(".webp")
    download = _download(client, body["result_id"])
    assert download.headers["content-type"] == "image/webp"
    with _opened(download) as image:
        assert image.format == "WEBP"


def test_crop_image_returns_the_requested_box(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    body = client.post(
        "/api/v1/tools/crop-image",
        json={
            "file_id": stored["file_id"],
            "x": 20,
            "y": 10,
            "width": 100,
            "height": 80,
        },
    ).json()

    with _opened(_download(client, body["result_id"])) as image:
        assert image.size == (100, 80)


def test_a_truncated_upload_is_a_400_not_a_server_error(client, make_photo, tmp_path):
    complete = make_photo("in.jpg", size=(800, 600), noise=40)
    truncated = tmp_path / "truncated.jpg"
    truncated.write_bytes(complete.read_bytes()[:4000])
    upload = _upload(client, truncated, mime="image/jpeg")
    assert upload.status_code == 200

    response = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": upload.json()["file_id"], "width": 100},
    )

    assert response.status_code == 400
    assert "damaged or incomplete" in response.json()["detail"]


def test_crop_outside_the_frame_is_a_400(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    response = client.post(
        "/api/v1/tools/crop-image",
        json={
            "file_id": stored["file_id"],
            "x": 0,
            "y": 0,
            "width": 900,
            "height": 900,
        },
    )

    assert response.status_code == 400
    assert "outside the image" in response.json()["detail"]


def test_rotate_flip_image_swaps_dimensions(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    body = client.post(
        "/api/v1/tools/rotate-flip-image",
        json={"file_id": stored["file_id"], "angle": 90},
    ).json()

    with _opened(_download(client, body["result_id"])) as image:
        assert image.size == (180, 240)


def test_rotate_flip_with_nothing_to_do_is_a_400(client, make_photo):
    stored = _upload(client, make_photo("in.png")).json()

    response = client.post(
        "/api/v1/tools/rotate-flip-image",
        json={"file_id": stored["file_id"], "angle": 0, "flip": "none"},
    )

    assert response.status_code == 400


def test_upscale_image_doubles_the_size(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(60, 40))).json()

    body = client.post(
        "/api/v1/tools/upscale-image",
        json={"file_id": stored["file_id"], "scale": 2},
    ).json()

    assert body["details"]["Scale"] == "2x"
    with _opened(_download(client, body["result_id"])) as image:
        assert image.size == (120, 80)


def test_remove_background_returns_a_png_with_alpha(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    body = client.post(
        "/api/v1/tools/remove-background",
        json={"file_id": stored["file_id"], "method": "colour", "tolerance": 40},
    ).json()

    assert body["filename"].endswith(".png")
    download = _download(client, body["result_id"])
    assert download.headers["content-type"] == "image/png"
    with _opened(download) as image:
        assert image.mode == "RGBA"
        assert image.convert("RGBA").getpixel((2, 2))[3] == 0


def test_remove_watermark_cleans_the_region(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    body = client.post(
        "/api/v1/tools/remove-watermark",
        json={
            "file_id": stored["file_id"],
            "x": 10,
            "y": 10,
            "width": 30,
            "height": 30,
        },
    ).json()

    assert body["status"] == "completed"
    assert body["details"]["Method"] == "telea"


def test_remove_watermark_over_half_the_frame_is_a_400(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(240, 180))).json()

    response = client.post(
        "/api/v1/tools/remove-watermark",
        json={
            "file_id": stored["file_id"],
            "x": 0,
            "y": 0,
            "width": 240,
            "height": 170,
        },
    )

    assert response.status_code == 400


def test_auto_enhance_returns_an_image(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(160, 120))).json()

    body = client.post(
        "/api/v1/tools/auto-enhance",
        json={"file_id": stored["file_id"], "strength": 0.8},
    ).json()

    assert body["details"]["Strength"] == "0.80"
    with _opened(_download(client, body["result_id"])) as image:
        assert image.size == (160, 120)


def test_denoise_image_returns_an_image(client, make_photo):
    stored = _upload(client, make_photo("in.png", size=(160, 120), noise=40)).json()

    body = client.post(
        "/api/v1/tools/denoise-image",
        json={"file_id": stored["file_id"], "strength": 8},
    ).json()

    assert body["details"]["Strength"] == 8
    with _opened(_download(client, body["result_id"])) as image:
        assert image.size == (160, 120)


def test_a_pdf_upload_cannot_be_fed_to_an_image_tool(client, make_pdf):
    stored = _upload(
        client, make_pdf("doc.pdf"), kind="pdf", mime="application/pdf"
    ).json()

    response = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": stored["file_id"], "width": 100},
    )

    assert response.status_code == 400
    assert "not uploaded as an image" in response.json()["detail"]


@pytest.mark.parametrize(
    "endpoint, payload",
    [
        ("resize-image", {"width": 0}),
        ("resize-image", {"width": 99999}),
        ("compress-image", {"quality": 0}),
        ("compress-image", {"quality": 200}),
        ("convert-image", {"image_format": "heic"}),
        ("crop-image", {"x": -1, "y": 0, "width": 10, "height": 10}),
        ("rotate-flip-image", {"angle": 45}),
        ("rotate-flip-image", {"flip": "diagonal"}),
        ("upscale-image", {"scale": 8}),
        ("remove-background", {"method": "magic"}),
        ("remove-background", {"tolerance": 900}),
        ("remove-watermark", {"x": 0, "y": 0, "width": 10, "height": 10, "radius": 0}),
        ("auto-enhance", {"strength": 5.0}),
        ("denoise-image", {"strength": 99}),
    ],
)
def test_out_of_range_options_are_refused(client, make_photo, endpoint, payload):
    stored = _upload(client, make_photo("in.png")).json()

    response = client.post(
        f"/api/v1/tools/{endpoint}", json={"file_id": stored["file_id"], **payload}
    )

    assert response.status_code == 422


def test_unknown_file_id_is_a_client_error(client):
    response = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": "does-not-exist", "width": 100},
    )

    assert response.status_code == 400


def test_image_results_are_previewable(client, make_photo, caplog):
    """The UI renders an image result inline; that must not read as a download."""
    import logging

    stored = _upload(client, make_photo("in.png")).json()
    body = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": stored["file_id"], "width": 80},
    ).json()

    with caplog.at_level(logging.INFO):
        client.get(f"/api/v1/results/{body['result_id']}/download?preview=true")
        client.get(f"/api/v1/results/{body['result_id']}/download")

    events = [getattr(record, "event", None) for record in caplog.records]
    assert "result.previewed" in events
    assert "result.downloaded" in events


def test_heic_upload_is_stored_as_jpeg_and_works_with_tools(client, tmp_path):
    source = tmp_path / "IMG_0001.HEIC"
    Image.new("RGB", (300, 200), (200, 40, 40)).save(source, format="HEIF")

    stored = _upload(client, source, mime="image/heic").json()

    assert stored["filename"] == "IMG_0001.jpg"
    assert stored["details"] == {"resolution": "300x200", "image_format": "JPEG"}
    body = client.post(
        "/api/v1/tools/resize-image",
        json={"file_id": stored["file_id"], "width": 150},
    ).json()
    assert body["status"] == "completed"
    with _opened(_download(client, body["result_id"])) as image:
        assert image.format == "JPEG"
        assert image.size == (150, 100)

    preview = client.get(f"/api/v1/files/{stored['file_id']}/content")
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "image/jpeg"
    with _opened(preview) as image:
        assert image.size == (300, 200)


def test_upload_content_serves_images_only(client, make_pdf):
    stored = _upload(client, make_pdf("doc.pdf"), kind="pdf", mime="application/pdf").json()

    assert client.get(f"/api/v1/files/{stored['file_id']}/content").status_code == 400
