"""CSV to PDF. Library: reportlab (platypus tables), with the vendored DejaVu fonts.

Reads a comma, semicolon, tab or pipe separated file and draws it as a table.
Cells wrap inside their column, the header row repeats on every page, and wide
tables turn the page to landscape when orientation is auto.
"""

import csv
import io
import logging
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle
from reportlab.platypus.doctemplate import LayoutError

from app.processors.base import Outcome, PDFProcessor
from app.services import font_service
from app.services.text_service import decode_text
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

PAGE_SIZES_PT = {"a4": (595.28, 841.89), "letter": (612.0, 792.0)}
ORIENTATIONS = ("auto", "portrait", "landscape")
DELIMITERS = ",;\t|"
MAX_ROWS = 20_000
MAX_COLUMNS = 40
#: Auto orientation turns to landscape above this many columns.
LANDSCAPE_FROM_COLUMNS = 6
MARGIN_PT = 36
FONT_SIZE = 8
CELL_PADDING = 3
#: Rows sampled to size the columns. The rest wrap to fit.
WIDTH_SAMPLE_ROWS = 200
#: No column is sized wider than this share of the line before scaling.
MAX_COLUMN_SHARE = 0.4
HEADER_FILL = colors.HexColor("#eeeeee")
GRID_COLOR = colors.HexColor("#999999")


def read_rows(text: str) -> list[list[str]]:
    """Parse CSV text, sniffing the delimiter, and pad rows to one width."""
    sample = text[:20_000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=DELIMITERS)
    except csv.Error:
        dialect = csv.excel
    rows = [
        row
        for row in csv.reader(io.StringIO(text), dialect)
        if any(cell.strip() for cell in row)
    ]
    if not rows:
        raise ValidationError("The CSV file has no rows.")
    if len(rows) > MAX_ROWS:
        raise ValidationError(f"CSV to PDF takes at most {MAX_ROWS:,} rows.")
    width = max(len(row) for row in rows)
    if width > MAX_COLUMNS:
        raise ValidationError(f"CSV to PDF takes at most {MAX_COLUMNS} columns.")
    return [row + [""] * (width - len(row)) for row in rows]


def column_widths(rows: list[list[str]], usable_width: float) -> list[float]:
    """Size columns by their sampled content, then scale them to fill the line."""
    font = font_service.SANS
    natural = []
    for column in range(len(rows[0])):
        widest = max(
            stringWidth(row[column], font, FONT_SIZE) for row in rows[:WIDTH_SAMPLE_ROWS]
        )
        natural.append(
            min(widest + 2 * CELL_PADDING, usable_width * MAX_COLUMN_SHARE) or FONT_SIZE
        )
    scale = usable_width / sum(natural)
    return [width * scale for width in natural]


class CSVToPDFProcessor(PDFProcessor):
    name = "csv_to_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        page_size: str = "a4",
        orientation: str = "auto",
        header: bool = True,
    ) -> Outcome:
        if page_size not in PAGE_SIZES_PT:
            raise ValidationError(f"Unknown page size. Use {' or '.join(PAGE_SIZES_PT)}.")
        if orientation not in ORIENTATIONS:
            raise ValidationError(f"Unknown orientation. Use one of: {', '.join(ORIENTATIONS)}.")

        text, _ = decode_text(input_path)
        rows = read_rows(text)
        column_count = len(rows[0])

        font_service.register_fonts()
        short_side, long_side = PAGE_SIZES_PT[page_size]
        landscape = orientation == "landscape" or (
            orientation == "auto" and column_count > LANDSCAPE_FROM_COLUMNS
        )
        page = (long_side, short_side) if landscape else (short_side, long_side)
        usable_width = page[0] - 2 * MARGIN_PT

        body_style = ParagraphStyle(
            "cell", fontName=font_service.SANS, fontSize=FONT_SIZE, leading=FONT_SIZE * 1.2
        )
        header_style = ParagraphStyle("header", parent=body_style, fontName=font_service.SANS_BOLD)
        cells = [
            [
                Paragraph(escape(value), header_style if header and index == 0 else body_style)
                for value in row
            ]
            for index, row in enumerate(rows)
        ]

        table = LongTable(
            cells,
            colWidths=column_widths(rows, usable_width),
            repeatRows=1 if header else 0,
        )
        style = [
            ("GRID", (0, 0), (-1, -1), 0.4, GRID_COLOR),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("RIGHTPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("TOPPADDING", (0, 0), (-1, -1), CELL_PADDING / 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), CELL_PADDING / 2),
        ]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), HEADER_FILL))
        table.setStyle(TableStyle(style))

        page_numbers = []
        document = SimpleDocTemplate(
            str(output_path),
            pagesize=page,
            leftMargin=MARGIN_PT,
            rightMargin=MARGIN_PT,
            topMargin=MARGIN_PT,
            bottomMargin=MARGIN_PT,
            title=input_path.stem,
        )
        try:
            document.build(
                [table],
                onFirstPage=lambda canvas, _: page_numbers.append(canvas.getPageNumber()),
                onLaterPages=lambda canvas, _: page_numbers.append(canvas.getPageNumber()),
            )
        except LayoutError as exc:
            raise ValidationError(
                "A row is too long to fit on one page. Split long cells and try again."
            ) from exc

        data_rows = len(rows) - (1 if header else 0)
        logger.info(
            "Table laid out",
            extra={"event": "csv_to_pdf.succeeded", "operation": self.name, "rows": data_rows},
        )
        return Outcome(
            expected_pages=len(page_numbers),
            details={"Rows": data_rows, "Columns": column_count, "Pages": len(page_numbers)},
        )


csv_to_pdf_processor = CSVToPDFProcessor()
