"""Tests for OCR PDF: text found, scan untouched, rotation honoured, limits and failures."""

import ctypes
import re
import socket
from pathlib import Path

import pikepdf
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
import pytest
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from app.config import settings
from app.processors import ocr_pdf
from app.processors.ocr_pdf import HOSTED_MAX_PAGES, OCRPDFProcessor, _page_limit
from app.services.ocr_service import OCREngine, OCRModelError
from app.services.validation_service import ValidationError

processor = OCRPDFProcessor()

SCAN_DPI = 150
SEEN_SIZE = (1000, 700)
SCAN_LINES = (
    ((80, 80), "INVOICE 2026-1187"),
    ((80, 220), "Billed to Acme Logistics"),
    ((80, 400), "Total due by 31 December"),
)


def _scan_image(lines: tuple = SCAN_LINES) -> Image.Image:
    """A greyscale page with printed lines, as a flatbed scanner would return it."""
    page_image = Image.new("L", SEEN_SIZE, 255)
    draw = ImageDraw.Draw(page_image)
    font = ImageFont.load_default(size=32)
    for position, line_text in lines:
        draw.text(position, line_text, fill=0, font=font)
    return page_image


def _write_scan_pdf(path: Path, pages: int = 1, rotation: int = 0) -> Path:
    """Image-only pages, stored turned so that /Rotate shows them upright."""
    page_images = [_scan_image().rotate(rotation, expand=True) for _ in range(pages)]
    page_images[0].save(
        path, "PDF", resolution=SCAN_DPI, save_all=True, append_images=page_images[1:]
    )
    if rotation:
        writer = PdfWriter(clone_from=PdfReader(path))
        for page in writer.pages:
            page.rotate(rotation)
        with path.open("wb") as sink:
            writer.write(sink)
    return path


def _words(text: str) -> set[str]:
    return {re.sub(r"[^\w-]", "", word).lower() for word in text.split()}


def _pdf_text(path: Path) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


def test_scanned_pdf_becomes_searchable(tmp_path: Path):
    source = _write_scan_pdf(tmp_path / "scan.pdf", pages=2)
    output = tmp_path / "out.pdf"
    assert not _pdf_text(source).strip()

    result = processor.process(output, input_path=source)

    assert result.page_count == 2
    assert result.details["Pages recognised"] == "2 of 2"
    assert result.details["Pages skipped (already searchable)"] == 0
    assert result.details["Lines found"] == 6
    found_words = _words(_pdf_text(output))
    for _, line_text in SCAN_LINES:
        assert _words(line_text) <= found_words, line_text


def test_text_layer_is_invisible_and_scan_is_untouched(tmp_path: Path):
    source = _write_scan_pdf(tmp_path / "scan.pdf")
    output = tmp_path / "out.pdf"

    processor.process(output, input_path=source)

    with pikepdf.open(source) as original, pikepdf.open(output) as searchable:
        original_page, searchable_page = original.pages[0], searchable.pages[0]
        original_images = [
            image.read_raw_bytes() for image in original_page.get_images().values()
        ]
        kept_images = [
            image.read_raw_bytes() for image in searchable_page.get_images().values()
        ]
        assert kept_images == original_images
        original_content = original_page.Contents.read_bytes()
        new_content = b"".join(
            stream.read_bytes() for stream in _content_streams(searchable_page)
        )
    assert original_content.strip() in new_content
    assert b"3 Tr" in new_content


def _content_streams(page: pikepdf.Page) -> list:
    contents = page.obj.Contents
    return list(contents) if isinstance(contents, pikepdf.Array) else [contents]


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_rotated_pages_get_text_where_it_is_seen(tmp_path: Path, rotation: int):
    """PDFium maps each word back to the page as viewed: it must land on the scan's word."""
    source = _write_scan_pdf(tmp_path / "scan.pdf", rotation=rotation)
    output = tmp_path / "out.pdf"

    processor.process(output, input_path=source)

    assert PdfReader(output).pages[0].rotation == rotation
    seen_x, seen_y = _seen_position_of(output, "INVOICE")
    (drawn_x, drawn_y), _ = SCAN_LINES[0]
    assert drawn_x - 5 <= seen_x <= drawn_x + 30
    assert drawn_y - 5 <= seen_y <= drawn_y + 45


def _seen_position_of(path: Path, word: str) -> tuple[int, int]:
    """Centre of the word's first character in scan pixels, as PDFium displays the page."""
    document = pdfium.PdfDocument(path)
    try:
        page = document[0]
        text_page = page.get_textpage()
        first_char_index = text_page.get_text_range().index(word)
        left, bottom, right, top = text_page.get_charbox(first_char_index)
        device_x, device_y = ctypes.c_int(), ctypes.c_int()
        pdfium_c.FPDF_PageToDevice(
            page.raw,
            0,
            0,
            *SEEN_SIZE,
            0,
            (left + right) / 2,
            (bottom + top) / 2,
            ctypes.byref(device_x),
            ctypes.byref(device_y),
        )
        text_page.close()
        page.close()
        return device_x.value, device_y.value
    finally:
        document.close()


def _mixed_pdf(tmp_path: Path) -> Path:
    """Page 1 is born-digital text, page 2 is a scan."""
    text_path = tmp_path / "text.pdf"
    canvas = Canvas(str(text_path), pagesize=(480, 336))
    canvas.drawString(72, 200, "Already searchable")
    canvas.save()
    scan_path = _write_scan_pdf(tmp_path / "scan.pdf")
    writer = PdfWriter()
    writer.append(text_path)
    writer.append(scan_path)
    mixed_path = tmp_path / "mixed.pdf"
    with mixed_path.open("wb") as sink:
        writer.write(sink)
    return mixed_path


def test_pages_with_text_are_skipped_by_default(tmp_path: Path):
    source = _mixed_pdf(tmp_path)
    output = tmp_path / "out.pdf"

    result = processor.process(output, input_path=source)

    assert result.details["Pages recognised"] == "1 of 2"
    assert result.details["Pages skipped (already searchable)"] == 1
    first_page, second_page = PdfReader(output).pages
    assert first_page.extract_text().strip() == "Already searchable"
    assert "invoice" in _words(second_page.extract_text())


def test_markdown_covers_every_page_in_order(tmp_path: Path):
    source = _mixed_pdf(tmp_path)

    result = processor.process(tmp_path / "out.pdf", input_path=source)

    first_section, second_section = result.text.split("## Page 2")
    assert first_section.startswith("## Page 1\n\nAlready searchable")
    assert "invoice" in _words(second_section)


def test_markdown_escapes_lines_that_look_like_syntax():
    page_markdown = ocr_pdf._page_markdown(
        0, ["# Total", "- 3 items", "1. first", "plain"]
    )

    assert page_markdown == "## Page 1\n\n\\# Total\n\\- 3 items\n\\1. first\nplain"


def test_markdown_marks_a_page_with_no_text():
    assert ocr_pdf._page_markdown(4, []).endswith("_No text found on this page._")


def test_ocr_all_pages_recognises_text_pages_too(tmp_path: Path):
    source = _mixed_pdf(tmp_path)

    result = processor.process(
        tmp_path / "out.pdf", input_path=source, skip_text_pages=False
    )

    assert result.details["Pages recognised"] == "2 of 2"


def test_fully_searchable_pdf_is_refused(make_labelled_pdf, tmp_path: Path):
    source = make_labelled_pdf("text.pdf", pages=2)

    with pytest.raises(ValidationError, match="already has searchable text"):
        processor.process(tmp_path / "out.pdf", input_path=source)


def test_blank_page_comes_back_with_no_lines(make_pdf, tmp_path: Path):
    result = processor.process(tmp_path / "out.pdf", input_path=make_pdf("blank.pdf"))

    assert result.details["Lines found"] == 0
    assert result.page_count == 1


def test_password_protected_pdf_is_refused(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        processor.process(tmp_path / "out.pdf", input_path=source)


def test_hosted_mode_caps_pages(make_pdf, tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    monkeypatch.setattr(settings, "ocr_max_pages", None)
    source = make_pdf("long.pdf", pages=HOSTED_MAX_PAGES + 1)

    with pytest.raises(
        ValidationError, match=f"more than the {HOSTED_MAX_PAGES} allowed"
    ):
        processor.process(tmp_path / "out.pdf", input_path=source)


def test_page_limit_defaults(monkeypatch):
    monkeypatch.setattr(settings, "ocr_max_pages", None)
    monkeypatch.setattr(settings, "auth_required", False)
    assert _page_limit() is None
    monkeypatch.setattr(settings, "auth_required", True)
    assert _page_limit() == HOSTED_MAX_PAGES
    monkeypatch.setattr(settings, "ocr_max_pages", 5)
    assert _page_limit() == 5


def test_configured_page_limit_applies_when_self_hosted(
    make_pdf, tmp_path: Path, monkeypatch
):
    monkeypatch.setattr(settings, "auth_required", False)
    monkeypatch.setattr(settings, "ocr_max_pages", 1)

    with pytest.raises(ValidationError, match="more than the 1 allowed"):
        processor.process(tmp_path / "out.pdf", input_path=make_pdf("two.pdf", pages=2))


def test_engine_refuses_a_swapped_model(tmp_path: Path):
    fake_model = tmp_path / "en_PP-OCRv5_rec_mobile.onnx"
    fake_model.write_bytes(b"not the model")

    with pytest.raises(OCRModelError, match="SHA-256"):
        OCREngine(model_path=fake_model).recognise_lines(_scan_image())


def test_engine_refuses_a_missing_model(tmp_path: Path):
    with pytest.raises(OCRModelError, match="missing"):
        OCREngine(model_path=tmp_path / "absent.onnx").recognise_lines(_scan_image())


def test_engine_loads_and_reads_with_no_network(monkeypatch):
    """Every model ships with the code: a fresh engine must never open a connection."""

    def _refuse_connection(*_args, **_kwargs):
        raise AssertionError("the OCR engine tried to reach the network")

    monkeypatch.setattr(socket.socket, "connect", _refuse_connection)
    monkeypatch.setattr(socket, "create_connection", _refuse_connection)

    recognised_lines = OCREngine().recognise_lines(_scan_image())

    assert [line.text for line in recognised_lines] == [
        line_text for _, line_text in SCAN_LINES
    ]
