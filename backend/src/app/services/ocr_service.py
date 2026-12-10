"""Text recognition for OCR PDF: RapidOCR on ONNX Runtime, CPU only, nothing downloaded.

PP-OCRv6 small (bundled in the rapidocr wheel) finds lines; the vendored English
PP-OCRv5 mobile model reads them, after a SHA-256 check on first use.
"""

import hashlib
import logging
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy
from PIL import Image
from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "ocr"
REC_MODEL_PATH = MODEL_DIR / "en_PP-OCRv5_rec_mobile.onnx"
REC_MODEL_SHA256 = "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8"
_HASH_CHUNK_BYTES = 1024 * 1024


class OCRModelError(RuntimeError):
    """The vendored recognition model is missing or not the expected file."""


@dataclass(frozen=True)
class RecognisedLine:
    """One line of text and its box, in pixels of the image it was read from."""

    text: str
    left: float
    top: float
    right: float
    bottom: float


class OCREngine:
    """Builds RapidOCR once per process, on first use, and serialises inference."""

    def __init__(
        self, model_path: Path = REC_MODEL_PATH, model_sha256: str = REC_MODEL_SHA256
    ) -> None:
        self.model_path = model_path
        self.model_sha256 = model_sha256
        self._engine: RapidOCR | None = None
        self._load_lock = threading.Lock()
        #: RapidOCR keeps per-call settings on the instance, so one page at a time.
        self._inference_lock = threading.Lock()

    def recognise_lines(self, page_image: Image.Image) -> list[RecognisedLine]:
        """Read every text line in the image, top to bottom as RapidOCR orders them."""
        engine = self._get_engine()
        pixels = numpy.asarray(page_image.convert("RGB"))
        with self._inference_lock:
            result = engine(pixels)
        if result.boxes is None or not result.txts:
            return []
        recognised_lines = []
        for corner_points, line_text in zip(result.boxes, result.txts):
            if not line_text.strip():
                continue
            x_positions = [float(point[0]) for point in corner_points]
            y_positions = [float(point[1]) for point in corner_points]
            recognised_lines.append(
                RecognisedLine(
                    text=line_text,
                    left=min(x_positions),
                    top=min(y_positions),
                    right=max(x_positions),
                    bottom=max(y_positions),
                )
            )
        return recognised_lines

    def _get_engine(self) -> RapidOCR:
        if self._engine is None:
            with self._load_lock:
                if self._engine is None:
                    self._verify_model()
                    self._engine = RapidOCR(
                        params={
                            "Global.log_level": "warning",
                            "Rec.lang_type": LangRec.EN,
                            "Rec.ocr_version": OCRVersion.PPOCRV5,
                            "Rec.model_type": ModelType.MOBILE,
                            "Rec.model_path": str(self.model_path),
                        }
                    )
                    logger.info(
                        "OCR engine ready",
                        extra={
                            "operation": "ocr_engine",
                            "model": self.model_path.name,
                        },
                    )
        return self._engine

    def _verify_model(self) -> None:
        """Refuse to run on a missing, truncated or swapped model file."""
        if not self.model_path.is_file():
            raise OCRModelError(
                f"OCR model {self.model_path.name} is missing from {self.model_path.parent}. "
                "Restore it from the repository; see the README in that folder."
            )
        digest = hashlib.sha256()
        with self.model_path.open("rb") as model_file:
            while chunk := model_file.read(_HASH_CHUNK_BYTES):
                digest.update(chunk)
        if digest.hexdigest() != self.model_sha256:
            raise OCRModelError(
                f"OCR model {self.model_path.name} failed its SHA-256 check "
                f"(expected {self.model_sha256}, got {digest.hexdigest()}). "
                "Restore it from the repository; see the README in that folder."
            )


ocr_engine = OCREngine()
