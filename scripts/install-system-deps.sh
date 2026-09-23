#!/usr/bin/env bash
# Installs the system packages the Python PDF libraries shell out to.
# Debian/Ubuntu only. Run with sudo.
#
#   sudo ./scripts/install-system-deps.sh
#
# Only OCR PDF and PDF to PDF/A need these. The other thirty-six tools work without
# them; the video tools bring their own ffmpeg through the imageio-ffmpeg wheel.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Run with sudo: sudo $0" >&2
  exit 1
fi

apt-get update

# tesseract-ocr      OCR engine, used by ocrmypdf
# tesseract-ocr-eng  English language data (add more: tesseract-ocr-fra, -deu, ...)
# ghostscript        rasterizing and PDF/A conversion, used by ocrmypdf
# qpdf               CLI companion to pikepdf (pikepdf bundles libqpdf; the CLI
#                    is only needed for manual debugging)
apt-get install -y \
  tesseract-ocr \
  tesseract-ocr-eng \
  ghostscript \
  qpdf

echo
echo "Installed. Versions:"
tesseract --version | head -1
gs --version
qpdf --version | head -1
