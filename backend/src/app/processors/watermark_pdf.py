"""Add watermark. Library: PyMuPDF.

Stamps text diagonally (or at a chosen angle) across each selected page, with
adjustable opacity. Drawn as real page content so it survives flattening.
"""

import logging
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.services.page_selection import parse_page_selection
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

MAX_TEXT_LEN = 120


class WatermarkPDFProcessor(PDFProcessor):
    name = "watermark_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        text: str,
        opacity: float = 0.15,
        rotation: int = 45,
        font_size: int = 48,
        pages: str | None = None,
    ) -> Outcome:
        import fitz

        text = (text or "").strip()
        if not text:
            raise ValidationError("Enter the watermark text.")
        if len(text) > MAX_TEXT_LEN:
            raise ValidationError(f"Watermark text must be {MAX_TEXT_LEN} characters or fewer.")
        if not 0.01 <= opacity <= 1.0:
            raise ValidationError("Opacity must be between 0.01 and 1.")
        if not -180 <= rotation <= 180:
            raise ValidationError("Rotation must be between -180 and 180 degrees.")
        if not 6 <= font_size <= 200:
            raise ValidationError("Font size must be between 6 and 200.")

        doc = fitz.open(input_path)
        try:
            if doc.needs_pass:
                raise ValidationError(
                    "This PDF is password protected. Unlock it before watermarking."
                )
            page_count = doc.page_count
            targets = (
                set(parse_page_selection(pages, page_count))
                if pages
                else set(range(page_count))
            )

            for index in targets:
                page = doc.load_page(index)
                # morph rotates the text about the page centre.
                centre = fitz.Point(page.rect.width / 2, page.rect.height / 2)
                page.insert_text(
                    fitz.Point(page.rect.width * 0.12, page.rect.height / 2),
                    text,
                    fontsize=font_size,
                    color=(0.5, 0.5, 0.5),
                    fill_opacity=opacity,
                    rotate=0,
                    morph=(centre, fitz.Matrix(rotation)),
                )
            doc.save(output_path, garbage=3, deflate=True)
        finally:
            doc.close()

        return Outcome(
            expected_pages=page_count,
            details={"Watermarked": f"{len(targets)} of {page_count} pages"},
        )


watermark_pdf_processor = WatermarkPDFProcessor()
