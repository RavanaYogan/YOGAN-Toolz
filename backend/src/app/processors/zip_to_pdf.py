"""ZIP to PDF. Libraries: Pillow lays out images, pypdf joins pages.

Turns every image and PDF inside a ZIP into one PDF, in natural file-name order
(page2 before page10), folders included. Other files, hidden files and macOS
metadata are skipped and counted. Entries are read with size limits, so a ZIP
bomb cannot fill the disk.
"""

import logging
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

from app.processors.base import Outcome, PDFProcessor
from app.services import image_service
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

IMAGE_SUFFIXES = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif",
}
PDF_SUFFIX = ".pdf"
MAX_ENTRIES = 300
MAX_ENTRY_BYTES = 100 * 1024 * 1024
MAX_TOTAL_BYTES = 500 * 1024 * 1024
#: Resolution images are laid out at, as in JPG to PDF.
OUTPUT_DPI = 150
COPY_CHUNK = 1024 * 1024

_DIGITS = re.compile(r"(\d+)")


def natural_key(name: str) -> list:
    """Sort key that orders 'page2' before 'page10'."""
    return [int(part) if part.isdigit() else part.lower() for part in _DIGITS.split(name)]


def _is_skipped_path(name: str) -> bool:
    parts = PurePosixPath(name).parts
    return any(part == "__MACOSX" or part.startswith(".") for part in parts)


class _TooLarge(Exception):
    """An entry or the archive as a whole decompressed past its limit."""


def _extract(
    archive: zipfile.ZipFile, info: zipfile.ZipInfo, target: Path, budget: int
) -> int:
    """Copy one entry to `target`, stopping at the entry and remaining-total limits."""
    limit = min(MAX_ENTRY_BYTES, budget)
    written = 0
    with archive.open(info) as source, target.open("wb") as sink:
        while chunk := source.read(COPY_CHUNK):
            written += len(chunk)
            if written > limit:
                raise _TooLarge(info.filename)
            sink.write(chunk)
    return written


def _image_to_pdf(image_path: Path, pdf_path: Path) -> None:
    try:
        image = image_service.load(image_path)
    except Image.DecompressionBombError as exc:
        raise ValidationError("Image is too large to read.") from exc
    try:
        image_service.check_pixel_budget(image.width, image.height)
        page = image.convert("RGB")
        page.save(pdf_path, "PDF", resolution=float(OUTPUT_DPI))
        page.close()
    finally:
        image.close()


class ZipToPDFProcessor(PDFProcessor):
    name = "zip_to_pdf"

    def _run(self, output_path: Path, *, input_path: Path) -> Outcome:
        try:
            archive = zipfile.ZipFile(input_path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise ValidationError("File is not a readable ZIP archive.") from exc

        with archive, tempfile.TemporaryDirectory(dir=output_path.parent) as scratch:
            entries = sorted(
                (info for info in archive.infolist() if not info.is_dir()),
                key=lambda info: natural_key(info.filename),
            )
            if len(entries) > MAX_ENTRIES:
                raise ValidationError(f"ZIP to PDF takes at most {MAX_ENTRIES} files.")

            writer = PdfWriter()
            counts = {"Images": 0, "PDFs": 0, "Skipped": 0}
            budget = MAX_TOTAL_BYTES
            for index, info in enumerate(entries):
                suffix = PurePosixPath(info.filename).suffix.lower()
                if _is_skipped_path(info.filename) or (
                    suffix not in IMAGE_SUFFIXES and suffix != PDF_SUFFIX
                ):
                    counts["Skipped"] += 1
                    continue
                if info.flag_bits & 0x1:
                    raise ValidationError("Password protected ZIP files are not supported.")

                # The entry's own name never touches the disk: no path traversal.
                extracted = Path(scratch) / f"{index}{suffix}"
                try:
                    budget -= _extract(archive, info, extracted, budget)
                except _TooLarge as exc:
                    raise ValidationError(
                        "The ZIP unpacks to more than "
                        f"{MAX_TOTAL_BYTES // (1024 * 1024)} MB, or one file inside is over "
                        f"{MAX_ENTRY_BYTES // (1024 * 1024)} MB."
                    ) from exc
                except (zipfile.BadZipFile, OSError, EOFError) as exc:
                    raise ValidationError(
                        f"'{info.filename}' in the ZIP is damaged and could not be read."
                    ) from exc

                if suffix == PDF_SUFFIX:
                    if not self._append_pdf(writer, extracted):
                        counts["Skipped"] += 1
                        continue
                    counts["PDFs"] += 1
                else:
                    page_path = extracted.with_suffix(".page.pdf")
                    try:
                        _image_to_pdf(extracted, page_path)
                    except ValidationError:
                        counts["Skipped"] += 1
                        continue
                    writer.append(str(page_path))
                    counts["Images"] += 1
                extracted.unlink(missing_ok=True)

            if not counts["Images"] and not counts["PDFs"]:
                raise ValidationError("The ZIP has no images or PDFs to convert.")

            page_count = len(writer.pages)
            with output_path.open("wb") as sink:
                writer.write(sink)
            writer.close()

        logger.info(
            "ZIP converted",
            extra={
                "event": "zip_to_pdf.succeeded",
                "operation": self.name,
                "page_count": page_count,
            },
        )
        return Outcome(expected_pages=page_count, details={**counts, "Pages": page_count})

    def _append_pdf(self, writer: PdfWriter, path: Path) -> bool:
        """Append a PDF's pages. False for one that is encrypted or unreadable."""
        try:
            reader = PdfReader(path)
            if reader.is_encrypted and not reader.decrypt(""):
                return False
            writer.append(reader)
        except (PdfReadError, OSError, ValueError):
            return False
        return True


zip_to_pdf_processor = ZipToPDFProcessor()
