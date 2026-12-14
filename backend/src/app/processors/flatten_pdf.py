"""Flatten PDF. Library: pikepdf (qpdf).

Bakes form fields and annotations (comments, highlights, stamps, signatures) into
the page content, so they print as seen and can no longer be edited or removed.
Form fields first get appearance streams, so a filled value is drawn even when
the filling app left it to the viewer. An annotation with no appearance of its
own has nothing to draw, so it is left in place and counted.
"""

import logging
from pathlib import Path

import pikepdf

from app.processors.base import Outcome, PDFProcessor
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)


def _count_annotations(pdf: pikepdf.Pdf) -> int:
    return sum(len(page.obj.get("/Annots", [])) for page in pdf.pages)


class FlattenPDFProcessor(PDFProcessor):
    name = "flatten_pdf"

    def _run(self, output_path: Path, *, input_path: Path) -> Outcome:
        try:
            with pikepdf.open(input_path) as pdf:
                page_count = len(pdf.pages)
                annotation_count = _count_annotations(pdf)
                form = pdf.Root.get("/AcroForm")
                field_count = len(form.get("/Fields", [])) if form is not None else 0

                if annotation_count:
                    if field_count:
                        pdf.generate_appearance_streams()
                    pdf.flatten_annotations(mode="all")
                if "/AcroForm" in pdf.Root:
                    del pdf.Root["/AcroForm"]

                remaining = _count_annotations(pdf)
                pdf.save(output_path)
        except pikepdf.PasswordError as exc:
            raise ValidationError(
                "This PDF is password protected. Unlock it before flattening."
            ) from exc
        except pikepdf.PdfError as exc:
            raise ValidationError("This PDF could not be read.") from exc

        flattened = annotation_count - remaining
        logger.info(
            "PDF flattened",
            extra={
                "event": "flatten.succeeded",
                "operation": self.name,
                "page_count": page_count,
                "flattened": flattened,
            },
        )
        details = {"Flattened": flattened, "Form fields": field_count}
        if remaining:
            details["Left as is"] = remaining
        if not annotation_count:
            details["Note"] = "Nothing to flatten: the PDF has no form fields or annotations."
        return Outcome(expected_pages=page_count, details=details)


flatten_pdf_processor = FlattenPDFProcessor()
