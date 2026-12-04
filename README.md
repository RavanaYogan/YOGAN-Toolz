# YOGAN-Toolz: Free Offline PDF, Image and Video Tools (Self-Hosted)

**Merge, split, compress, convert, OCR, protect and unlock PDFs. Resize, compress, upscale
and remove backgrounds from images. Trim, compress, convert and turn videos into GIFs.
41 tools, 100% local, no uploads, no account, no tracking.**

**Try it online: [Dokumentz, free PDF, image and video tools built on YOGAN-Toolz](https://yogan-toolz.vercel.app)**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/RavanaYogan/YOGAN-Toolz)](https://github.com/RavanaYogan/YOGAN-Toolz/releases)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-black.svg)](https://nextjs.org/)
[![Docker](https://img.shields.io/badge/Docker-compose-2496ED.svg)](#docker)
[![Tests](https://img.shields.io/badge/tests-364%20passing-brightgreen.svg)](#tests)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)
[![GitHub stars](https://img.shields.io/github/stars/RavanaYogan/YOGAN-Toolz?style=social)](https://github.com/RavanaYogan/YOGAN-Toolz/stargazers)

YOGAN-Toolz is an open-source, self-hosted alternative to online PDF and media
converters such as iLovePDF, Smallpdf and online video compressors. It runs on your
own machine (Linux, macOS, Windows via Docker), so confidential documents, photos and
videos are never uploaded to a third-party server.

## Table of contents

- [Features](#features)
- [Why YOGAN-Toolz](#why-yogan-toolz)
- [For developers](#for-developers)
- [Quick start](#quick-start)
- [Docker](#docker)
- [Hosted mode](#hosted-mode)
- [Architecture](#architecture)
- [Confidentiality](#confidentiality)
- [API](#api)
- [Tests](#tests)
- [Contributing](#contributing)
- [Security](#security)
- [License and credits](#license-and-credits)

## Features

| Category | Tools |
|---|---|
| **PDF tools** (17) | Merge PDF, Split PDF, Remove pages, Extract pages, Organize PDF, Compress PDF, Repair PDF, OCR PDF (searchable PDF), Rotate PDF, Add page numbers, Add watermark, Crop PDF, Protect PDF (AES-256 password), Unlock PDF, PDF to PDF/A, PDF to JPG, JPG to PDF |
| **Image tools** (11) | Resize image, Compress image, Convert image (JPG, PNG, WebP, TIFF, BMP), Crop image, Rotate and flip, Upscale image, Remove background, Remove watermark, Auto enhance, Denoise image, Compare images |
| **Video tools** (11) | Video to GIF, Trim video, Compress video, Convert video (MP4, MOV, MKV, WebM, AVI), Extract audio (MP3, WAV, AAC, M4A), Merge video, Rotate video, Crop video, Reverse video, Speed control, YouTube download |
| **File tools** (2) | Folder to ZIP, Files to ZIP |

Also: drag and drop or paste (Ctrl+V) to upload, output validated before download,
auto-cleanup of temporary files, JSON audit log.

## Why YOGAN-Toolz

- **Private by design:** your files never leave your machine. No cloud, no API keys,
  no telemetry, no sign-up.
- **Real libraries, not wrappers around a web service:** pypdf, pikepdf, PyMuPDF,
  OCRmyPDF, Pillow, OpenCV and ffmpeg.
- **Every output checked:** each result is reopened and validated before you can
  download it.
- **One command to run:** `docker compose up -d --build`, then open
  http://localhost:3000.

## For developers

YOGAN-Toolz is built to be read, forked and extended. Every tool is a small,
self-contained vertical slice, so adding one means writing one processor, not
learning a framework.

| Layer | Stack |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, uv |
| PDF | pypdf, pikepdf (qpdf), PyMuPDF, OCRmyPDF + tesseract, ghostscript |
| Image | Pillow, OpenCV (headless) |
| Video and audio | ffmpeg via imageio-ffmpeg (static binary, no system install) |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, pdf.js |
| Ops | Docker Compose, JSON audit log, pytest (364 tests) |

### API first

Every tool in the UI is a plain REST endpoint, documented live with OpenAPI at
http://localhost:8000/docs. Script it from anything that speaks HTTP:

```bash
# Upload, compress, download
FILE_ID=$(curl -s -F file=@report.pdf "http://localhost:8000/api/v1/files/upload?kind=pdf" | jq -r .file_id)
RESULT_ID=$(curl -s -X POST http://localhost:8000/api/v1/tools/compress \
  -H 'Content-Type: application/json' \
  -d "{\"file_id\": \"$FILE_ID\", \"level\": \"maximum\"}" | jq -r .result_id)
curl -s -o report_small.pdf "http://localhost:8000/api/v1/results/$RESULT_ID/download"
```

### A tool is about 20 lines of logic

Subclass `PDFProcessor`, implement `_run`, and return an `Outcome`. The base class
handles audit logging and reopens the output to validate it, so a tool cannot
report success on a broken file:

```python
from pathlib import Path

from app.processors.base import Outcome, PDFProcessor
from app.services import image_service


class GrayscaleImageProcessor(PDFProcessor):
    name = "image_grayscale"

    def _run(self, output_path: Path, *, input_path: Path) -> Outcome:
        image = image_service.load(input_path)
        try:
            image_service.save(image.convert("L"), output_path, "PNG")
        finally:
            image.close()
        return Outcome(details={"Mode": "Grayscale"})
```

Then add a schema, a thin endpoint, tests, a page and one entry in
`frontend/lib/tools.ts`. The full checklist is in
[RUNBOOK.md, section 8](RUNBOOK.md#8-adding-a-tool).

### Ready-made roadmap

[DOCUMENTATION.md, section 11](DOCUMENTATION.md#11-future-tools) lists more than 35
next tools (Redact PDF, PDF to text, EXIF viewer, favicon generator, extract
frames, burn-in subtitles, stabilize video and more), each with the library or
ffmpeg filter that is **already installed** to build it. Pick one and open a PR.

## Project overview

A document, image and video toolkit. Every tool is an independent vertical — its own page, processor,
validation, endpoint, and tests — sharing only the file, validation, and
workspace services.

**Status:** 41 tools, all working end-to-end. The catalog is deliberately closed
— every card on the home grid does something. Nothing is aspirational.

**Your files never leave your machine.** No cloud, no API keys, no telemetry,
no account. Every tool processes documents, images and video locally. The two
tools that would have needed an LLM (AI Summarizer, Translate) were removed
rather than send documents to a third party.

**One tool reaches the internet, by definition:** YouTube download fetches from
YouTube. It sends nothing of yours — it only retrieves — but it is the single
outbound path in the application, and it is opt-in by being a tool you choose
to open. Everything else still makes no network calls at all.

See [RUNBOOK.md](RUNBOOK.md) for setup, running, testing, and troubleshooting, and
[DOCUMENTATION.md](DOCUMENTATION.md) for the full reference: every library used,
every tool, the frontend, and the roadmap.

## Quick start

First time:

```bash
cd backend && uv sync            # creates .venv, installs runtime + dev deps
cd ../frontend && npm ci         # exactly what package-lock.json pins
```

`uv sync` reads `pyproject.toml`/`uv.lock` and builds `backend/.venv`, fetching a
Python 3.12 if the machine has none. No manual venv step. (No uv?
`curl -LsSf https://astral.sh/uv/install.sh | sh`, or see https://docs.astral.sh/uv/.)

Setting up a different machine, or hitting anything unexpected? [RUNBOOK.md](RUNBOOK.md)
section 1 lists every prerequisite and section 7 covers transferring the project.

Then, from the repo root:

```bash
./scripts/start.sh
```

Open http://localhost:3000. Ctrl-C stops both halves.

The UI is useless without the API: if uploads fail with "Cannot reach the PDF
service", the backend is not running.

Thirty-nine of the forty-one tools need nothing extra. OCR PDF and PDF to
PDF/A need tesseract and ghostscript: `sudo ./scripts/install-system-deps.sh`.
The video tools need no system package — `imageio-ffmpeg` ships its own static
ffmpeg binary — and neither do the image tools: `opencv-python-headless` is a
self-contained wheel.

## Docker

Two containers, `api` (FastAPI, with tesseract and ghostscript built in) and
`web` (Next.js), run by one compose file. Nothing to install but Docker.

```bash
docker compose up -d --build     # start (rebuilds after code changes)
docker compose up -d             # start, no rebuild
docker compose down              # stop, files kept in the yogan-data volume
docker compose down -v           # stop and delete uploads, results and audit log
docker compose ps                # status
docker compose logs -f api       # follow the API log
```

Open http://localhost:3000. Both ports bind to 127.0.0.1 only, so the app is not
reachable from other machines. Uploads, results and the audit log live in the
`yogan-data` volume; `docker compose down -v` deletes it.

The API address is baked into the UI at build time. To serve the API elsewhere,
change `NEXT_PUBLIC_API_BASE` under `web.build.args` in `docker-compose.yml`, set
`YOGAN_CORS_ORIGINS` on `api` to match the UI's origin, and rebuild.

Stop `./scripts/start.sh` first: both use ports 3000 and 8000.

## Hosted mode

The same code runs as a public website with accounts: the UI on Vercel, sign-in
with Supabase (Google, GitHub, email + password) and the API in Docker on your own
machine, published with Tailscale Funnel, all free. In hosted
mode every API request needs a signed-in user, each user only ever sees their own
files, downloads use short-lived signed links, requests are rate limited per user,
and YouTube download is off. Files are still deleted after 15 minutes idle.

It is off unless configured, so `docker compose up` keeps working exactly as above.
Step-by-step setup: [DEPLOY.md](DEPLOY.md).

## Paste to upload

On any upload zone, press Ctrl+V to paste copied files, screenshots or (where the
browser allows) folders, as if dropped. Pasted files are checked against what the
tool accepts, and paste is ignored while typing in a field. Folder paste depends
on the browser; drag and drop always works.

## Architecture

```
backend/src/app/
  processors/          one module per operation — never one generic processor
    base.py            shared contract: logging + mandatory output validation
    merge_pdf.py  split_pdf.py  remove_pages.py  extract_pages.py
    organize_pdf.py  compress_pdf.py  repair_pdf.py  ocr_pdf.py
    pdf_to_image.py  pdf_to_pdfa.py  rotate_pdf.py
    protect_pdf.py  unlock_pdf.py  video_to_gif.py
    video_trim.py  video_compress.py  video_convert.py  video_extract_audio.py
    video_merge.py  video_rotate.py  video_crop.py  video_reverse.py  video_speed.py
    image_resize.py  image_compress.py  image_convert.py  image_crop.py
    image_rotate_flip.py  image_upscale.py  image_remove_background.py
    image_remove_watermark.py  image_auto_enhance.py  image_denoise.py
    image_compare.py
    youtube_download.py  folder_to_zip.py
  logging_config.py    JSON formatter, filename redaction, audit trail
  services/            shared, never duplicated inside processors
    file_service.py        upload intake, result registration
    validation_service.py  PDF and video inspection; PDF, image, GIF, video,
                           audio and ZIP output validation
    ffmpeg_service.py      shared ffmpeg subprocess runner for the video tools
    image_service.py       shared image load/save: EXIF orientation, alpha
                           handling, encoder settings, OpenCV array bridge
    youtube_service.py     the only networked code: yt-dlp metadata, host
                           allowlist, exact-quality format selection
    workspace_service.py   disk layout, TTL purge
    page_selection.py      the "1-5, 8" range syntax, shared by every page tool
    tool_service.py        runs a processor into a result slot
  schemas/             per-tool request/response models
  api/v1/              thin endpoints
    files.py           POST /api/v1/files/upload
    results.py         GET  /api/v1/results/{id}/download
    tools/            merge, split, pages, optimize, convert, edit, security,
                      media, images, archive
  config.py            YOGAN_-prefixed settings

frontend/
  app/page.tsx              landing: the choice between the hubs
  app/pdf|images|videos|files/  one hub per domain — a tool lives on the hub for the
                            file you bring it, not the file it returns
  app/merge-pdf/page.tsx    one page per tool
  app/globals.css           the flat design system: solid panels, hairline
                            edges, no blur or looping animation
  components/               Header, ToolGrid, UploadZone, ToolShell, CompletedState,
                            HubHeader
  lib/tools.ts              tool registry — drives the nav, hubs, grids, categories
  lib/api.ts                typed API client
```

Three rules hold the design together:

**Output is always validated.** `PDFProcessor.process` reopens every result and
deletes it if invalid — so a processor structurally cannot report success on a
file nobody verified. The output suffix picks the check: `.zip` as an archive,
`.pdf` as a PDF, a video or audio extension as that stream type, anything else
as an image.

**Tool pages start empty.** Only the upload control shows until a file passes
validation; controls appear after, and are replaced by Download / Process
Another once processing completes.

**Secrets never travel outward.** Passwords are used once and forgotten: never
logged, never stored, never echoed. FastAPI's default 422 replays the submitted
value, so `main.py` replaces it with a handler that returns only the field and
message. The browser keeps a password in memory only — never localStorage or
sessionStorage, both of which write to disk.

## Confidentiality

This app is built to handle documents that must not leak.

| Property | How |
|---|---|
| Documents unreadable by other accounts | `umask(0o077)` at startup: dirs `0700`, files `0600` |
| Not in `/tmp` | workspace defaults to `~/.local/share/yogan-toolz` |
| Documents do not linger | TTL purge every 5 min, 15 min idle lifetime |
| Filenames stay private | logs carry a digest, not the name (`YOGAN_LOG_FILENAMES=true` to opt in) |
| Passwords never on disk | not logged, not stored; browser holds them in memory only |
| Passwords never echoed | custom 422 handler strips submitted values |
| Everything auditable | JSON audit log, `0600`, at `~/.local/share/yogan-toolz/audit.log` |
| Your files never leave the machine | no LLM tools, nothing uploaded anywhere; API binds `127.0.0.1` |
| Only one outbound path | YouTube download, which fetches and never sends; restricted to YouTube hosts so it cannot be turned into a general fetcher |

Audit events: `upload.stored`, `tool.started`, `tool.completed`, `tool.failed`,
`protect.succeeded`, `unlock.succeeded`, `unlock.rejected`, `result.previewed`,
`result.downloaded`, `workspace.purged`. A result rendered inline by the UI is
recorded as `result.previewed`, never as a download the user did not make.

Each event carries the operation, ids, sizes, page counts and duration — never a
password, never a real filename, never document contents.

Known limits, stated plainly: there is **no authentication** — anything running as
your user can call the API, which is why it binds to localhost only. Deleted files
are `unlink`ed, not securely wiped. Do not run this with `--host 0.0.0.0`.

## API

```
POST /api/v1/files/upload?kind=pdf|image|video|damaged_pdf
                                     multipart -> {file_id, filename, page_count,
                                                   encrypted, kind, details}
POST /api/v1/tools/merge             {file_ids}
POST /api/v1/tools/split             {file_id, mode, pages?, every_n?}
POST /api/v1/tools/remove-pages      {file_id, pages}
POST /api/v1/tools/extract-pages     {file_id, pages}
POST /api/v1/tools/organize          {file_id, order}
POST /api/v1/tools/compress          {file_id, level}
POST /api/v1/tools/repair            {file_id}
POST /api/v1/tools/ocr               {file_id, language, force, deskew}
POST /api/v1/tools/pdf-to-image      {file_id, image_format, dpi, quality, pages?}
POST /api/v1/tools/pdf-to-pdfa       {file_id, variant}
POST /api/v1/tools/rotate            {file_id, rotation, pages?}
POST /api/v1/tools/protect           {file_id, password}
POST /api/v1/tools/unlock            {file_id, password}
POST /api/v1/tools/video-to-gif      {file_id, start?, duration?, fps?, width?,
                                      max_colors?, dither?, loop?, reverse?, boomerang?}
POST /api/v1/tools/trim-video        {file_id, start?, duration?}
POST /api/v1/tools/compress-video    {file_id, crf?, max_width?}
POST /api/v1/tools/convert-video     {file_id, format}  mp4|mov|mkv|webm|avi
POST /api/v1/tools/extract-audio     {file_id, format}  mp3|wav|aac|m4a
POST /api/v1/tools/merge-video       {file_ids}
POST /api/v1/tools/rotate-video      {file_id, angle}   90|180|270
POST /api/v1/tools/crop-video        {file_id, x, y, width, height}
POST /api/v1/tools/reverse-video     {file_id}
POST /api/v1/tools/speed-video       {file_id, factor}  0.25-4.0
POST /api/v1/tools/folder-to-zip     {entries: [{file_id, path}], output_filename?}
                                      uploads with ?kind=any, no size limit
POST /api/v1/tools/resize-image      {file_id, width?, height?, mode?, quality?}
POST /api/v1/tools/compress-image    {file_id, quality?}
POST /api/v1/tools/convert-image     {file_id, image_format?, quality?}
                                      jpg|png|webp|tiff|bmp
POST /api/v1/tools/crop-image        {file_id, x, y, width, height, quality?}
POST /api/v1/tools/rotate-flip-image {file_id, angle?, flip?, quality?}
                                      angle: 0|90|180|270, flip: none|horizontal|vertical
POST /api/v1/tools/upscale-image     {file_id, scale?, sharpen?, quality?}  2|3|4
POST /api/v1/tools/remove-background {file_id, method?, tolerance?, background_colour?}
                                      method: auto|colour
POST /api/v1/tools/remove-watermark  {file_id, x, y, width, height, radius?, method?, quality?}
                                      method: telea|navier-stokes
POST /api/v1/tools/auto-enhance      {file_id, strength?, quality?}
POST /api/v1/tools/denoise-image     {file_id, strength?, quality?}
POST /api/v1/tools/compare-images    {left_file_id, right_file_id, left_label?, right_label?, quality?}
POST /api/v1/tools/youtube-info      {url} -> {video_id, title, uploader, duration,
                                              thumbnail (data URI), qualities[]}
POST /api/v1/tools/youtube-download  {url, height}  4320|2160|1440|1080|720|480|360
                                     the ONLY endpoint that makes an outbound call
GET  /api/v1/results/{id}/download   -> the PDF, image, GIF, video, audio or ZIP
                                     ?preview=true audits it as a view, not a download
GET  /health
```

Tool responses share one shape: `{status, result_id, filename, page_count?,
file_count?, details}`. `page_count` is set for single PDFs, `file_count` for
ZIPs, and `details` carries tool-specific facts such as compression sizes.

`kind=video` is validated by decoding: the bundled ffmpeg opens the file and
reports its first video stream, and the `details` on the upload response carry
that clip's duration, resolution and frame rate for the tool page to work from.

`kind=image` is validated by decoding through Pillow; `details` carries the
resolution and source format so Crop, Remove watermark and Upscale can bound
their controls to the picture's actual size.

`kind=damaged_pdf` checks the PDF signature only — Repair's input cannot pass
the normal readable-PDF check, which is the whole reason it needs repairing.

Interactive docs at http://localhost:8000/docs.

## Tests

```bash
cd backend  && uv run pytest                     # 364 passed, 1 skipped
cd frontend && npm run lint && npx tsc --noEmit
```

## Contributing

Contributions are welcome: new tools, bug fixes, tests, docs and UI polish.

1. Fork the repo and create a branch: `git switch -c feat/my-tool`.
2. Set up: `cd backend && uv sync`, `cd ../frontend && npm ci`.
3. Build your change following [RUNBOOK.md, section 8](RUNBOOK.md#8-adding-a-tool)
   and the [non-negotiables](RUNBOOK.md#9-non-negotiables): output always validated,
   no passwords or filenames in logs, no outbound network calls.
4. Run the checks: `cd backend && uv run pytest`, `cd frontend && npm run lint && npx tsc --noEmit`.
5. Open a pull request with a short description and, for UI changes, a screenshot.

Pull requests are reviewed and merged by the maintainer only. Full guide:
[CONTRIBUTING.md](CONTRIBUTING.md). Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Found a vulnerability? Do not open a public issue. Report it privately as described
in [SECURITY.md](SECURITY.md).

## License and credits

YOGAN-Toolz is released under the [MIT License](LICENSE).
Copyright (c) 2026 [Ravana Yogan](https://github.com/RavanaYogan).

You are free to use, modify and redistribute it, including commercially, **on the
condition that the copyright notice and the license text are kept** in every copy or
substantial portion of the code (that is the MIT License's only requirement).

If you clone, fork or build on this project, please credit it visibly, for example in
your README or about page:

```markdown
Based on [YOGAN-Toolz](https://github.com/RavanaYogan/YOGAN-Toolz) by
[Ravana Yogan](https://github.com/RavanaYogan), MIT License.
```

Citation metadata is in [CITATION.cff](CITATION.cff), so GitHub shows a
"Cite this repository" button. A star on the repo helps others find it too.
