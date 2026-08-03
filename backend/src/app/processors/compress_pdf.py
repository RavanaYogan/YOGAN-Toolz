"""Compress PDF. Library: PyMuPDF for image recompression, pikepdf (qpdf) for structure.

qpdf recompresses streams and drops redundancy losslessly, which is most of the
win on text-heavy files. Scans are mostly one large image per page, so the
balanced and maximum levels first re-encode images at a lower DPI — that is
where the real savings are, and where quality is traded away.
"""

import logging
from pathlib import Path

import pikepdf

from app.processors.base import Outcome, PDFProcessor
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: level -> image recompression settings; None means "leave images untouched".
LEVELS: dict[str, dict[str, int] | None] = {
    "low": None,
    "balanced": {"dpi_threshold": 200, "dpi_target": 150, "quality": 75},
    "maximum": {"dpi_threshold": 120, "dpi_target": 96, "quality": 50},
}


class CompressPDFProcessor(PDFProcessor):
    name = "compress_pdf"

    def _run(
        self, output_path: Path, *, input_path: Path, level: str = "balanced"
    ) -> Outcome:
        if level not in LEVELS:
            raise ValidationError(
                f"Unknown compression level. Use one of: {', '.join(LEVELS)}."
            )

        original_size = input_path.stat().st_size
        image_settings = LEVELS[level]

        source = input_path
        staged: Path | None = None
        if image_settings is not None:
            staged = output_path.parent / f"_images_{output_path.name}"
            if self._recompress_images(input_path, staged, image_settings):
                source = staged
            else:
                staged.unlink(missing_ok=True)
                staged = None

        try:
            with pikepdf.open(source) as pdf:
                page_count = len(pdf.pages)
                pdf.save(
                    output_path,
                    compress_streams=True,
                    object_stream_mode=pikepdf.ObjectStreamMode.generate,
                    linearize=True,
                )
        except pikepdf.PasswordError as exc:
            raise ValidationError(
                "This PDF is password protected. Unlock it before compressing."
            ) from exc
        except pikepdf.PdfError as exc:
            raise ValidationError("This PDF could not be read.") from exc
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)

        new_size = output_path.stat().st_size
        # Compressing an already-optimised file can inflate it. Keep the smaller one.
        if new_size >= original_size:
            output_path.write_bytes(input_path.read_bytes())
            new_size = original_size

        saved = original_size - new_size
        percent = (saved / original_size * 100) if original_size else 0.0

        return Outcome(
            expected_pages=page_count,
            details={
                "Original size": _human(original_size),
                "Compressed size": _human(new_size),
                "Saved": f"{percent:.1f}%",
            },
        )

    def _recompress_images(
        self, source: Path, target: Path, settings: dict[str, int]
    ) -> bool:
        """Downsample embedded images via PyMuPDF. False if it produced nothing."""
        import fitz

        try:
            with fitz.open(source) as doc:
                if doc.needs_pass:
                    raise ValidationError(
                        "This PDF is password protected. Unlock it before compressing."
                    )
                doc.rewrite_images(**settings)
                doc.save(target, garbage=4, deflate=True)
        except ValidationError:
            raise
        except Exception:
            # A file we cannot rewrite still deserves the lossless qpdf pass.
            logger.warning(
                "Image recompression skipped; using lossless compression only",
                extra={"operation": self.name},
                exc_info=True,
            )
            return False
        return target.is_file() and target.stat().st_size > 0


def _human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB"):
        if value < 1024:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


compress_pdf_processor = CompressPDFProcessor()
