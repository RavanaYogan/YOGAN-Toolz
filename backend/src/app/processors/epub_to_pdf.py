"""EPUB to PDF. Library: WeasyPrint, through html_render_service; the EPUB is read with zipfile.

Follows the book's reading order (the OPF spine) and renders each chapter with
the book's own stylesheets, images and fonts, read straight out of the archive.
Each chapter starts on a new page. Books locked with DRM cannot be converted.
"""

import logging
import xml.etree.ElementTree as ElementTree
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

from app.processors.base import Outcome, PDFProcessor
from app.services import html_render_service
from app.services.html_render_service import (
    ARCHIVE_BASE,
    MAX_PAGES,
    TOO_LARGE,
    ArchiveBudget,
)
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

PAGE_SIZE_CHOICES = ("a5", "a4", "letter")
MAX_CHAPTERS = 1000
CONTAINER_PATH = "META-INF/container.xml"
ENCRYPTION_PATH = "META-INF/encryption.xml"
HTML_TYPES = {"application/xhtml+xml", "text/html"}

_CONTAINER_NS = {"container": "urn:oasis:names:tc:opendocument:xmlns:container"}
_OPF_NS = {"opf": "http://www.idpf.org/2007/opf", "dc": "http://purl.org/dc/elements/1.1/"}


def _parse_xml(data: bytes, label: str) -> ElementTree.Element:
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise ValidationError(f"The EPUB's {label} is damaged.") from exc


def reading_order(archive: zipfile.ZipFile, budget: ArchiveBudget) -> tuple[list[str], str]:
    """Return the chapter paths in reading order and the book's title."""
    if ENCRYPTION_PATH in archive.namelist():
        raise ValidationError("This EPUB is DRM protected and cannot be converted.")
    try:
        container = _parse_xml(budget.read(archive, CONTAINER_PATH), "container")
    except FileNotFoundError as exc:
        raise ValidationError("This file is not an EPUB: it has no container.xml.") from exc

    rootfile = container.find(".//container:rootfile", _CONTAINER_NS)
    if rootfile is None or not rootfile.get("full-path"):
        raise ValidationError("The EPUB does not say where its contents are.")
    opf_path = PurePosixPath(rootfile.get("full-path"))
    try:
        package = _parse_xml(budget.read(archive, str(opf_path)), "package file")
    except FileNotFoundError as exc:
        raise ValidationError("The EPUB's package file is missing.") from exc

    manifest = {
        item.get("id"): item
        for item in package.findall("opf:manifest/opf:item", _OPF_NS)
    }
    chapters = []
    for itemref in package.findall("opf:spine/opf:itemref", _OPF_NS):
        item = manifest.get(itemref.get("idref"))
        if item is None or item.get("media-type") not in HTML_TYPES:
            continue
        href = unquote(item.get("href", "").split("#")[0])
        chapters.append(str(opf_path.parent / href) if str(opf_path.parent) != "." else href)
    if not chapters:
        raise ValidationError("The EPUB has no chapters to convert.")
    if len(chapters) > MAX_CHAPTERS:
        raise ValidationError(f"EPUB to PDF takes books of at most {MAX_CHAPTERS} chapters.")

    title_element = package.find("opf:metadata/dc:title", _OPF_NS)
    title = (title_element.text or "").strip() if title_element is not None else ""
    return chapters, title


class EpubToPDFProcessor(PDFProcessor):
    name = "epub_to_pdf"

    def _run(self, output_path: Path, *, input_path: Path, page_size: str = "a5") -> Outcome:
        if page_size not in PAGE_SIZE_CHOICES:
            raise ValidationError(f"Unknown page size. Use one of: {', '.join(PAGE_SIZE_CHOICES)}.")
        weasyprint = html_render_service.load_weasyprint()
        budget = ArchiveBudget()
        try:
            archive = zipfile.ZipFile(input_path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise ValidationError("This file is not a readable EPUB.") from exc

        with archive:
            chapters, title = reading_order(archive, budget)
            fetcher = html_render_service.make_fetcher(weasyprint, archive, budget)
            stylesheet = html_render_service.page_stylesheet(weasyprint, page_size)
            pages = []
            first_document = None
            for chapter in chapters:
                try:
                    markup = budget.read(archive, chapter)
                except FileNotFoundError:
                    continue  # A spine entry with no file: skip it, as readers do.
                document = weasyprint.HTML(
                    string=markup.decode("utf-8", errors="replace"),
                    base_url=ARCHIVE_BASE + chapter,
                    url_fetcher=fetcher,
                ).render(stylesheets=[stylesheet])
                if budget.exhausted:
                    raise ValidationError(TOO_LARGE)
                first_document = first_document or document
                pages.extend(document.pages)
                if len(pages) > MAX_PAGES:
                    raise ValidationError(f"EPUB to PDF makes at most {MAX_PAGES} pages.")

        if first_document is None or not pages:
            raise ValidationError("The EPUB's chapters could not be read.")
        book = first_document.copy(pages)
        if title:
            book.metadata.title = title
        book.write_pdf(output_path)

        logger.info(
            "EPUB rendered",
            extra={
                "event": "epub_to_pdf.succeeded",
                "operation": self.name,
                "page_count": len(pages),
            },
        )
        return Outcome(
            expected_pages=len(pages),
            details={"Chapters": len(chapters), "Pages": len(pages)},
        )


epub_to_pdf_processor = EpubToPDFProcessor()
