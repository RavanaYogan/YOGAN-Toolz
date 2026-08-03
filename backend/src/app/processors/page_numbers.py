"""Add page numbers. Library: PyMuPDF.

Stamps a running number at a chosen corner or centre. The starting number and
page range are configurable, so a document that begins on "3" can say so.
"""

import logging
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.services.page_selection import parse_page_selection
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

POSITIONS = (
    "top-left",
    "top-center",
    "top-right",
    "bottom-left",
    "bottom-center",
    "bottom-right",
)
MARGIN = 32  # points from the page edge


class PageNumbersProcessor(PDFProcessor):
    name = "page_numbers"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        position: str = "bottom-center",
        start_number: int = 1,
        font_size: int = 11,
        pages: str | None = None,
    ) -> Outcome:
        import fitz

        if position not in POSITIONS:
            raise ValidationError(
                f"Unknown position. Use one of: {', '.join(POSITIONS)}."
            )
        if start_number < 0:
            raise ValidationError("Starting number cannot be negative.")
        if not 6 <= font_size <= 72:
            raise ValidationError("Font size must be between 6 and 72.")

        doc = fitz.open(input_path)
        try:
            if doc.needs_pass:
                raise ValidationError(
                    "This PDF is password protected. Unlock it before numbering."
                )
            page_count = doc.page_count
            targets = (
                parse_page_selection(pages, page_count)
                if pages
                else list(range(page_count))
            )

            for ordinal, index in enumerate(targets):
                page = doc.load_page(index)
                label = str(start_number + ordinal)
                point = self._anchor(page.rect, position, len(label), font_size)
                page.insert_text(
                    point, label, fontsize=font_size, color=(0, 0, 0)
                )
            doc.save(output_path, garbage=3, deflate=True)
        finally:
            doc.close()

        return Outcome(
            expected_pages=page_count,
            details={"Numbered": f"{len(targets)} of {page_count} pages"},
        )

    def _anchor(self, rect, position: str, label_len: int, font_size: int):
        import fitz

        vertical, horizontal = position.split("-")
        # Rough glyph width for centering/right alignment.
        text_width = label_len * font_size * 0.5

        if horizontal == "left":
            x = MARGIN
        elif horizontal == "right":
            x = rect.width - MARGIN - text_width
        else:
            x = rect.width / 2 - text_width / 2

        # insert_text places the text baseline at y.
        y = MARGIN + font_size if vertical == "top" else rect.height - MARGIN
        return fitz.Point(x, y)


page_numbers_processor = PageNumbersProcessor()
