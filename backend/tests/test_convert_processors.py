"""Tests for the Convert from PDF tools: PDF to JPG, PDF to PDF/A."""

import io
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from app.processors.pdf_to_image import PDFToImageProcessor
from app.processors.pdf_to_pdfa import PDFToPDFAProcessor
from app.services.validation_service import ValidationError

converter = PDFToImageProcessor()
archiver = PDFToPDFAProcessor()


# --- PDF to JPG ---


def test_single_page_returns_one_image(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.jpg"

    result = converter.process(output, input_path=source, pages="2")

    assert result.file_count is None
    with Image.open(output) as image:
        assert image.format == "JPEG"


def test_many_pages_return_a_zip(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=4)
    output = tmp_path / "out.zip"

    result = converter.process(output, input_path=source)

    assert result.file_count == 4
    with zipfile.ZipFile(output) as archive:
        assert archive.namelist() == [f"doc_{i:03d}.jpg" for i in range(1, 5)]
        assert archive.testzip() is None


def test_zip_entries_are_real_images(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=2)
    output = tmp_path / "out.zip"

    converter.process(output, input_path=source)

    with zipfile.ZipFile(output) as archive:
        for name in archive.namelist():
            with Image.open(io.BytesIO(archive.read(name))) as image:
                assert image.format == "JPEG"
                assert image.width > 0


@pytest.mark.parametrize(
    ("image_format", "pil_format"),
    [("jpg", "JPEG"), ("png", "PNG"), ("webp", "WEBP")],
)
def test_each_format_renders(make_labelled_pdf, tmp_path: Path, image_format, pil_format):
    source = make_labelled_pdf("doc.pdf", pages=1)
    output = tmp_path / f"out.{image_format}"

    converter.process(
        output, input_path=source, image_format=image_format, pages="1"
    )

    with Image.open(output) as image:
        assert image.format == pil_format


def test_dpi_controls_pixel_size(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=1)

    low = tmp_path / "low.jpg"
    high = tmp_path / "high.jpg"
    converter.process(low, input_path=source, dpi=72, pages="1")
    converter.process(high, input_path=source, dpi=300, pages="1")

    with Image.open(low) as small, Image.open(high) as large:
        # A4 at 72 DPI is ~595 px wide; at 300 DPI ~2480 px.
        assert small.width == pytest.approx(595, abs=5)
        assert large.width == pytest.approx(2480, abs=10)


def test_selected_pages_only(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=10)
    output = tmp_path / "out.zip"

    result = converter.process(output, input_path=source, pages="2-4")

    assert result.file_count == 3
    with zipfile.ZipFile(output) as archive:
        assert archive.namelist() == ["doc_002.jpg", "doc_003.jpg", "doc_004.jpg"]


def test_rejects_unknown_format(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Unknown image format"):
        converter.process(tmp_path / "o.jpg", input_path=source, image_format="gif")


def test_rejects_absurd_dpi(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="DPI must be between"):
        converter.process(tmp_path / "o.jpg", input_path=source, dpi=5000)


def test_rejects_bad_quality(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Quality must be between"):
        converter.process(tmp_path / "o.jpg", input_path=source, quality=0)


def test_rejects_page_out_of_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=2)

    with pytest.raises(ValidationError, match="does not exist"):
        converter.process(tmp_path / "o.jpg", input_path=source, pages="9")


def test_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        converter.process(tmp_path / "o.jpg", input_path=source)


def test_leaves_no_output_on_failure(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=2)
    output = tmp_path / "out.jpg"

    with pytest.raises(ValidationError):
        converter.process(output, input_path=source, pages="99")

    assert not output.exists()


# --- PDF to PDF/A ---


def test_pdfa_conversion_marks_the_file(make_labelled_pdf, tmp_path: Path):
    """The real proof: the output declares PDF/A conformance in its metadata."""
    import fitz

    source = make_labelled_pdf("doc.pdf", pages=2)
    output = tmp_path / "out.pdf"

    result = archiver.process(output, input_path=source, variant="pdfa-2")

    assert result.page_count == 2
    with fitz.open(output) as doc:
        xml = doc.get_xml_metadata()
    assert "pdfaid" in xml, f"no PDF/A identification in metadata: {xml[:200]}"


def test_pdfa_preserves_text(make_labelled_pdf, tmp_path: Path):
    import fitz

    source = make_labelled_pdf("doc.pdf", pages=2)
    output = tmp_path / "out.pdf"

    archiver.process(output, input_path=source)

    with fitz.open(output) as doc:
        assert "PAGE 1" in doc[0].get_text()


def test_pdfa_rejects_unknown_variant(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Unknown PDF/A variant"):
        archiver.process(tmp_path / "o.pdf", input_path=source, variant="pdfa-9")


def test_pdfa_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        archiver.process(tmp_path / "o.pdf", input_path=source)
