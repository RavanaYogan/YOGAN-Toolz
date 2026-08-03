import zipfile
from pathlib import Path

import pytest
from pypdf import PdfReader

from app.processors.split_pdf import SplitPDFProcessor
from app.services.validation_service import ValidationError

processor = SplitPDFProcessor()


def test_ranges_produces_single_pdf(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)
    output = tmp_path / "out.pdf"

    result = processor.process(output, input_path=source, mode="ranges", pages="1-3, 7")

    assert result.page_count == 4
    assert len(PdfReader(output).pages) == 4


def test_every_page_zips_one_file_per_page(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)
    output = tmp_path / "out.zip"

    result = processor.process(output, input_path=source, mode="every_page")

    assert result.file_count == 5
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
    assert names == [f"doc_{i:03d}.pdf" for i in range(1, 6)]


def test_every_n_chunks_pages(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)
    output = tmp_path / "out.zip"

    result = processor.process(output, input_path=source, mode="every_n", every_n=3)

    # 10 pages in chunks of 3 -> 3 + 3 + 3 + 1
    assert result.file_count == 4


def test_every_n_last_chunk_holds_remainder(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)
    output = tmp_path / "out.zip"

    processor.process(output, input_path=source, mode="every_n", every_n=3)

    with zipfile.ZipFile(output) as archive:
        archive.extractall(tmp_path / "parts")
    parts = sorted((tmp_path / "parts").iterdir())
    assert [len(PdfReader(p).pages) for p in parts] == [3, 3, 3, 1]


def test_staging_dir_is_cleaned_up(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=4)
    output = tmp_path / "out.zip"

    processor.process(output, input_path=source, mode="every_page")

    assert not (tmp_path / "_parts").exists()


def test_rejects_page_out_of_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)

    with pytest.raises(ValidationError, match="Page 9 does not exist"):
        processor.process(tmp_path / "o.pdf", input_path=source, mode="ranges", pages="9")


def test_rejects_backwards_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)

    with pytest.raises(ValidationError, match="backwards"):
        processor.process(
            tmp_path / "o.pdf", input_path=source, mode="ranges", pages="7-2"
        )


def test_rejects_garbage_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)

    with pytest.raises(ValidationError, match="not a valid page or range"):
        processor.process(
            tmp_path / "o.pdf", input_path=source, mode="ranges", pages="abc"
        )


def test_rejects_empty_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=10)

    with pytest.raises(ValidationError, match="Enter which pages"):
        processor.process(tmp_path / "o.pdf", input_path=source, mode="ranges", pages="")


def test_rejects_every_n_not_smaller_than_document(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)

    with pytest.raises(ValidationError, match="must be less than"):
        processor.process(tmp_path / "o.zip", input_path=source, mode="every_n", every_n=5)


def test_rejects_zero_every_n(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)

    with pytest.raises(ValidationError, match="1 or more"):
        processor.process(tmp_path / "o.zip", input_path=source, mode="every_n", every_n=0)


def test_rejects_unknown_mode(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=5)

    with pytest.raises(ValidationError, match="Unknown split mode"):
        processor.process(tmp_path / "o.zip", input_path=source, mode="sideways")


def test_rejects_encrypted_input(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=3, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        processor.process(
            tmp_path / "o.pdf", input_path=source, mode="ranges", pages="1"
        )


def test_no_output_left_behind_on_failure(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    with pytest.raises(ValidationError):
        processor.process(output, input_path=source, mode="ranges", pages="99")

    assert not output.exists()


def test_handles_hundred_page_document(make_pdf, tmp_path: Path):
    source = make_pdf("big.pdf", pages=100)
    output = tmp_path / "out.zip"

    result = processor.process(output, input_path=source, mode="every_page")

    assert result.file_count == 100
