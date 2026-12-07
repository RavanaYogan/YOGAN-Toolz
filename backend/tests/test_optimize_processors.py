"""Tests for Compress and Repair."""

from pathlib import Path

import pikepdf
import pytest
from PIL import Image
from pypdf import PdfReader
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from app.processors.compress_pdf import CompressPDFProcessor
from app.processors.repair_pdf import RepairPDFProcessor
from app.services.validation_service import ValidationError

compressor = CompressPDFProcessor()
repairer = RepairPDFProcessor()


# --- Compress ---


@pytest.mark.parametrize("level", ["low", "balanced", "maximum"])
def test_compress_preserves_pages(make_scan_pdf, tmp_path: Path, level):
    source = make_scan_pdf("scan.pdf", pages=2)
    output = tmp_path / "out.pdf"

    result = compressor.process(output, input_path=source, level=level)

    assert result.page_count == 2
    assert len(PdfReader(output).pages) == 2


def test_compress_reports_sizes(make_scan_pdf, tmp_path: Path):
    source = make_scan_pdf("scan.pdf", pages=2)

    result = compressor.process(tmp_path / "out.pdf", input_path=source, level="maximum")

    assert set(result.details) == {"Original size", "Compressed size", "Saved"}
    assert result.details["Saved"].endswith("%")


def test_compress_never_returns_a_bigger_file(make_scan_pdf, tmp_path: Path):
    source = make_scan_pdf("scan.pdf", pages=1)
    output = tmp_path / "out.pdf"

    compressor.process(output, input_path=source, level="maximum")

    assert output.stat().st_size <= source.stat().st_size



def _first_image(path: Path) -> dict:
    with pikepdf.open(path) as pdf:
        image = next(iter(pdf.pages[0].get_images().values()))
        return {
            "width": int(image.Width),
            "filter": str(image.get("/Filter")),
            "colour_space": str(image.get("/ColorSpace")),
            "soft_mask": "/SMask" in image,
        }


def test_compress_maximum_downsamples_a_scan_to_96_dpi(make_scan_pdf, tmp_path: Path):
    """A 150 DPI A4 scan is above maximum's 120 DPI threshold, so it lands on 96 DPI."""
    source = make_scan_pdf("scan.pdf", pages=1)
    output = tmp_path / "out.pdf"

    compressor.process(output, input_path=source, level="maximum")

    image = _first_image(output)
    assert image["width"] == round(1240 * 96 / 150)
    assert image["filter"] == "/DCTDecode"


def test_compress_balanced_leaves_a_150_dpi_scan_alone(make_scan_pdf, tmp_path: Path):
    source = make_scan_pdf("scan.pdf", pages=1)
    output = tmp_path / "out.pdf"

    compressor.process(output, input_path=source, level="balanced")

    assert _first_image(output)["width"] == 1240


def test_compress_keeps_the_soft_mask_of_a_transparent_image(tmp_path: Path):
    picture = Image.effect_noise((2480, 3508), 50).convert("RGBA")
    picture.putalpha(180)
    source = tmp_path / "alpha.pdf"
    canvas = Canvas(str(source), pagesize=(595, 842))
    canvas.drawImage(ImageReader(picture), 0, 0, 595, 842, mask="auto")
    canvas.save()
    output = tmp_path / "out.pdf"

    compressor.process(output, input_path=source, level="maximum")

    image = _first_image(output)
    assert image["soft_mask"]
    assert image["width"] < 2480


def test_compress_leaves_cmyk_images_untouched(tmp_path: Path):
    source = tmp_path / "cmyk.pdf"
    Image.effect_noise((2480, 3508), 50).convert("CMYK").save(source, "PDF", resolution=300)
    output = tmp_path / "out.pdf"

    compressor.process(output, input_path=source, level="maximum")

    image = _first_image(output)
    assert image["width"] == 2480
    assert image["colour_space"] == "/DeviceCMYK"

def test_compress_rejects_unknown_level(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Unknown compression level"):
        compressor.process(tmp_path / "out.pdf", input_path=source, level="extreme")


def test_compress_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        compressor.process(tmp_path / "out.pdf", input_path=source, level="balanced")


# --- Repair ---


def test_repair_recovers_truncated_xref(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    broken = tmp_path / "broken.pdf"
    # Chop the xref table off the end; the objects themselves survive.
    data = source.read_bytes()
    broken.write_bytes(data[: data.rfind(b"xref")])

    result = repairer.process(tmp_path / "fixed.pdf", input_path=broken)

    assert result.page_count == 3
    assert result.details == {"Pages recovered": 3}


def test_repair_passes_through_healthy_file(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=2)

    result = repairer.process(tmp_path / "fixed.pdf", input_path=source)

    assert result.page_count == 2


def test_repair_rejects_hopeless_file(tmp_path: Path):
    junk = tmp_path / "junk.pdf"
    junk.write_bytes(b"%PDF-1.4\nthis is not really a pdf at all\n")

    with pytest.raises(ValidationError, match="too damaged"):
        repairer.process(tmp_path / "out.pdf", input_path=junk)


def test_repair_leaves_no_output_on_failure(tmp_path: Path):
    junk = tmp_path / "junk.pdf"
    junk.write_bytes(b"%PDF-1.4\nnope\n")
    output = tmp_path / "out.pdf"

    with pytest.raises(ValidationError):
        repairer.process(output, input_path=junk)

    assert not output.exists()
