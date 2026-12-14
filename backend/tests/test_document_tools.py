"""TXT, CSV and ZIP to PDF, PDF to PPT and Flatten PDF: processors and endpoints."""

import io
import zipfile
from pathlib import Path

import pikepdf
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import FreeText
from reportlab.pdfgen.canvas import Canvas

from app.main import app
from app.processors import zip_to_pdf
from app.processors.csv_to_pdf import csv_to_pdf_processor
from app.processors.flatten_pdf import flatten_pdf_processor
from app.processors.pdf_to_ppt import EMU_PER_POINT, pdf_to_ppt_processor, slide_size
from app.processors.txt_to_pdf import txt_to_pdf_processor, wrap_line
from app.processors.zip_to_pdf import natural_key, zip_to_pdf_processor
from app.services import font_service
from app.services.validation_service import ValidationError


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, name: str, data: bytes, kind: str):
    return client.post(
        f"/api/v1/files/upload?kind={kind}", files={"file": (name, data)}
    )


def _labelled_pdf_bytes(labels: list[str], size=(595, 842)) -> bytes:
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=size)
    for label in labels:
        canvas.setFont("Helvetica", 24)
        canvas.drawString(72, size[1] - 96, label)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _png_bytes(size=(300, 200), color=(200, 30, 30)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG")
    return buffer.getvalue()


def _zip_bytes(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


# TXT to PDF


def test_wrap_line_keeps_short_lines_and_breaks_long_words():
    font_service.register_fonts()
    assert wrap_line("short", font_service.SANS, 11, 400) == ["short"]
    pieces = wrap_line("x" * 300, font_service.SANS, 11, 200)
    assert len(pieces) > 1
    assert "".join(pieces) == "x" * 300


def test_txt_keeps_lines_in_order_with_unicode(tmp_path, page_texts):
    source = tmp_path / "notes.txt"
    source.write_text("First line\nПривет мир\nΕλληνικά ✓\n\nLast line\n", encoding="utf-8")
    output = tmp_path / "out.pdf"

    result = txt_to_pdf_processor.process(output, input_path=source)

    text = page_texts(output)[0]
    assert result.page_count == 1
    assert text.index("First line") < text.index("Привет мир") < text.index("Last line")
    assert "Ελληνικά" in text


def test_txt_form_feed_starts_a_new_page(tmp_path, page_texts):
    source = tmp_path / "pages.txt"
    source.write_text("PAGE ONE\fPAGE TWO\f", encoding="utf-8")
    output = tmp_path / "out.pdf"

    result = txt_to_pdf_processor.process(output, input_path=source)

    assert result.page_count == 2
    assert [text.strip() for text in page_texts(output)] == ["PAGE ONE", "PAGE TWO"]


def test_txt_long_text_flows_onto_more_pages(tmp_path):
    source = tmp_path / "long.txt"
    source.write_text("\n".join(f"line {number}" for number in range(400)), encoding="utf-8")

    result = txt_to_pdf_processor.process(tmp_path / "out.pdf", input_path=source)

    assert result.page_count > 3


def test_txt_reads_windows_encodings(tmp_path, page_texts):
    legacy = tmp_path / "legacy.txt"
    legacy.write_bytes("Café über".encode("cp1252"))
    utf16 = tmp_path / "utf16.txt"
    utf16.write_bytes("Wide text".encode("utf-16"))

    txt_to_pdf_processor.process(tmp_path / "a.pdf", input_path=legacy)
    result = txt_to_pdf_processor.process(tmp_path / "b.pdf", input_path=utf16)

    assert "Café über" in page_texts(tmp_path / "a.pdf")[0]
    assert result.details["Encoding"] == "UTF-16"


def test_txt_endpoint_and_binary_upload_refused(client):
    upload = _upload(client, "notes.txt", b"Hello\nWorld\n", "text")
    assert upload.status_code == 200
    assert upload.json()["details"]["lines"] == "2"

    response = client.post(
        "/api/v1/tools/txt-to-pdf",
        json={"file_id": upload.json()["file_id"], "font": "mono", "page_size": "letter"},
    )
    assert response.status_code == 200
    assert response.json()["filename"] == "notes.pdf"

    binary = _upload(client, "image.txt", b"\x89PNG\x00\x00binary", "text")
    assert binary.status_code == 400


def test_txt_endpoint_rejects_a_pdf_upload_and_bad_size(client):
    pdf = _upload(client, "doc.pdf", _labelled_pdf_bytes(["A"]), "pdf").json()
    response = client.post("/api/v1/tools/txt-to-pdf", json={"file_id": pdf["file_id"]})
    assert response.status_code == 400

    text = _upload(client, "notes.txt", b"Hello", "text").json()
    response = client.post(
        "/api/v1/tools/txt-to-pdf", json={"file_id": text["file_id"], "font_size": 99}
    )
    assert response.status_code == 422


# CSV to PDF


def test_csv_header_repeats_on_every_page(tmp_path, page_texts):
    source = tmp_path / "people.csv"
    rows = "".join(f"Person {number},City {number}\n" for number in range(300))
    source.write_text("NameHeader,CityHeader\n" + rows, encoding="utf-8")
    output = tmp_path / "out.pdf"

    result = csv_to_pdf_processor.process(output, input_path=source)

    texts = page_texts(output)
    assert result.page_count == len(texts) > 1
    assert all("NameHeader" in text for text in texts)
    assert result.details["Rows"] == 300


def test_csv_sniffs_semicolons_and_quoted_cells(tmp_path, page_texts):
    source = tmp_path / "data.csv"
    source.write_text('a;b\n"x; y";2\n', encoding="utf-8")
    output = tmp_path / "out.pdf"

    result = csv_to_pdf_processor.process(output, input_path=source, header=False)

    assert result.details["Columns"] == 2
    assert "x; y" in page_texts(output)[0]


def test_csv_wide_table_turns_landscape(tmp_path):
    source = tmp_path / "wide.csv"
    source.write_text(",".join(f"c{number}" for number in range(10)) + "\n", encoding="utf-8")
    output = tmp_path / "out.pdf"

    csv_to_pdf_processor.process(output, input_path=source)

    box = PdfReader(output).pages[0].mediabox
    assert float(box.width) > float(box.height)


def test_csv_markup_in_cells_is_drawn_as_text(tmp_path, page_texts):
    source = tmp_path / "markup.csv"
    source.write_text("a,b\n<b>bold</b>,x & y\n", encoding="utf-8")
    output = tmp_path / "out.pdf"

    csv_to_pdf_processor.process(output, input_path=source)

    # Narrow columns wrap the cells, so line breaks are dropped before comparing.
    text = page_texts(output)[0].replace("\r\n", "").replace("\n", "")
    assert "<b>bold</b>" in text
    assert "x & y" in text


def test_csv_with_no_rows_is_refused(tmp_path):
    source = tmp_path / "blank.csv"
    source.write_text("\n , \n", encoding="utf-8")
    with pytest.raises(ValidationError):
        csv_to_pdf_processor.process(tmp_path / "out.pdf", input_path=source)


# ZIP to PDF


def test_natural_key_orders_numbers_by_value():
    names = ["page10.png", "page2.png", "page1.png"]
    assert sorted(names, key=natural_key) == ["page1.png", "page2.png", "page10.png"]


def test_zip_joins_pdfs_and_images_in_natural_order(tmp_path, read_labels):
    archive = tmp_path / "bundle.zip"
    archive.write_bytes(
        _zip_bytes(
            {
                "part10.pdf": _labelled_pdf_bytes(["TEN"]),
                "part2.pdf": _labelled_pdf_bytes(["TWO"]),
                "part1.pdf": _labelled_pdf_bytes(["ONE"]),
                "zphoto.png": _png_bytes(),
                "notes.md": b"skipped",
                "__MACOSX/._part1.pdf": b"junk",
            }
        )
    )
    output = tmp_path / "out.pdf"

    result = zip_to_pdf_processor.process(output, input_path=archive)

    assert result.page_count == 4
    assert read_labels(output)[:3] == ["ONE", "TWO", "TEN"]
    assert result.details["Images"] == 1
    assert result.details["PDFs"] == 3
    assert result.details["Skipped"] == 2


def test_zip_entry_names_never_reach_the_disk(tmp_path):
    archive = tmp_path / "evil.zip"
    archive.write_bytes(_zip_bytes({"/tmp/escape.pdf": _labelled_pdf_bytes(["X"])}))

    result_dir = tmp_path / "results" / "entry"
    result_dir.mkdir(parents=True)

    result = zip_to_pdf_processor.process(result_dir / "out.pdf", input_path=archive)

    assert result.page_count == 1
    assert not (tmp_path / "results" / "escape.pdf").exists()
    assert not Path("/tmp/escape.pdf").exists()


def test_zip_skips_an_encrypted_pdf(tmp_path):
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret")
    locked = io.BytesIO()
    writer.write(locked)
    archive = tmp_path / "mixed.zip"
    archive.write_bytes(
        _zip_bytes({"locked.pdf": locked.getvalue(), "open.pdf": _labelled_pdf_bytes(["OK"])})
    )

    result = zip_to_pdf_processor.process(tmp_path / "out.pdf", input_path=archive)

    assert result.page_count == 1
    assert result.details["Skipped"] == 1


def test_zip_without_images_or_pdfs_is_refused(tmp_path):
    archive = tmp_path / "text.zip"
    archive.write_bytes(_zip_bytes({"a.txt": b"hello"}))
    with pytest.raises(ValidationError, match="no images or PDFs"):
        zip_to_pdf_processor.process(tmp_path / "out.pdf", input_path=archive)


def test_zip_that_unpacks_too_large_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(zip_to_pdf, "MAX_TOTAL_BYTES", 1000)
    archive = tmp_path / "bomb.zip"
    archive.write_bytes(_zip_bytes({"big.pdf": b"%PDF-" + b"0" * 50_000}))
    with pytest.raises(ValidationError, match="unpacks to more than"):
        zip_to_pdf_processor.process(tmp_path / "out.pdf", input_path=archive)


def test_zip_endpoint(client):
    upload = _upload(
        client, "bundle.zip", _zip_bytes({"a.png": _png_bytes(), "b.png": _png_bytes()}), "zip"
    )
    assert upload.status_code == 200
    assert upload.json()["details"]["files"] == "2"

    response = client.post("/api/v1/tools/zip-to-pdf", json={"file_id": upload.json()["file_id"]})
    assert response.status_code == 200
    assert response.json()["page_count"] == 2

    assert _upload(client, "fake.zip", b"PK not really", "zip").status_code == 400


# PDF to PPT


def test_slide_size_stays_inside_powerpoint_limits():
    assert slide_size(595, 842) == (595 * EMU_PER_POINT, 842 * EMU_PER_POINT)
    width, height = slide_size(10_000, 5_000)
    assert width == 56 * 72 * EMU_PER_POINT
    assert height == 28 * 72 * EMU_PER_POINT
    assert slide_size(10, 10) == (72 * EMU_PER_POINT, 72 * EMU_PER_POINT)


def test_pdf_to_ppt_makes_one_slide_per_page(tmp_path):
    source = tmp_path / "deck.pdf"
    source.write_bytes(_labelled_pdf_bytes(["A", "B", "C"], size=(842, 595)))
    output = tmp_path / "deck.pptx"

    result = pdf_to_ppt_processor.process(output, input_path=source)

    presentation = Presentation(str(output))
    assert result.page_count == 3
    assert len(presentation.slides) == 3
    assert presentation.slide_width == 842 * EMU_PER_POINT
    assert all(len(slide.shapes) == 1 for slide in presentation.slides)


def test_pdf_to_ppt_endpoint_and_locked_pdf(client, make_pdf):
    with make_pdf("doc.pdf", pages=2).open("rb") as handle:
        stored = client.post(
            "/api/v1/files/upload", files={"file": ("doc.pdf", handle, "application/pdf")}
        ).json()
    body = client.post("/api/v1/tools/pdf-to-ppt", json={"file_id": stored["file_id"]}).json()
    assert body["filename"] == "doc.pptx"
    download = client.get(f"/api/v1/results/{body['result_id']}/download")
    assert download.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.presentationml"
    )

    with make_pdf("locked.pdf", pages=1, password="pw").open("rb") as handle:
        locked = client.post(
            "/api/v1/files/upload", files={"file": ("locked.pdf", handle, "application/pdf")}
        ).json()
    response = client.post("/api/v1/tools/pdf-to-ppt", json={"file_id": locked["file_id"]})
    assert response.status_code == 400


# Flatten PDF


def _form_pdf(path: Path, value: str) -> Path:
    canvas = Canvas(str(path), pagesize=(595, 842))
    canvas.acroForm.textfield(
        name="full_name", value=value, x=72, y=700, width=300, height=24, fontName="Helvetica"
    )
    canvas.showPage()
    canvas.save()
    return path


def test_flatten_bakes_form_values_into_the_page(tmp_path, page_texts):
    source = _form_pdf(tmp_path / "form.pdf", "Ada Lovelace")
    output = tmp_path / "flat.pdf"

    result = flatten_pdf_processor.process(output, input_path=source)

    with pikepdf.open(output) as pdf:
        assert "/AcroForm" not in pdf.Root
        assert "/Annots" not in pdf.pages[0].obj or len(pdf.pages[0].obj.Annots) == 0
    assert "Ada Lovelace" in page_texts(output)[0]
    assert result.details["Form fields"] == 1
    assert result.details["Flattened"] == 1


def _annotated_pdf(path: Path, with_appearance: bool) -> Path:
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.add_annotation(0, FreeText(text="Reviewed", rect=(50, 700, 250, 740)))
    with path.open("wb") as sink:
        writer.write(sink)
    if with_appearance:
        with pikepdf.open(path, allow_overwriting_input=True) as pdf:
            appearance = pikepdf.Stream(pdf, b"0 0 1 rg 0 0 200 40 re f")
            appearance["/Type"] = pikepdf.Name.XObject
            appearance["/Subtype"] = pikepdf.Name.Form
            appearance["/BBox"] = [0, 0, 200, 40]
            pdf.pages[0].obj.Annots[0]["/AP"] = pikepdf.Dictionary(N=appearance)
            pdf.save(path)
    return path


def test_flatten_bakes_annotations(tmp_path):
    source = _annotated_pdf(tmp_path / "annotated.pdf", with_appearance=True)
    output = tmp_path / "flat.pdf"

    result = flatten_pdf_processor.process(output, input_path=source)

    with pikepdf.open(output) as pdf:
        assert len(pdf.pages[0].obj.get("/Annots", [])) == 0
        drawn = [xobject.read_bytes() for xobject in pdf.pages[0].Resources.XObject.values()]
        assert any(b"200 40 re" in stream for stream in drawn)
    assert result.details["Flattened"] == 1


def test_flatten_reports_annotations_with_nothing_to_draw(tmp_path):
    source = _annotated_pdf(tmp_path / "bare.pdf", with_appearance=False)

    result = flatten_pdf_processor.process(tmp_path / "flat.pdf", input_path=source)

    assert result.details["Flattened"] == 0
    assert result.details["Left as is"] == 1


def test_flatten_endpoint_reports_when_there_is_nothing_to_do(client, make_pdf):
    with make_pdf("plain.pdf", pages=2).open("rb") as handle:
        stored = client.post(
            "/api/v1/files/upload", files={"file": ("plain.pdf", handle, "application/pdf")}
        ).json()
    body = client.post("/api/v1/tools/flatten", json={"file_id": stored["file_id"]}).json()
    assert body["page_count"] == 2
    assert body["details"]["Flattened"] == 0
    assert "Nothing to flatten" in body["details"]["Note"]
