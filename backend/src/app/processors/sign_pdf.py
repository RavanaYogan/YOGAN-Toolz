"""Sign PDF. Libraries: reportlab draws the signature image, pypdf lays it on.

Places a signature picture (drawn, typed or uploaded in the browser, sent as a
transparent PNG) on the pages and spots the user chose. Positions arrive as
fractions of the page as it is seen, top-left origin, so they hold on any page
size. The signature becomes page content, so it prints and cannot be dragged off.
"""

import logging
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from app.processors.base import Outcome, PDFProcessor
from app.services import image_service
from app.services.overlay_service import open_readable, stamp_pages
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

MAX_PLACEMENTS = 500
#: Signature pictures larger than this are scaled down before stamping.
MAX_SIGNATURE_PIXELS = 4_000_000


@dataclass(frozen=True)
class Placement:
    """Where one signature goes: a 1-based page and fractions of the seen page."""

    page: int
    x: float
    y: float
    width: float


class SignPDFProcessor(PDFProcessor):
    name = "sign_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        signature_path: Path,
        placements: list[Placement],
    ) -> Outcome:
        if not placements:
            raise ValidationError("Place the signature on at least one page.")
        if len(placements) > MAX_PLACEMENTS:
            raise ValidationError(f"A signature can be placed at most {MAX_PLACEMENTS} times.")

        reader = open_readable(input_path, "signing")
        page_count = len(reader.pages)
        by_page: dict[int, list[Placement]] = defaultdict(list)
        for placement in placements:
            if not 1 <= placement.page <= page_count:
                raise ValidationError(
                    f"Page {placement.page} does not exist. The PDF has {page_count} pages."
                )
            by_page[placement.page - 1].append(placement)

        signature = image_service.load(signature_path)
        try:
            if signature.width * signature.height > MAX_SIGNATURE_PIXELS:
                signature.thumbnail((2000, 2000))
            aspect = signature.height / signature.width
            picture = ImageReader(signature.convert("RGBA"))
        finally:
            signature.close()

        targets = sorted(by_page)

        def draw(canvas: Canvas, width: float, height: float, ordinal: int) -> None:
            for placement in by_page[targets[ordinal]]:
                drawn_width = placement.width * width
                drawn_height = drawn_width * aspect
                canvas.drawImage(
                    picture,
                    placement.x * width,
                    height - placement.y * height - drawn_height,
                    width=drawn_width,
                    height=drawn_height,
                    mask="auto",
                )

        stamp_pages(reader, output_path, targets, draw)

        logger.info(
            "PDF signed",
            extra={"event": "sign.succeeded", "operation": self.name, "pages": len(targets)},
        )
        return Outcome(
            expected_pages=page_count,
            details={"Signed pages": len(targets), "Signatures": len(placements)},
        )


sign_pdf_processor = SignPDFProcessor()
