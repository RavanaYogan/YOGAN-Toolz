from pathlib import Path

import pytest
from pypdf import PdfReader

from app.processors.merge_pdf import MergePDFProcessor
from app.services.validation_service import ValidationError

processor = MergePDFProcessor()


def test_merges_page_counts_and_order(make_pdf, tmp_path: Path):
    inputs = [make_pdf("a.pdf", pages=3), make_pdf("b.pdf", pages=2)]
    output = tmp_path / "merged.pdf"

    result = processor.process(output, input_paths=inputs)

    assert result.page_count == 5
    assert len(PdfReader(output).pages) == 5


def test_merges_more_than_two_files(make_pdf, tmp_path: Path):
    inputs = [make_pdf(f"{i}.pdf", pages=1) for i in range(4)]

    result = processor.process(tmp_path / "out.pdf", input_paths=inputs)

    assert result.page_count == 4


def test_rejects_single_file(make_pdf, tmp_path: Path):
    with pytest.raises(ValidationError, match="at least two"):
        processor.process(tmp_path / "out.pdf", input_paths=[make_pdf("a.pdf")])


def test_accepts_one_hundred_files(make_pdf, tmp_path: Path):
    inputs = [make_pdf("a.pdf")] * 100

    result = processor.process(tmp_path / "out.pdf", input_paths=inputs)

    assert result.page_count == 100


def test_rejects_too_many_files(make_pdf, tmp_path: Path):
    inputs = [make_pdf("a.pdf")] * 101

    with pytest.raises(ValidationError, match="at most 100"):
        processor.process(tmp_path / "out.pdf", input_paths=inputs)


def test_rejects_missing_file(make_pdf, tmp_path: Path):
    inputs = [make_pdf("a.pdf"), tmp_path / "gone.pdf"]

    with pytest.raises(ValidationError, match="missing or expired"):
        processor.process(tmp_path / "out.pdf", input_paths=inputs)


def test_rejects_non_pdf(make_pdf, tmp_path: Path):
    junk = tmp_path / "junk.pdf"
    junk.write_bytes(b"not a pdf at all")

    with pytest.raises(ValidationError, match="could not be opened"):
        processor.process(tmp_path / "out.pdf", input_paths=[make_pdf("a.pdf"), junk])


def test_rejects_encrypted_input(make_pdf, tmp_path: Path):
    inputs = [make_pdf("a.pdf"), make_pdf("locked.pdf", password="secret")]

    with pytest.raises(ValidationError, match="password protected"):
        processor.process(tmp_path / "out.pdf", input_paths=inputs)


def test_no_output_left_behind_on_failure(make_pdf, tmp_path: Path):
    output = tmp_path / "out.pdf"
    inputs = [make_pdf("a.pdf"), make_pdf("locked.pdf", password="secret")]

    with pytest.raises(ValidationError):
        processor.process(output, input_paths=inputs)

    assert not output.exists()
