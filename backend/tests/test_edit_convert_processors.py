"""Tests for JPG to PDF, Add watermark, Add page numbers, Crop PDF."""

from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from app.processors.crop_pdf import CropPDFProcessor
from app.processors.jpg_to_pdf import JPGToPDFProcessor
from app.processors.page_numbers import PageNumbersProcessor
from app.processors.watermark_pdf import WatermarkPDFProcessor
from app.services.validation_service import ValidationError

jpg = JPGToPDFProcessor()
watermark = WatermarkPDFProcessor()
numbers = PageNumbersProcessor()
crop = CropPDFProcessor()


# --- JPG to PDF ---


def test_jpg_makes_one_page_per_image(make_image, tmp_path: Path):
    images = [make_image(f"{i}.jpg") for i in range(3)]

    result = jpg.process(tmp_path / "out.pdf", input_paths=images)

    assert result.page_count == 3
    assert len(PdfReader(tmp_path / "out.pdf").pages) == 3


def test_jpg_applies_a4(make_image, tmp_path: Path):
    result = jpg.process(
        tmp_path / "out.pdf", input_paths=[make_image("a.jpg")], page_size="a4"
    )
    assert result.page_count == 1
    box = PdfReader(tmp_path / "out.pdf").pages[0].mediabox
    assert round(float(box.width)) == 595
    assert round(float(box.height)) == 842


def test_jpg_rejects_no_images(tmp_path: Path):
    with pytest.raises(ValidationError, match="at least one image"):
        jpg.process(tmp_path / "out.pdf", input_paths=[])


def test_jpg_rejects_bad_page_size(make_image, tmp_path: Path):
    with pytest.raises(ValidationError, match="Unknown page size"):
        jpg.process(tmp_path / "out.pdf", input_paths=[make_image("a.jpg")], page_size="a3")


# --- Watermark ---


def test_watermark_marks_every_page(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    result = watermark.process(tmp_path / "out.pdf", input_path=source, text="DRAFT")

    assert result.page_count == 3
    assert result.details == {"Watermarked": "3 of 3 pages"}


def test_watermark_text_is_present_in_output(make_pdf, tmp_path: Path, page_texts):
    source = make_pdf("doc.pdf", pages=1)
    output = tmp_path / "out.pdf"

    watermark.process(output, input_path=source, text="CONFIDENTIAL")

    texts = page_texts(output)
    assert "CONFIDENTIAL" in texts[0]



def test_watermark_on_a_turned_page_keeps_its_visible_size(make_pdf, tmp_path: Path, page_texts):
    source = make_pdf("doc.pdf", pages=1)
    reader = PdfReader(source)
    writer = PdfWriter(clone_from=reader)
    writer.pages[0].rotate(90)
    turned = tmp_path / "turned.pdf"
    writer.write(turned)
    output = tmp_path / "out.pdf"

    watermark.process(output, input_path=turned, text="CONFIDENTIAL")

    page = PdfReader(output).pages[0]
    assert page.rotation % 360 == 0
    assert (float(page.mediabox.width), float(page.mediabox.height)) == (842, 595)
    assert "CONFIDENTIAL" in page_texts(output)[0]

def test_watermark_only_selected_pages(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=4)

    result = watermark.process(
        tmp_path / "out.pdf", input_path=source, text="X", pages="1,3"
    )

    assert result.details == {"Watermarked": "2 of 4 pages"}


def test_watermark_rejects_empty_text(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Enter the watermark text"):
        watermark.process(tmp_path / "out.pdf", input_path=source, text="  ")


def test_watermark_rejects_bad_opacity(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Opacity"):
        watermark.process(tmp_path / "out.pdf", input_path=source, text="X", opacity=5)


def test_watermark_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        watermark.process(tmp_path / "out.pdf", input_path=source, text="X")


# --- Page numbers ---


def test_page_numbers_are_written(make_pdf, tmp_path: Path, page_texts):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    result = numbers.process(output, input_path=source)

    assert result.page_count == 3
    texts = page_texts(output)
    assert "1" in texts[0]
    assert "3" in texts[2]


def test_page_numbers_honour_start_number(make_pdf, tmp_path: Path, page_texts):
    source = make_pdf("doc.pdf", pages=2)
    output = tmp_path / "out.pdf"

    numbers.process(output, input_path=source, start_number=5)

    texts = page_texts(output)
    assert "5" in texts[0]
    assert "6" in texts[1]


@pytest.mark.parametrize(
    "position",
    [
        "top-left", "top-center", "top-right",
        "bottom-left", "bottom-center", "bottom-right",
    ],
)
def test_page_numbers_every_position(make_pdf, tmp_path: Path, position):
    source = make_pdf("doc.pdf", pages=1)

    result = numbers.process(
        tmp_path / f"{position}.pdf", input_path=source, position=position
    )

    assert result.page_count == 1


def test_page_numbers_reject_bad_position(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Unknown position"):
        numbers.process(tmp_path / "out.pdf", input_path=source, position="middle")


# --- Crop ---


def test_crop_shrinks_the_crop_box(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)  # 595 x 842
    output = tmp_path / "out.pdf"

    result = crop.process(
        output, input_path=source, left=50, top=40, right=50, bottom=40
    )

    assert result.page_count == 1
    box = PdfReader(output).pages[0].cropbox
    assert round(float(box.width)) == 595 - 100
    assert round(float(box.height)) == 842 - 80


def test_crop_only_selected_pages(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    crop.process(output, input_path=source, left=30, pages="2")

    boxes = [p.cropbox for p in PdfReader(output).pages]
    assert round(float(boxes[0].width)) == 595
    assert round(float(boxes[1].width)) == 595 - 30
    assert round(float(boxes[2].width)) == 595


def test_crop_rejects_all_zero(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="at least one margin"):
        crop.process(tmp_path / "out.pdf", input_path=source)


def test_crop_rejects_cropping_to_nothing(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="to nothing"):
        crop.process(tmp_path / "out.pdf", input_path=source, left=300, right=300)


def test_crop_rejects_negative(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="cannot be negative"):
        crop.process(tmp_path / "out.pdf", input_path=source, left=-5)


def test_crop_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        crop.process(tmp_path / "out.pdf", input_path=source, left=20)
