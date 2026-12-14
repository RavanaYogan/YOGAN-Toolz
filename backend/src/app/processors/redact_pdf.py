"""Redact PDF. Libraries: pypdfium2 (PDFium) finds and renders, Pillow blacks out, pypdf joins.

Real redaction, not a black box drawn on top: every page with something to hide
is rendered to an image, the areas are filled black in the pixels, and the page
is replaced by that image. The hidden text is gone from the file, not covered.
Other pages are copied untouched. Document info, bookmarks and form fields are
dropped, since they can repeat what was redacted.

Areas come from boxes the user drew (fractions of the page as it is seen, top-left
origin) and from every match of the words or phrases they typed.
"""

import io
import logging
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from PIL import ImageDraw
from pypdf import PdfReader, PdfWriter

from app.processors.base import Outcome, PDFProcessor
from app.processors.pdf_to_image import _PDFIUM_LOCK
from app.services.overlay_service import open_readable
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

RENDER_DPI = 200
JPEG_QUALITY = 88
MAX_BOXES = 1000
MAX_TERMS = 50
MAX_TERM_LENGTH = 200
#: Redacted pages are rendered, so a huge selection would take minutes.
MAX_REDACTED_PAGES = 300
#: Extra margin around every area, as a share of the page, so no anti-aliased
#: edge of a glyph survives.
PADDING = 0.002


@dataclass(frozen=True)
class Box:
    """An area to black out: a 1-based page and fractions of the seen page."""

    page: int
    x: float
    y: float
    width: float
    height: float


def _to_seen(
    left: float, bottom: float, right: float, top: float, cropbox: tuple, rotation: int
) -> tuple[float, float, float, float]:
    """Map a PDF-space rectangle to (x, y, width, height) fractions of the page as seen."""
    box_left, box_bottom, box_right, box_top = cropbox
    width, height = box_right - box_left, box_top - box_bottom
    corners = []
    for point_x, point_y in ((left, top), (right, bottom)):
        unrotated_x = (point_x - box_left) / width
        unrotated_y = (box_top - point_y) / height
        if rotation == 90:
            seen = (1 - unrotated_y, unrotated_x)
        elif rotation == 180:
            seen = (1 - unrotated_x, 1 - unrotated_y)
        elif rotation == 270:
            seen = (unrotated_y, 1 - unrotated_x)
        else:
            seen = (unrotated_x, unrotated_y)
        corners.append(seen)
    xs = [corner[0] for corner in corners]
    ys = [corner[1] for corner in corners]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def find_terms(page: pdfium.PdfPage, terms: list[str], match_case: bool) -> list[tuple]:
    """Every match of every term on the page, as seen-page fraction rectangles."""
    cropbox = page.get_cropbox()
    rotation = page.get_rotation() % 360
    textpage = page.get_textpage()
    areas = []
    try:
        for term in terms:
            searcher = textpage.search(term, match_case=match_case)
            while occurrence := searcher.get_next():
                index, count = occurrence
                for rect_index in range(textpage.count_rects(index, count)):
                    areas.append(_to_seen(*textpage.get_rect(rect_index), cropbox, rotation))
            searcher.close()
    finally:
        textpage.close()
    return areas


def _render_redacted(page: pdfium.PdfPage, areas: list[tuple]) -> bytes:
    """Render a page, fill the areas black, and return it as a one-page PDF."""
    bitmap = page.render(scale=RENDER_DPI / 72)
    image = bitmap.to_pil().convert("RGB")
    bitmap.close()
    draw = ImageDraw.Draw(image)
    for x, y, width, height in areas:
        draw.rectangle(
            [
                (x - PADDING) * image.width,
                (y - PADDING) * image.height,
                (x + width + PADDING) * image.width,
                (y + height + PADDING) * image.height,
            ],
            fill="black",
        )
    buffer = io.BytesIO()
    image.save(buffer, "PDF", resolution=float(RENDER_DPI), quality=JPEG_QUALITY)
    image.close()
    return buffer.getvalue()


class RedactPDFProcessor(PDFProcessor):
    name = "redact_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        boxes: list[Box] | None = None,
        terms: list[str] | None = None,
        match_case: bool = False,
    ) -> Outcome:
        boxes = boxes or []
        terms = [term.strip() for term in terms or [] if term.strip()]
        if not boxes and not terms:
            raise ValidationError("Draw a box or enter a word to redact.")
        if len(boxes) > MAX_BOXES:
            raise ValidationError(f"Redact PDF takes at most {MAX_BOXES} boxes.")
        if len(terms) > MAX_TERMS or any(len(term) > MAX_TERM_LENGTH for term in terms):
            raise ValidationError(
                f"Enter at most {MAX_TERMS} words or phrases, "
                f"each up to {MAX_TERM_LENGTH} characters."
            )

        reader = open_readable(input_path, "redacting")
        page_count = len(reader.pages)
        areas: dict[int, list[tuple]] = defaultdict(list)
        for box in boxes:
            if not 1 <= box.page <= page_count:
                raise ValidationError(
                    f"Page {box.page} does not exist. The PDF has {page_count} pages."
                )
            areas[box.page - 1].append((box.x, box.y, box.width, box.height))

        with _PDFIUM_LOCK:
            try:
                document = pdfium.PdfDocument(input_path)
            except pdfium.PdfiumError as exc:
                raise ValidationError("This PDF could not be read.") from exc
        try:
            match_count = 0
            if terms:
                for index in range(page_count):
                    with _PDFIUM_LOCK:
                        page = document[index]
                        try:
                            matches = find_terms(page, terms, match_case)
                        finally:
                            page.close()
                    match_count += len(matches)
                    areas[index].extend(matches)

            redacted_indices = sorted(index for index, page_areas in areas.items() if page_areas)
            if not redacted_indices:
                raise ValidationError("None of the words were found in the PDF.")
            if len(redacted_indices) > MAX_REDACTED_PAGES:
                raise ValidationError(f"Redact PDF can redact at most {MAX_REDACTED_PAGES} pages.")

            replacements = {}
            for index in redacted_indices:
                # The lock is taken per page so a long run never blocks other PDFium work.
                with _PDFIUM_LOCK:
                    page = document[index]
                    try:
                        replacements[index] = _render_redacted(page, areas[index])
                    finally:
                        page.close()
        finally:
            with _PDFIUM_LOCK:
                document.close()

        writer = PdfWriter()
        for index, page in enumerate(reader.pages):
            if index in replacements:
                writer.add_page(PdfReader(io.BytesIO(replacements[index])).pages[0])
            else:
                writer.add_page(page)
        with output_path.open("wb") as sink:
            writer.write(sink)

        logger.info(
            "PDF redacted",
            extra={
                "event": "redact.succeeded",
                "operation": self.name,
                "pages": len(redacted_indices),
                "areas": sum(len(areas[index]) for index in redacted_indices),
            },
        )
        details = {
            "Redacted pages": len(redacted_indices),
            "Areas blacked out": sum(len(areas[index]) for index in redacted_indices),
        }
        if terms:
            details["Word matches"] = match_count
        return Outcome(expected_pages=page_count, details=details)


redact_pdf_processor = RedactPDFProcessor()
