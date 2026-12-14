"""Unicode fonts for drawing text with reportlab.

reportlab's built-in Helvetica covers Latin-1 only. DejaVu (vendored in app/fonts,
Bitstream Vera licence) adds Greek, Cyrillic, symbols and box drawing. Scripts
that need shaping, such as Tamil and other Indic scripts, are not laid out correctly.
"""

from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"

SANS = "DejaVuSans"
SANS_BOLD = "DejaVuSans-Bold"
MONO = "DejaVuSansMono"

_FONT_FILES = {
    SANS: "DejaVuSans.ttf",
    SANS_BOLD: "DejaVuSans-Bold.ttf",
    MONO: "DejaVuSansMono.ttf",
}


def register_fonts() -> None:
    """Register the vendored fonts with reportlab once per process."""
    registered = set(pdfmetrics.getRegisteredFontNames())
    for font_name, file_name in _FONT_FILES.items():
        if font_name not in registered:
            pdfmetrics.registerFont(TTFont(font_name, str(FONT_DIR / file_name)))
