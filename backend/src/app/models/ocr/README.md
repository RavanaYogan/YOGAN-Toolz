# OCR recognition model

`en_PP-OCRv5_rec_mobile.onnx` reads English and Latin-script printed text for the
OCR PDF tool. It is vendored here so the tool never downloads anything at runtime.

| | |
|---|---|
| File | `en_PP-OCRv5_rec_mobile.onnx` |
| Size | 7,872,351 bytes (7.9 MB) |
| SHA-256 | `c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8` |
| Model | PaddleOCR PP-OCRv5 mobile text recognition, English, converted to ONNX by RapidOCR |
| Source | https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5/rec/en_PP-OCRv5_rec_mobile.onnx |
| Registry | RapidOCR 3.10 `default_models.yaml`, key `en_PP-OCRv5_rec_mobile` |
| License | Apache-2.0 (PaddleOCR model weights; RapidAI / RapidOCR conversion). Full text in [LICENSE](LICENSE) |

The character set is embedded in the model's ONNX metadata, so no dictionary file
is needed. Text detection uses `PP-OCRv6_det_small.onnx` and the angle classifier
uses `ch_ppocr_mobile_v2.0_cls_mobile.onnx`, both bundled inside the `rapidocr`
wheel itself.

`app/services/ocr_service.py` checks the SHA-256 above before first use and refuses
to run on any other file. To restore the model, check it out from git again or
download it from the source URL and compare:

```bash
sha256sum en_PP-OCRv5_rec_mobile.onnx
```

To upgrade, replace the file, update `REC_MODEL_SHA256` in `ocr_service.py` and this
README together, and run the OCR tests (`uv run pytest tests/test_ocr_pdf_processor.py`).
