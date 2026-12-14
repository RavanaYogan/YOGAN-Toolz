"""Plain-text decoding shared by the text upload check and TXT and CSV to PDF.

Files from Windows editors arrive as UTF-8 with a BOM, UTF-16 or cp1252, so each
is tried in turn. Binary data (a NUL byte in a non-UTF-16 file) is refused.
"""

import codecs
from pathlib import Path

from app.services.validation_service import ValidationError

#: Largest text file the text tools take. About 2,500 A4 pages of prose.
MAX_TEXT_BYTES = 5 * 1024 * 1024

_UTF16_BOMS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)


def decode_text(path: Path) -> tuple[str, str]:
    """Return (text, encoding name) for a plain-text file, or raise ValidationError."""
    if not path.is_file() or path.stat().st_size == 0:
        raise ValidationError("File is empty or missing.")
    if path.stat().st_size > MAX_TEXT_BYTES:
        raise ValidationError(
            f"Text files are limited to {MAX_TEXT_BYTES // (1024 * 1024)} MB."
        )

    raw = path.read_bytes()
    if raw.startswith(_UTF16_BOMS):
        try:
            return raw.decode("utf-16"), "UTF-16"
        except UnicodeDecodeError as exc:
            raise ValidationError("File is not readable text.") from exc

    if b"\x00" in raw:
        raise ValidationError("File is not plain text.")
    try:
        return raw.decode("utf-8-sig"), "UTF-8"
    except UnicodeDecodeError:
        # Legacy Windows text. cp1252 leaves five bytes undefined, so a file that
        # still fails is not text at all.
        try:
            return raw.decode("cp1252"), "Windows-1252"
        except UnicodeDecodeError as exc:
            raise ValidationError("File is not readable text.") from exc
