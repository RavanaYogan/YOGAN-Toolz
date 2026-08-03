"""Tests for Rotate, Unlock and Protect."""

from pathlib import Path

import pikepdf
import pytest
from pypdf import PdfReader

from app.processors.protect_pdf import ProtectPDFProcessor
from app.processors.rotate_pdf import RotatePDFProcessor
from app.processors.unlock_pdf import UnlockPDFProcessor
from app.services.validation_service import ValidationError

rotator = RotatePDFProcessor()
unlocker = UnlockPDFProcessor()
protector = ProtectPDFProcessor()

PASSWORD = "correct horse battery staple"


def _rotations(path: Path) -> list[int]:
    return [page.get("/Rotate", 0) for page in PdfReader(path).pages]


# --- Rotate ---


def test_rotates_every_page_by_default(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    result = rotator.process(output, input_path=source, rotation=90)

    assert result.page_count == 3
    assert _rotations(output) == [90, 90, 90]


def test_rotates_only_selected_pages(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=4)
    output = tmp_path / "out.pdf"

    result = rotator.process(output, input_path=source, rotation=180, pages="2-3")

    assert _rotations(output) == [0, 180, 180, 0]
    assert result.details == {"Rotated": "2 of 4 pages"}


@pytest.mark.parametrize("angle", [90, 180, 270])
def test_each_angle_is_applied(make_pdf, tmp_path: Path, angle):
    source = make_pdf("doc.pdf", pages=1)
    output = tmp_path / f"out{angle}.pdf"

    rotator.process(output, input_path=source, rotation=angle)

    assert _rotations(output) == [angle]


def test_rotation_accumulates_on_an_already_rotated_page(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)
    once = tmp_path / "once.pdf"
    twice = tmp_path / "twice.pdf"

    rotator.process(once, input_path=source, rotation=90)
    rotator.process(twice, input_path=once, rotation=90)

    # Two "rotate right" clicks land at 180, not back at 90.
    assert _rotations(twice) == [180]


def test_rejects_bad_angle(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="Rotation must be one of"):
        rotator.process(tmp_path / "o.pdf", input_path=source, rotation=45)


def test_rotate_rejects_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="password protected"):
        rotator.process(tmp_path / "o.pdf", input_path=source, rotation=90)


def test_rotate_rejects_page_out_of_range(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=2)

    with pytest.raises(ValidationError, match="does not exist"):
        rotator.process(tmp_path / "o.pdf", input_path=source, rotation=90, pages="9")


# --- Protect ---


def test_protect_produces_an_encrypted_file(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    result = protector.process(output, input_path=source, password=PASSWORD)

    assert PdfReader(output).is_encrypted
    assert result.details["Protected"] == "AES-256"


def test_protected_file_opens_with_the_password(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=3)
    output = tmp_path / "out.pdf"

    protector.process(output, input_path=source, password=PASSWORD)

    with pikepdf.open(output, password=PASSWORD) as pdf:
        assert len(pdf.pages) == 3


def test_protected_file_refuses_the_wrong_password(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)
    output = tmp_path / "out.pdf"

    protector.process(output, input_path=source, password=PASSWORD)

    with pytest.raises(pikepdf.PasswordError):
        pikepdf.open(output, password="wrong")


def test_protect_uses_aes_256(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)
    output = tmp_path / "out.pdf"

    protector.process(output, input_path=source, password=PASSWORD)

    with pikepdf.open(output, password=PASSWORD) as pdf:
        assert pdf.encryption.bits == 256
        # aesv3 is the AES-256 method; R=6 is the revision that uses it.
        assert pdf.encryption.stream_method.name == "aesv3"
        assert pdf.encryption.string_method.name == "aesv3"
        assert pdf.encryption.R == 6


def test_protect_rejects_short_password(make_pdf, tmp_path: Path):
    source = make_pdf("doc.pdf", pages=1)

    with pytest.raises(ValidationError, match="at least 4 characters"):
        protector.process(tmp_path / "o.pdf", input_path=source, password="ab")


def test_protect_rejects_already_encrypted(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="already password protected"):
        protector.process(tmp_path / "o.pdf", input_path=source, password=PASSWORD)


# --- Unlock ---


def test_unlock_removes_encryption(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=3, password="secret")
    output = tmp_path / "out.pdf"

    result = unlocker.process(output, input_path=source, password="secret")

    assert result.page_count == 3
    assert not PdfReader(output).is_encrypted


def test_unlock_rejects_wrong_password(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError, match="did not open this PDF"):
        unlocker.process(tmp_path / "o.pdf", input_path=source, password="guess")


def test_unlock_error_never_reveals_the_password(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")

    with pytest.raises(ValidationError) as caught:
        unlocker.process(tmp_path / "o.pdf", input_path=source, password="guess")

    message = str(caught.value)
    assert "secret" not in message
    assert "guess" not in message


def test_unlock_leaves_no_output_on_wrong_password(make_pdf, tmp_path: Path):
    source = make_pdf("locked.pdf", pages=1, password="secret")
    output = tmp_path / "out.pdf"

    with pytest.raises(ValidationError):
        unlocker.process(output, input_path=source, password="guess")

    assert not output.exists()


def test_protect_then_unlock_round_trips(make_labelled_pdf, read_labels, tmp_path: Path):
    source = make_labelled_pdf("doc.pdf", pages=3)
    locked = tmp_path / "locked.pdf"
    opened = tmp_path / "opened.pdf"

    protector.process(locked, input_path=source, password=PASSWORD)
    unlocker.process(opened, input_path=locked, password=PASSWORD)

    assert not PdfReader(opened).is_encrypted
    assert read_labels(opened) == ["PAGE 1", "PAGE 2", "PAGE 3"]


def test_passwords_never_reach_the_logs(make_pdf, tmp_path: Path, caplog):
    """Protect and Unlock must not leak the password into any log record."""
    import logging

    caplog.set_level(logging.DEBUG)
    source = make_pdf("doc.pdf", pages=1)
    locked = tmp_path / "locked.pdf"

    protector.process(locked, input_path=source, password=PASSWORD)
    unlocker.process(tmp_path / "opened.pdf", input_path=locked, password=PASSWORD)
    with pytest.raises(ValidationError):
        unlocker.process(tmp_path / "no.pdf", input_path=locked, password="wrongpass")

    blob = "\n".join(
        [record.getMessage() for record in caplog.records]
        + [str(record.__dict__) for record in caplog.records]
    )
    assert PASSWORD not in blob
    assert "wrongpass" not in blob
