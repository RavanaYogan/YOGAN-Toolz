"""Tests for Compress, Repair and OCR."""

from pathlib import Path

import pytest
from pypdf import PdfReader

from app.processors.compress_pdf import CompressPDFProcessor
from app.processors.ocr_pdf import OCRPDFProcessor
from app.processors.repair_pdf import RepairPDFProcessor
from app.services.validation_service import ValidationError

compressor = CompressPDFProcessor()
repairer = RepairPDFProcessor()
ocr = OCRPDFProcessor()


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


# --- OCR ---


def test_ocr_adds_searchable_text(make_scan_pdf, tmp_path: Path):
    """The real proof: text is not extractable before OCR, and is after."""
    import fitz

    source = make_scan_pdf("scan.pdf", pages=1, text="HELLO WORLD")
    with fitz.open(source) as doc:
        assert doc[0].get_text().strip() == ""

    output = tmp_path / "out.pdf"
    result = ocr.process(output, input_path=source)

    assert result.page_count == 1
    with fitz.open(output) as doc:
        assert "HELLO" in doc[0].get_text().upper()


def test_ocr_skips_pages_that_already_have_text(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=1)

    result = ocr.process(tmp_path / "out.pdf", input_path=source)

    assert result.page_count == 1


def test_ocr_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        ocr.process(tmp_path / "out.pdf", input_path=source)
