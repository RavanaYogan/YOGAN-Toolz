"""PDF to PDF/A. Library: ocrmypdf, which drives ghostscript for the conversion.

PDF/A is the archival standard: fonts must be embedded and colour must be
device-independent, so the file renders the same decades from now.

OCR is switched off here (tesseract_timeout=0) — this tool converts, it does not
add a text layer. Use OCR PDF for that.
"""

import logging
from pathlib import Path

import ocrmypdf
from ocrmypdf.exceptions import (
    ColorConversionNeededError,
    EncryptedPdfError,
    InputFileError,
    MissingDependencyError,
    NonEmbeddedFontsError,
)
from pypdf import PdfReader

from app.processors.base import Outcome, PDFProcessor
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: User-facing variant -> ocrmypdf output_type.
VARIANTS = {
    "pdfa-1": "pdfa-1",
    "pdfa-2": "pdfa-2",
    "pdfa-3": "pdfa-3",
}


class PDFToPDFAProcessor(PDFProcessor):
    name = "pdf_to_pdfa"

    def _run(
        self, output_path: Path, *, input_path: Path, variant: str = "pdfa-2"
    ) -> Outcome:
        if variant not in VARIANTS:
            raise ValidationError(
                f"Unknown PDF/A variant. Use one of: {', '.join(VARIANTS)}."
            )

        reader = PdfReader(input_path)
        if reader.is_encrypted and reader.decrypt("") == 0:
            raise ValidationError(
                "This PDF is password protected. Unlock it before converting."
            )
        page_count = len(reader.pages)

        try:
            ocrmypdf.ocr(
                input_path,
                output_path,
                output_type=VARIANTS[variant],
                # 0 disables OCR: this tool only converts.
                tesseract_timeout=0,
                skip_text=True,
                progress_bar=False,
            )
        except EncryptedPdfError as exc:
            raise ValidationError(
                "This PDF is password protected. Unlock it before converting."
            ) from exc
        except NonEmbeddedFontsError as exc:
            raise ValidationError(
                "This PDF uses fonts that are not embedded, so it cannot meet the "
                "PDF/A standard."
            ) from exc
        except ColorConversionNeededError as exc:
            raise ValidationError(
                "This PDF needs a colour conversion that could change its "
                "appearance, so it was not converted."
            ) from exc
        except InputFileError as exc:
            raise ValidationError("This PDF could not be read.") from exc
        except MissingDependencyError as exc:
            # An operator problem, not a user mistake: surfaces as a 500.
            logger.exception("PDF/A dependency missing", extra={"operation": self.name})
            raise RuntimeError(
                "PDF/A conversion is unavailable: ghostscript is not installed."
            ) from exc

        return Outcome(
            expected_pages=page_count,
            details={"Standard": variant.upper().replace("PDFA", "PDF/A")},
        )


pdf_to_pdfa_processor = PDFToPDFAProcessor()
