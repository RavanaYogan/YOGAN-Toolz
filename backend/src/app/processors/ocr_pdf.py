"""OCR PDF. Library: ocrmypdf, which drives tesseract and ghostscript.

Adds an invisible text layer over the page images so the document becomes
searchable without changing how it looks.
"""

import logging
from pathlib import Path

import ocrmypdf
from ocrmypdf.exceptions import (
    EncryptedPdfError,
    PriorOcrFoundError,
    TaggedPDFError,
)

from app.processors.base import Outcome, PDFProcessor
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: Long documents are slow: OCR runs tesseract once per page.
MAX_PAGES = 200


class OCRPDFProcessor(PDFProcessor):
    name = "ocr_pdf"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        language: str = "eng",
        force: bool = False,
        deskew: bool = True,
    ) -> Outcome:
        from pypdf import PdfReader

        reader = PdfReader(input_path)
        if reader.is_encrypted and reader.decrypt("") == 0:
            raise ValidationError(
                "This PDF is password protected. Unlock it before running OCR."
            )
        page_count = len(reader.pages)
        if page_count > MAX_PAGES:
            raise ValidationError(
                f"OCR is limited to {MAX_PAGES} pages. This document has {page_count}."
            )

        try:
            ocrmypdf.ocr(
                input_path,
                output_path,
                # ocrmypdf takes an iterable of language codes, not a string.
                language=[language],
                deskew=deskew,
                # force: re-OCR pages that already carry text.
                # skip_text: leave those pages alone instead of failing.
                force_ocr=force,
                skip_text=not force,
                progress_bar=False,
            )
        except PriorOcrFoundError as exc:
            raise ValidationError(
                "This PDF already contains text. Tick 'Force OCR' to redo it anyway."
            ) from exc
        except EncryptedPdfError as exc:
            raise ValidationError(
                "This PDF is password protected. Unlock it before running OCR."
            ) from exc
        except TaggedPDFError as exc:
            raise ValidationError(
                "This PDF already has a text layer and does not need OCR."
            ) from exc
        except ocrmypdf.exceptions.MissingDependencyError as exc:
            # Surfaces as a 500: an operator problem, not a user mistake.
            logger.exception("OCR dependency missing", extra={"operation": self.name})
            raise RuntimeError(
                "OCR is unavailable: tesseract or ghostscript is not installed."
            ) from exc
        except ocrmypdf.exceptions.UnsupportedImageFormatError as exc:
            raise ValidationError(
                "This PDF contains an image format OCR cannot read."
            ) from exc

        return Outcome(expected_pages=page_count, details={"Language": language})


ocr_pdf_processor = OCRPDFProcessor()
