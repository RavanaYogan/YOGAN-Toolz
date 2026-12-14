"""TXT to PDF. Library: reportlab, with the vendored DejaVu fonts.

Lays plain text out on pages, keeping every line break and blank line. Long lines
wrap at word boundaries, and a word wider than the page breaks mid-word. A form
feed character starts a new page, as on a line printer.
"""

import logging
from pathlib import Path

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from app.processors.base import Outcome, PDFProcessor
from app.services import font_service
from app.services.text_service import decode_text
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

PAGE_SIZES_PT = {"a4": (595.28, 841.89), "letter": (612.0, 792.0)}
FONTS = {"sans": font_service.SANS, "mono": font_service.MONO}
FONT_SIZE_RANGE = (6, 24)
MARGIN_PT = 54
LINE_SPACING = 1.3
TAB_WIDTH = 4


def _split_long_word(word: str, font: str, size: float, width: float) -> list[str]:
    """Break a word wider than the line into pieces that fit."""
    pieces, current = [], ""
    for character in word:
        if current and stringWidth(current + character, font, size) > width:
            pieces.append(current)
            current = character
        else:
            current += character
    if current:
        pieces.append(current)
    return pieces


def wrap_line(line: str, font: str, size: float, width: float) -> list[str]:
    """Wrap one source line into display lines no wider than `width` points."""
    if stringWidth(line, font, size) <= width:
        return [line]

    wrapped, current = [], ""
    # Split on single spaces so runs of spaces (indentation, columns) survive.
    for word in line.split(" "):
        candidate = f"{current} {word}" if current else word
        if stringWidth(candidate, font, size) <= width:
            current = candidate
            continue
        if current:
            wrapped.append(current)
        if stringWidth(word, font, size) <= width:
            current = word
        else:
            *full_pieces, current = _split_long_word(word, font, size, width)
            wrapped.extend(full_pieces)
    wrapped.append(current)
    return wrapped


class TXTToPDFProcessor(PDFProcessor):
    name = "txt_to_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        page_size: str = "a4",
        font: str = "sans",
        font_size: float = 11,
    ) -> Outcome:
        if page_size not in PAGE_SIZES_PT:
            raise ValidationError(f"Unknown page size. Use {' or '.join(PAGE_SIZES_PT)}.")
        if font not in FONTS:
            raise ValidationError(f"Unknown font. Use {' or '.join(FONTS)}.")
        if not FONT_SIZE_RANGE[0] <= font_size <= FONT_SIZE_RANGE[1]:
            raise ValidationError(
                f"Font size must be between {FONT_SIZE_RANGE[0]} and {FONT_SIZE_RANGE[1]}."
            )

        text, encoding = decode_text(input_path)
        font_service.register_fonts()
        font_name = FONTS[font]
        page_width, page_height = PAGE_SIZES_PT[page_size]
        line_width = page_width - 2 * MARGIN_PT
        line_height = font_size * LINE_SPACING
        top = page_height - MARGIN_PT - font_size
        bottom = MARGIN_PT

        canvas = Canvas(str(output_path), pagesize=(page_width, page_height))
        canvas.setTitle(input_path.stem)
        page_count = 1
        cursor = top

        def new_page() -> None:
            nonlocal page_count, cursor
            canvas.showPage()
            page_count += 1
            cursor = top

        normalized = (
            text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(TAB_WIDTH)
        ).rstrip("\n\f")
        for block_index, block in enumerate(normalized.split("\f")):
            if block_index:
                new_page()
            for source_line in block.split("\n"):
                for display_line in wrap_line(source_line, font_name, font_size, line_width):
                    if cursor < bottom:
                        new_page()
                    canvas.setFont(font_name, font_size)
                    canvas.drawString(MARGIN_PT, cursor, display_line)
                    cursor -= line_height
        canvas.save()

        logger.info(
            "Text laid out",
            extra={
                "event": "txt_to_pdf.succeeded",
                "operation": self.name,
                "page_count": page_count,
            },
        )
        return Outcome(
            expected_pages=page_count,
            details={"Pages": page_count, "Encoding": encoding},
        )


txt_to_pdf_processor = TXTToPDFProcessor()
