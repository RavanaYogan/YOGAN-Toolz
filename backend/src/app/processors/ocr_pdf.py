"""OCR PDF. Libraries: pypdfium2 renders, RapidOCR reads, reportlab draws, pypdf merges.

Each scanned page gets an invisible text layer (render mode 3) on top, so it can be
searched and copied while its original images and drawing stay exactly as they were.
"""

import io
import logging
import re
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image
from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from pypdf.generic import RectangleObject
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from app.config import settings
from app.processors.base import Outcome, PDFProcessor
from app.processors.pdf_to_image import _PDFIUM_LOCK
from app.services.ocr_service import RecognisedLine, ocr_engine
from app.services.overlay_service import open_readable
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

RENDER_DPI = 300
#: Caps the render of an oversized page (posters, drawings); A3 at 300 DPI fits.
MAX_RENDER_SIDE_PIXELS = 5000
#: Default page cap in hosted mode when YOGAN_OCR_MAX_PAGES is unset.
HOSTED_MAX_PAGES = 30
OVERLAY_FONT = "Helvetica"
#: A detected box is padded around the glyphs: size the font to most of its height
#: and sit the baseline a little above its bottom edge, where descenders end.
FONT_HEIGHT_SHARE = 0.85
BASELINE_LIFT_SHARE = 0.2
INVISIBLE_TEXT_MODE = 3
#: A vertical gap taller than this share of the line above starts a new paragraph.
PARAGRAPH_GAP_SHARE = 0.8
MARKDOWN_BLOCK_START = re.compile(r"^(#|>|[-*+]\s|\d+[.)]\s|```|---|===)")


class OCRPDFProcessor(PDFProcessor):
    name = "ocr_pdf"

    def _run(
        self, output_path: Path, *, input_path: Path, skip_text_pages: bool = True
    ) -> Outcome:
        reader = open_readable(input_path, "running OCR")
        page_count = len(reader.pages)

        with _PDFIUM_LOCK:
            try:
                document = pdfium.PdfDocument(input_path)
            except pdfium.PdfiumError as exc:
                raise ValidationError("This PDF could not be read.") from exc
        try:
            target_indices = self._pick_pages(document, page_count, skip_text_pages)
            writer = PdfWriter(clone_from=reader)
            recognised_line_count = 0
            page_sections = []
            for page_index in range(page_count):
                if page_index not in target_indices:
                    with _PDFIUM_LOCK:
                        existing_text = _page_text(document, page_index)
                    page_sections.append(
                        _page_markdown(page_index, existing_text.splitlines())
                    )
                    continue
                with _PDFIUM_LOCK:
                    page_image = _render_page(document, page_index)
                try:
                    recognised_lines = ocr_engine.recognise_lines(page_image)
                    _lay_text_layer(
                        writer.pages[page_index], page_image, recognised_lines
                    )
                finally:
                    page_image.close()
                recognised_line_count += len(recognised_lines)
                page_sections.append(
                    _page_markdown(page_index, _paragraph_lines(recognised_lines))
                )
        finally:
            with _PDFIUM_LOCK:
                document.close()

        with output_path.open("wb") as sink:
            writer.write(sink)

        skipped_count = page_count - len(target_indices)
        logger.info(
            "Text layer added",
            extra={
                "operation": self.name,
                "pages_recognised": len(target_indices),
                "pages_skipped": skipped_count,
                "lines": recognised_line_count,
            },
        )
        return Outcome(
            expected_pages=page_count,
            details={
                "Pages recognised": f"{len(target_indices)} of {page_count}",
                "Pages skipped (already searchable)": skipped_count,
                "Lines found": recognised_line_count,
            },
            text="\n\n".join(page_sections) + "\n",
        )

    def _pick_pages(
        self, document: pdfium.PdfDocument, page_count: int, skip_text_pages: bool
    ) -> list[int]:
        """The pages to recognise, refusing a run with nothing to do or too much."""
        if skip_text_pages:
            with _PDFIUM_LOCK:
                target_indices = [
                    page_index
                    for page_index in range(page_count)
                    if not _has_text_layer(document, page_index)
                ]
            if not target_indices:
                raise ValidationError(
                    "Every page in this PDF already has searchable text. "
                    "Turn off 'Skip pages that already have text' to OCR them anyway."
                )
        else:
            target_indices = list(range(page_count))

        page_limit = _page_limit()
        if page_limit is not None and len(target_indices) > page_limit:
            raise ValidationError(
                f"This PDF has {len(target_indices)} pages to recognise, more than "
                f"the {page_limit} allowed per run here. Split it into parts first."
            )
        return target_indices


def _page_limit() -> int | None:
    if settings.ocr_max_pages is not None:
        return settings.ocr_max_pages
    return HOSTED_MAX_PAGES if settings.auth_required else None


def _has_text_layer(document: pdfium.PdfDocument, page_index: int) -> bool:
    return bool(_page_text(document, page_index).strip())


def _page_text(document: pdfium.PdfDocument, page_index: int) -> str:
    """The text a page already carries, empty for a pure scan."""
    page = document[page_index]
    try:
        text_page = page.get_textpage()
        try:
            return text_page.get_text_range()
        finally:
            text_page.close()
    finally:
        page.close()


def _paragraph_lines(recognised_lines: list[RecognisedLine]) -> list[str]:
    """Recognised lines in reading order, with an empty line where a wider gap starts a paragraph."""
    paragraph_lines: list[str] = []
    previous_line = None
    for line in recognised_lines:
        if previous_line is not None:
            previous_height = previous_line.bottom - previous_line.top
            if line.top - previous_line.bottom > previous_height * PARAGRAPH_GAP_SHARE:
                paragraph_lines.append("")
        paragraph_lines.append(line.text)
        previous_line = line
    return paragraph_lines


def _page_markdown(page_index: int, page_lines: list[str]) -> str:
    """One page as a Markdown section: a heading, then its lines, block markers escaped."""
    body_lines = [_escape_line_start(line.rstrip()) for line in page_lines]
    body = "\n".join(body_lines).strip("\n")
    while "\n\n\n" in body:
        body = body.replace("\n\n\n", "\n\n")
    return f"## Page {page_index + 1}\n\n{body or '_No text found on this page._'}"


def _escape_line_start(line: str) -> str:
    """Keep a line that opens like Markdown syntax (#, -, 1., >) reading as plain text."""
    stripped = line.lstrip()
    if MARKDOWN_BLOCK_START.match(stripped):
        return "\\" + stripped
    return stripped


def _render_page(document: pdfium.PdfDocument, page_index: int) -> Image.Image:
    """Render one page as it is seen, /Rotate applied, in greyscale."""
    page = document[page_index]
    try:
        longest_side_points = max(page.get_size())
        scale = min(RENDER_DPI / 72, MAX_RENDER_SIDE_PIXELS / longest_side_points)
        bitmap = page.render(scale=scale, grayscale=True)
        return bitmap.to_pil().convert("L")
    finally:
        page.close()


def _lay_text_layer(
    page: PageObject, page_image: Image.Image, recognised_lines: list[RecognisedLine]
) -> None:
    """Merge one invisible line of text per recognised line onto the page, in place."""
    if not recognised_lines:
        return
    crop_box = page.cropbox
    box_width, box_height = float(crop_box.width), float(crop_box.height)
    rotation = page.rotation % 360
    seen_width, seen_height = (
        (box_height, box_width) if rotation in (90, 270) else (box_width, box_height)
    )
    pixels_per_point_x = page_image.width / seen_width
    pixels_per_point_y = page_image.height / seen_height

    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=(seen_width, seen_height))
    for line in recognised_lines:
        left = line.left / pixels_per_point_x
        right = line.right / pixels_per_point_x
        line_height = (line.bottom - line.top) / pixels_per_point_y
        bottom = seen_height - line.bottom / pixels_per_point_y
        font_size = max(line_height * FONT_HEIGHT_SHARE, 1.0)
        natural_width = stringWidth(line.text, OVERLAY_FONT, font_size)
        text_object = canvas.beginText()
        text_object.setTextRenderMode(INVISIBLE_TEXT_MODE)
        text_object.setFont(OVERLAY_FONT, font_size)
        if natural_width > 0:
            text_object.setHorizScale(100 * (right - left) / natural_width)
        text_object.setTextOrigin(left, bottom + line_height * BASELINE_LIFT_SHARE)
        text_object.textLine(line.text)
        canvas.drawText(text_object)
    canvas.save()

    overlay = PdfReader(buffer).pages[0]
    page.merge_transformed_page(
        overlay, _seen_to_page_space(rotation, box_width, box_height, crop_box)
    )


def _seen_to_page_space(
    rotation: int, box_width: float, box_height: float, crop_box: RectangleObject
) -> Transformation:
    """Map points on the page as seen (rotated, crop box at 0,0) into its own space."""
    turn = Transformation().rotate(rotation)
    if rotation == 90:
        turn = turn.translate(box_width, 0)
    elif rotation == 180:
        turn = turn.translate(box_width, box_height)
    elif rotation == 270:
        turn = turn.translate(0, box_height)
    return turn.translate(float(crop_box.left), float(crop_box.bottom))


ocr_pdf_processor = OCRPDFProcessor()
