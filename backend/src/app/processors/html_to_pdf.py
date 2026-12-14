"""HTML to PDF. Library: WeasyPrint, through html_render_service.

Renders an uploaded HTML file with its own CSS, including print rules such as
@page and page breaks. Scripts do not run, and nothing is fetched: images and
stylesheets must be embedded as data: URIs or written inline, or they are left out.
Pango shapes the text, so Tamil and other complex scripts print correctly.
"""

import logging
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.services import html_render_service
from app.services.html_render_service import MAX_PAGES, PAGE_SIZES
from app.services.text_service import decode_text
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

PAGE_SIZE_CHOICES = ("auto", *PAGE_SIZES)


class HTMLToPDFProcessor(PDFProcessor):
    name = "html_to_pdf"

    def _run(self, output_path: Path, *, input_path: Path, page_size: str = "auto") -> Outcome:
        if page_size not in PAGE_SIZE_CHOICES:
            raise ValidationError(f"Unknown page size. Use one of: {', '.join(PAGE_SIZE_CHOICES)}.")
        markup, _ = decode_text(input_path)
        weasyprint = html_render_service.load_weasyprint()

        stylesheet = html_render_service.page_stylesheet(weasyprint, page_size)
        document = weasyprint.HTML(
            string=markup,
            base_url="about:blank",
            url_fetcher=html_render_service.make_fetcher(weasyprint),
        ).render(stylesheets=[stylesheet] if stylesheet else None)
        page_count = len(document.pages)
        if page_count > MAX_PAGES:
            raise ValidationError(f"HTML to PDF makes at most {MAX_PAGES} pages.")
        document.write_pdf(output_path)

        logger.info(
            "HTML rendered",
            extra={
                "event": "html_to_pdf.succeeded",
                "operation": self.name,
                "page_count": page_count,
            },
        )
        return Outcome(expected_pages=page_count, details={"Pages": page_count})


html_to_pdf_processor = HTMLToPDFProcessor()
