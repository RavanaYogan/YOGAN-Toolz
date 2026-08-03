"""Tests for the three page-selection tools: remove, extract, organize."""

from pathlib import Path

import pytest
from pypdf import PdfReader

from app.processors.extract_pages import ExtractPagesProcessor
from app.processors.organize_pdf import OrganizePDFProcessor
from app.processors.remove_pages import RemovePagesProcessor
from app.services.validation_service import ValidationError

remover = RemovePagesProcessor()
extractor = ExtractPagesProcessor()
organizer = OrganizePDFProcessor()


# --- Remove pages ---


def test_remove_keeps_the_rest(make_labelled_pdf, read_labels, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=6)
    output = tmp_path / "out.pdf"

    result = remover.process(output, input_path=source, pages="2-4")

    assert result.page_count == 3
    assert result.details == {"Pages removed": 3, "Pages kept": 3}
    # Pages 2, 3, 4 are gone; the survivors keep their original order.
    assert read_labels(output) == ["PAGE 1", "PAGE 5", "PAGE 6"]


def test_remove_refuses_to_empty_the_document(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="delete every page"):
        remover.process(tmp_path / "out.pdf", input_path=source, pages="1-3")


def test_remove_leaves_no_output_on_failure(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    with pytest.raises(ValidationError):
        remover.process(output, input_path=source, pages="1-3")

    assert not output.exists()


def test_remove_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=3, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        remover.process(tmp_path / "out.pdf", input_path=source, pages="1")


def test_remove_rejects_out_of_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="does not exist"):
        remover.process(tmp_path / "out.pdf", input_path=source, pages="7")


# --- Extract pages ---


def test_extract_keeps_only_selected(make_labelled_pdf, read_labels, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=8)
    output = tmp_path / "out.pdf"

    result = extractor.process(output, input_path=source, pages="1, 5-7")

    assert result.page_count == 4
    assert len(PdfReader(output).pages) == 4
    assert read_labels(output) == ["PAGE 1", "PAGE 5", "PAGE 6", "PAGE 7"]


def test_extract_deduplicates_overlapping_ranges(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)

    result = extractor.process(
        tmp_path / "out.pdf", input_path=source, pages="1-5, 3-7"
    )

    assert result.page_count == 7


def test_extract_rejects_empty_selection(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)

    with pytest.raises(ValidationError, match="Enter which pages"):
        extractor.process(tmp_path / "out.pdf", input_path=source, pages="")


# --- Organize PDF ---


def test_organize_reorders_pages(make_labelled_pdf, read_labels, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=4)
    output = tmp_path / "out.pdf"

    result = organizer.process(output, input_path=source, order=[4, 3, 2, 1])

    assert result.page_count == 4
    assert read_labels(output) == ["PAGE 4", "PAGE 3", "PAGE 2", "PAGE 1"]


def test_organize_drops_omitted_pages(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)

    result = organizer.process(tmp_path / "out.pdf", input_path=source, order=[2, 1])

    assert result.page_count == 2
    assert result.details == {"Pages removed": 3}


def test_organize_rejects_duplicate_page(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="more than once"):
        organizer.process(tmp_path / "out.pdf", input_path=source, order=[1, 1, 2])


def test_organize_rejects_out_of_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="does not exist"):
        organizer.process(tmp_path / "out.pdf", input_path=source, order=[1, 9])


def test_organize_rejects_empty_order(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="at least one page"):
        organizer.process(tmp_path / "out.pdf", input_path=source, order=[])


def test_organize_handles_hundred_pages(make_pdf, tmp_path: Path):
    source = make_pdf("big.pdf", pages=100)

    result = organizer.process(
        tmp_path / "out.pdf", input_path=source, order=list(range(100, 0, -1))
    )

    assert result.page_count == 100
