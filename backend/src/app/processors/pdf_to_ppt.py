"""PDF to PPT. Libraries: pypdfium2 (PDFium) renders, python-pptx writes.

Each page becomes one slide holding a picture of the page, so the slides look
exactly like the PDF. Text on the slides is part of the picture and cannot be
edited. The slide size follows the first page; other pages are fitted and
centred on their slide.
"""

import io
import logging
from pathlib import Path

import pypdfium2 as pdfium
from pptx import Presentation
from pptx.util import Emu

from app.processors.base import Outcome, PDFProcessor
from app.processors.pdf_to_image import _PDFIUM_LOCK
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

MAX_PAGES = 300
RENDER_DPI = 150
#: Longest rendered side in pixels, so a poster-sized page stays a sane size.
MAX_RENDER_PIXELS = 2400
JPEG_QUALITY = 85
EMU_PER_POINT = 12700
#: Blank layout in python-pptx's default template.
BLANK_LAYOUT = 6
#: PowerPoint's slide size limits: 1 to 56 inches a side.
MIN_SLIDE_POINTS = 72
MAX_SLIDE_POINTS = 56 * 72


def slide_size(page_width: float, page_height: float) -> tuple[int, int]:
    """Slide size in EMU for a page, scaled into PowerPoint's allowed range."""
    scale = min(1.0, MAX_SLIDE_POINTS / max(page_width, page_height))
    width = max(page_width * scale, MIN_SLIDE_POINTS)
    height = max(page_height * scale, MIN_SLIDE_POINTS)
    return round(width * EMU_PER_POINT), round(height * EMU_PER_POINT)


def _render_page(page: pdfium.PdfPage) -> bytes:
    width, height = page.get_size()
    scale = min(RENDER_DPI / 72, MAX_RENDER_PIXELS / max(width, height))
    bitmap = page.render(scale=scale)
    image = bitmap.to_pil().convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=JPEG_QUALITY, optimize=True)
    image.close()
    bitmap.close()
    return buffer.getvalue()


class PDFToPPTProcessor(PDFProcessor):
    name = "pdf_to_ppt"

    def _run(self, output_path: Path, *, input_path: Path) -> Outcome:
        try:
            with _PDFIUM_LOCK:
                document = pdfium.PdfDocument(input_path)
        except pdfium.PdfiumError as exc:
            if "password" in str(exc).lower():
                raise ValidationError(
                    "This PDF is password protected. Unlock it before converting."
                ) from exc
            raise ValidationError("This PDF could not be read.") from exc

        try:
            page_count = len(document)
            if page_count > MAX_PAGES:
                raise ValidationError(f"PDF to PPT takes at most {MAX_PAGES} pages.")

            presentation = Presentation()
            with _PDFIUM_LOCK:
                slide_emu = slide_size(*document[0].get_size())
            presentation.slide_width, presentation.slide_height = (Emu(side) for side in slide_emu)
            slide_width, slide_height = presentation.slide_width, presentation.slide_height

            for index in range(page_count):
                # PDFium is not thread-safe; the lock is taken per page so a long
                # run never blocks other PDFium work for minutes.
                with _PDFIUM_LOCK:
                    page = document[index]
                    try:
                        page_width, page_height = page.get_size()
                        picture = _render_page(page)
                    finally:
                        page.close()

                fit = min(slide_width / page_width, slide_height / page_height)
                width, height = round(page_width * fit), round(page_height * fit)
                slide = presentation.slides.add_slide(presentation.slide_layouts[BLANK_LAYOUT])
                slide.shapes.add_picture(
                    io.BytesIO(picture),
                    Emu((slide_width - width) // 2),
                    Emu((slide_height - height) // 2),
                    Emu(width),
                    Emu(height),
                )
            presentation.save(str(output_path))
        finally:
            with _PDFIUM_LOCK:
                document.close()

        logger.info(
            "Slides written",
            extra={
                "event": "pdf_to_ppt.succeeded",
                "operation": self.name,
                "page_count": page_count,
            },
        )
        return Outcome(expected_pages=page_count, details={"Slides": page_count})


pdf_to_ppt_processor = PDFToPPTProcessor()
