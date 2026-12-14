"""HTML rendering for HTML to PDF and EPUB to PDF. Library: WeasyPrint (BSD).

WeasyPrint needs the Pango text engine from the system (libpango), which pip
cannot install. It is imported only when a page is rendered, so the rest of the
app still runs on a machine without Pango; the two tools then say so plainly.

Nothing is fetched from the network or the server's disk. The fetcher serves
`data:` URIs, and, for an EPUB, files from inside the uploaded archive. Those are
addressed under a made-up file: root so relative links resolve; the fetcher maps
them into the archive and never opens a real file. Every other image or
stylesheet the HTML asks for is skipped.
"""

import logging
import mimetypes
import zipfile
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from PIL import ImageFile

from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

#: Root of an EPUB's files. A file: URL so urljoin resolves "../img/a.png";
#: never read from disk.
ARCHIVE_BASE = "file:///__epub__/"
#: One file read from an EPUB, such as an image or stylesheet.
MAX_RESOURCE_BYTES = 30 * 1024 * 1024
#: Everything read from one EPUB, so a ZIP bomb cannot exhaust memory.
MAX_ARCHIVE_READ_BYTES = 400 * 1024 * 1024
PAGE_SIZES = {"a4": "A4", "a5": "A5", "letter": "letter"}
MARGIN = "16mm"
MAX_PAGES = 2000
TOO_LARGE = "The EPUB unpacks to more than this tool can read."


def load_weasyprint():
    """Import WeasyPrint, or explain that this server cannot render HTML."""
    # WeasyPrint's import turns on Pillow's process-wide LOAD_TRUNCATED_IMAGES,
    # which would let damaged uploads pass validation in every other tool.
    truncated_images = ImageFile.LOAD_TRUNCATED_IMAGES
    try:
        # Imported on use: it needs the system Pango library, which may be missing.
        import weasyprint
    except OSError as exc:
        logger.error("WeasyPrint could not load Pango: %s", exc)
        raise ValidationError(
            "HTML conversion is not available on this server: the Pango text "
            "library is not installed."
        ) from exc
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = truncated_images
    return weasyprint


class ArchiveBudget:
    """Counts bytes read out of an EPUB against MAX_ARCHIVE_READ_BYTES."""

    def __init__(self) -> None:
        self.remaining = MAX_ARCHIVE_READ_BYTES
        #: Set once a read went over the limit. WeasyPrint swallows errors raised
        #: while fetching, so the caller checks this after each render.
        self.exhausted = False

    def read(self, archive: zipfile.ZipFile, name: str) -> bytes:
        try:
            info = archive.getinfo(name)
        except KeyError as exc:
            raise FileNotFoundError(name) from exc
        limit = min(MAX_RESOURCE_BYTES, self.remaining)
        with archive.open(info) as source:
            data = source.read(limit + 1)
        if len(data) > limit:
            self.exhausted = True
            raise ValidationError(TOO_LARGE)
        self.remaining -= len(data)
        return data


def page_stylesheet(weasyprint, page_size: str):
    """A stylesheet that sets the page size and margins, or None to keep the document's."""
    if page_size == "auto":
        return None
    return weasyprint.CSS(string=f"@page {{ size: {PAGE_SIZES[page_size]}; margin: {MARGIN}; }}")


def make_fetcher(weasyprint, archive: zipfile.ZipFile | None = None, budget=None):
    """Build a fetcher that serves data: URIs and, for an EPUB, the archive's own files."""
    # Imported on use, like weasyprint itself in load_weasyprint.
    from weasyprint.urls import URLFetcher, URLFetcherResponse

    class SandboxedFetcher(URLFetcher):
        def fetch(self, url, headers=None):
            if url.startswith("data:"):
                return super().fetch(url, headers)
            if archive is not None and url.startswith(ARCHIVE_BASE):
                name = str(PurePosixPath(unquote(urlsplit(url).path).removeprefix("/__epub__/")))
                body = budget.read(archive, name)
                mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
                return URLFetcherResponse(url, body, {"Content-Type": mime})
            # WeasyPrint logs this and leaves the image or stylesheet out.
            raise ValueError(f"External resource not loaded: {url[:80]}")

    return SandboxedFetcher(allowed_protocols={"data", "file"} if archive else {"data"})
