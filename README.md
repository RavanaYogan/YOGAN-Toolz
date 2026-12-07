<p align="center">
  <a href="https://yogan-toolz.vercel.app">
    <img src="frontend/public/brand/dokumentz-wordmark.png" alt="Dokumentz, free PDF tools built on YOGAN-Toolz" width="420">
  </a>
</p>

<h1 align="center">YOGAN-Toolz: Self-Hosted PDF, Image and Video Tools</h1>

<p align="center">
  <b>Merge, split, compress, convert, watermark, protect and unlock PDFs on your own machine.</b><br>
  39 document, image and video tools. No uploads, no account, no tracking.<br>
  A private, self-hosted alternative to iLovePDF, Smallpdf and online converters.
</p>

<p align="center">
  <a href="https://yogan-toolz.vercel.app"><b>Try it online: Dokumentz</b></a>
  ·
  <a href="#quick-start">Self-host in one command</a>
  ·
  <a href="#api-first">REST API</a>
  ·
  <a href="#license">License</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  <a href="https://github.com/RavanaYogan/YOGAN-Toolz/releases"><img src="https://img.shields.io/github/v/release/RavanaYogan/YOGAN-Toolz" alt="Release"></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-blue.svg" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/FastAPI-backend-009688.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/Next.js-16-black.svg" alt="Next.js 16">
  <a href="#docker"><img src="https://img.shields.io/badge/Docker-compose-2496ED.svg" alt="Docker"></a>
  <a href="#tests"><img src="https://img.shields.io/badge/tests-413%20passing-brightgreen.svg" alt="Tests"></a>
  <a href="https://github.com/RavanaYogan/YOGAN-Toolz/stargazers"><img src="https://img.shields.io/github/stars/RavanaYogan/YOGAN-Toolz?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <img src="docs/images/dokumentz-home.png" alt="Dokumentz home page: free PDF tools online to compress, merge and edit PDFs" width="820">
</p>

## Table of contents

- [Who it is for](#who-it-is-for)
- [Features](#features)
- [Why YOGAN-Toolz](#why-yogan-toolz)
- [Quick start](#quick-start)
- [Docker](#docker)
- [For developers](#for-developers)
- [Hosted mode](#hosted-mode)
- [Architecture](#architecture)
- [Confidentiality](#confidentiality)
- [API reference](#api-reference)
- [Tests](#tests)
- [FAQ](#faq)
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)

## Who it is for

**People who work with documents.** Lawyers, accountants, HR and finance teams,
teachers, students and anyone who handles contracts, invoices, payslips, scans or
ID copies. Compress a PDF for email, merge scanned pages, add page numbers or a
watermark, turn pages into JPGs, or password-protect a file, without sending it to
someone else's server.

**Developers and IT teams.** A clean FastAPI + Next.js codebase where every tool is a
small, tested vertical slice. Run it in Docker on a laptop or an internal server,
call every tool over a documented REST API, or add your own tool in about 20 lines
of Python.

## Features

| Category | Tools |
|---|---|
| **PDF tools** (15) | Merge PDF, Split PDF, Remove pages, Extract pages, Organize PDF, Compress PDF, Repair PDF, Rotate PDF, Add page numbers, Add watermark, Crop PDF, Protect PDF (AES-256 password), Unlock PDF, PDF to JPG, JPG to PDF |
| **Image tools** (11) | Resize image, Compress image, Convert image (JPG, PNG, WebP, TIFF, BMP), Crop image, Rotate and flip, Upscale image, Remove background, Remove watermark, Auto enhance, Denoise image, Compare images |
| **Video tools** (11) | Video to GIF, Trim video, Compress video, Convert video (MP4, MOV, MKV, WebM, AVI), Extract audio (MP3, WAV, AAC, M4A), Merge video, Rotate video, Crop video, Reverse video, Speed control, YouTube download |
| **File tools** (2) | Folder to ZIP, Files to ZIP |

Also: drag and drop or paste (Ctrl+V) to upload, every output validated before
download, automatic cleanup of temporary files, and a JSON audit log.

<p align="center">
  <img src="docs/images/dokumentz-compress-pdf.png" alt="Compress PDF tool: upload a PDF, pick a level, download a smaller file" width="720">
</p>

## Why YOGAN-Toolz

- **Private by design.** Files are processed on your machine. No cloud, no API keys,
  no telemetry, no sign-up.
- **Real libraries, not wrappers around a web service.** pypdf, pikepdf (qpdf),
  PDFium (pypdfium2), reportlab, Pillow, OpenCV and ffmpeg.
- **Every output checked.** Each result is reopened and validated before you can
  download it, so a tool cannot hand you a broken file.
- **One command to run.** `docker compose up -d --build`, then open
  http://localhost:3000.
- **No watermarks, no daily quotas.** It is your hardware.

## Quick start

First time:

```bash
cd backend && uv sync            # creates .venv, installs runtime + dev deps
cd ../frontend && npm ci         # exactly what package-lock.json pins
```

`uv sync` reads `pyproject.toml` and `uv.lock` and builds `backend/.venv`, fetching
Python 3.12 if the machine has none. No uv yet?
`curl -LsSf https://astral.sh/uv/install.sh | sh`, or see https://docs.astral.sh/uv/.

Then, from the repo root:

```bash
./scripts/start.sh
```

Open http://localhost:3000. Ctrl-C stops both halves. If uploads fail with "Cannot
reach the PDF service", the backend is not running.

No system packages are needed. The PDF libraries ship as self-contained wheels,
the video tools use the static ffmpeg shipped by `imageio-ffmpeg`, and the image
tools use the self-contained `opencv-python-headless` wheel.

Setting up another machine, or hitting anything unexpected? [RUNBOOK.md](RUNBOOK.md)
section 1 lists every prerequisite and section 7 covers moving the project.

## Docker

Two containers, `api` (FastAPI and the processing libraries) and `web`
(Next.js), run by one compose file. Nothing to install but Docker.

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
`yogan-data` volume.

The API address is baked into the UI at build time. To serve the API elsewhere,
change `NEXT_PUBLIC_API_BASE` under `web.build.args` in `docker-compose.yml`, set
`YOGAN_CORS_ORIGINS` on `api` to match the UI's origin, and rebuild. Stop
`./scripts/start.sh` first: both use ports 3000 and 8000.

## For developers

YOGAN-Toolz is built to be read and extended. Every tool is a small, self-contained
vertical slice, so adding one means writing one processor, not learning a framework.

| Layer | Stack |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, uv |
| PDF | pypdf, pikepdf (qpdf), pypdfium2 (PDFium), reportlab |
| Image | Pillow, OpenCV (headless) |
| Video and audio | ffmpeg via imageio-ffmpeg (static binary, no system install) |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, pdf.js |
| Ops | Docker Compose, JSON audit log, pytest (413 tests) |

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

Batch-compress a folder of invoices, stamp page numbers on every report, or turn a
document archive into JPG previews from a cron job.

### A tool is about 20 lines of logic

Subclass `PDFProcessor`, implement `_run`, and return an `Outcome`. The base class
handles audit logging and reopens the output to validate it:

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
next tools (Redact PDF, PDF to text, EXIF viewer, favicon generator, extract frames,
burn-in subtitles, stabilize video and more), each with the library or ffmpeg filter
that is **already installed** to build it.

## Hosted mode

The same code runs as a public website with accounts, as on
[Dokumentz](https://yogan-toolz.vercel.app): the UI on Vercel, sign-in with Supabase
(Google or email + password) and the API in Docker on your own machine, published with
Tailscale Funnel. In hosted mode every API request needs a signed-in user, each user
only sees their own files, downloads use short-lived signed links, requests are rate
limited per user, and YouTube download is off. Files are deleted after 15 minutes idle.

It is off unless configured, so `docker compose up` keeps working as above.
Step-by-step setup: [DEPLOY.md](DEPLOY.md).

## Architecture

```
backend/src/app/
  processors/          one module per operation, never one generic processor
    base.py            shared contract: logging + mandatory output validation
    merge_pdf.py  split_pdf.py  compress_pdf.py  page_numbers.py  watermark_pdf.py ...
    image_resize.py  image_upscale.py  image_remove_background.py ...
    video_to_gif.py  video_trim.py  video_compress.py ...
    youtube_download.py  folder_to_zip.py
  services/            shared, never duplicated inside processors
    file_service.py        upload intake, result registration
    validation_service.py  PDF, image, GIF, video, audio and ZIP output validation
    ffmpeg_service.py      shared ffmpeg subprocess runner for the video tools
    image_service.py       image load/save: EXIF orientation, alpha, encoder settings
    youtube_service.py     the only networked code, restricted to YouTube hosts
    overlay_service.py     draws page numbers and watermarks onto pages
    workspace_service.py   disk layout, TTL purge
    page_selection.py      the "1-5, 8" range syntax, shared by every page tool
    tool_service.py        runs a processor into a result slot
  schemas/             per-tool request/response models
  api/v1/              thin endpoints
  logging_config.py    JSON formatter, filename redaction, audit trail
  config.py            YOGAN_-prefixed settings

frontend/
  app/page.tsx              landing page
  app/pdf|images|videos|files/  one hub per file type
  app/merge-pdf/page.tsx    one page per tool
  app/globals.css           light, hand-drawn design system
  components/               Header, ToolGrid, UploadZone, ToolShell, Doodles ...
  lib/tools.ts              tool registry: drives the nav, hubs and grids
  lib/api.ts                typed API client
```

Three rules hold the design together:

**Output is always validated.** `PDFProcessor.process` reopens every result and
deletes it if invalid, so a processor cannot report success on a file nobody checked.

**Tool pages start empty.** Only the upload control shows until a file passes
validation; options appear after, then Download / Process another once it is done.

**Secrets never travel outward.** Passwords are used once and forgotten: never logged,
stored or echoed. FastAPI's default 422 replays submitted values, so `main.py`
returns only the field and message. The browser keeps a password in memory only.

## Confidentiality

Built for documents that must not leak.

| Property | How |
|---|---|
| Documents unreadable by other accounts | `umask(0o077)` at startup: dirs `0700`, files `0600` |
| Not in `/tmp` | workspace defaults to `~/.local/share/yogan-toolz` |
| Documents do not linger | TTL purge every 5 min, 15 min idle lifetime |
| Filenames stay private | logs carry a digest, not the name (`YOGAN_LOG_FILENAMES=true` to opt in) |
| Passwords never on disk | not logged, not stored; browser holds them in memory only |
| Passwords never echoed | custom 422 handler strips submitted values |
| Everything auditable | JSON audit log, `0600`, at `~/.local/share/yogan-toolz/audit.log` |
| Files never leave the machine | no LLM tools, nothing uploaded anywhere; API binds `127.0.0.1` |
| Only one outbound path | YouTube download, which fetches and never sends |

Audit events: `upload.stored`, `tool.started`, `tool.completed`, `tool.failed`,
`protect.succeeded`, `unlock.succeeded`, `unlock.rejected`, `result.previewed`,
`result.downloaded`, `workspace.purged`. Each carries the operation, ids, sizes, page
counts and duration, never a password, a real filename or document contents.

Known limits, stated plainly: in local mode there is **no authentication**, which is
why the API binds to localhost only. Deleted files are `unlink`ed, not securely wiped.
Do not run it with `--host 0.0.0.0`.

## API reference

```
POST /api/v1/files/upload?kind=pdf|image|video|damaged_pdf|any
                                     multipart -> {file_id, filename, page_count,
                                                   encrypted, kind, details}
POST /api/v1/tools/merge             {file_ids}
POST /api/v1/tools/split             {file_id, mode, pages?, every_n?}
POST /api/v1/tools/remove-pages      {file_id, pages}
POST /api/v1/tools/extract-pages     {file_id, pages}
POST /api/v1/tools/organize          {file_id, order}
POST /api/v1/tools/compress          {file_id, level}
POST /api/v1/tools/repair            {file_id}
POST /api/v1/tools/pdf-to-image      {file_id, image_format, dpi, quality, pages?}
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
POST /api/v1/tools/resize-image      {file_id, width?, height?, mode?, quality?}
POST /api/v1/tools/compress-image    {file_id, quality?}
POST /api/v1/tools/convert-image     {file_id, image_format?, quality?}
POST /api/v1/tools/crop-image        {file_id, x, y, width, height, quality?}
POST /api/v1/tools/rotate-flip-image {file_id, angle?, flip?, quality?}
POST /api/v1/tools/upscale-image     {file_id, scale?, sharpen?, quality?}  2|3|4
POST /api/v1/tools/remove-background {file_id, method?, tolerance?, background_colour?}
POST /api/v1/tools/remove-watermark  {file_id, x, y, width, height, radius?, method?, quality?}
POST /api/v1/tools/auto-enhance      {file_id, strength?, quality?}
POST /api/v1/tools/denoise-image     {file_id, strength?, quality?}
POST /api/v1/tools/compare-images    {left_file_id, right_file_id, left_label?, right_label?, quality?}
POST /api/v1/tools/youtube-info      {url}
POST /api/v1/tools/youtube-download  {url, height}  the ONLY endpoint that makes an outbound call
GET  /api/v1/results/{id}/download   ?preview=true audits it as a view, not a download
GET  /health
```

Tool responses share one shape: `{status, result_id, filename, page_count?,
file_count?, details}`. Full request and response models are in the interactive
docs at http://localhost:8000/docs.

## Tests

```bash
cd backend  && uv run pytest                     # 413 passed, 1 skipped
cd frontend && npm run lint && npx tsc --noEmit
```

## FAQ

**Can I compress or merge a PDF without uploading it?**
Yes. Self-hosted, every file is processed on your own machine and never sent anywhere.

**Does it work offline?**
Yes. Apart from YouTube download, no tool makes a network call.

**Can I add page numbers or a watermark to a PDF?**
Yes. Pick the corner, starting number and pages, or the watermark text, angle and
opacity. Rotated pages are stamped upright, as you see them.

**How much does Compress PDF shrink a scan?**
Balanced brings page images down to 150 DPI and maximum to 96 DPI; a photo-heavy
scan typically shrinks by 90% or more. Text-only PDFs are compressed losslessly.

**Is it a replacement for iLovePDF or Smallpdf?**
For the common tasks (merge, split, compress, convert, watermark, protect, unlock), yes,
with no watermarks, quotas or uploads.

**Is the Dokumentz website free?**
Yes. [Dokumentz](https://yogan-toolz.vercel.app) is free to use, and the code behind
it is open source under the MIT License.

## Contributing

Contributions are welcome: bug fixes, tests, docs and new tools.

1. Fork the repo and create a branch: `git switch -c feat/my-tool`.
2. Set up: `cd backend && uv sync`, `cd ../frontend && npm ci`.
3. Follow [RUNBOOK.md, section 8](RUNBOOK.md#8-adding-a-tool) and the
   [non-negotiables](RUNBOOK.md#9-non-negotiables): output always validated, no
   passwords or filenames in logs, no outbound network calls.
4. Run the checks: `cd backend && uv run pytest`, `cd frontend && npm run lint && npx tsc --noEmit`.
5. Open a pull request with a short description and, for UI changes, a screenshot.

Improved it in your own fork? Please send the change back here as a pull request,
so everyone benefits and the project stays the place where it all comes together.

Pull requests are reviewed and merged by the maintainer only. Full guide:
[CONTRIBUTING.md](CONTRIBUTING.md). Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Found a vulnerability? Do not open a public issue. Report it privately as described
in [SECURITY.md](SECURITY.md).

## License

YOGAN-Toolz is released under the [MIT License](LICENSE).
Copyright (c) 2026 [Ravana Yogan](https://github.com/RavanaYogan).

You are free to use, modify and redistribute it, including commercially, **on the
condition that the copyright notice and the license text are kept** in every copy or
substantial portion of the code. Removing them breaks the license.

**Credit is required.** If you clone, fork, host or build on this project, keep the
notice and credit it visibly, for example in your README, about page or footer:

```markdown
Based on [YOGAN-Toolz](https://github.com/RavanaYogan/YOGAN-Toolz) by
[Ravana Yogan](https://github.com/RavanaYogan), MIT License.
```

**Contribute back.** If you fix or improve something, please open a pull request
here so the change reaches everyone. See [Contributing](#contributing).

Third-party components keep their own licenses. Every Python dependency is
permissive or weak-copyleft (MIT, BSD, Apache-2.0, MPL-2.0); none is AGPL or GPL.
The video tools run the static ffmpeg binary shipped by `imageio-ffmpeg`, a GPL-3.0
build, as a separate program; it is not linked into this code.

Citation metadata is in [CITATION.cff](CITATION.cff), so GitHub shows a "Cite this
repository" button. A star on the repo helps others find it too.
