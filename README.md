# YOGAN-Toolz

A document, image and video toolkit. Every tool is an independent vertical — its own page, processor,
validation, endpoint, and tests — sharing only the file, validation, and
workspace services.

**Status:** 18 tools, all working end-to-end. The catalog is deliberately closed
— every card on the home grid does something. Nothing is aspirational.

**It runs entirely on your machine.** No cloud, no API keys, no telemetry, no
network calls of any kind. The two tools that would have needed an LLM (AI
Summarizer, Translate) were removed rather than send documents to a third party.

See [RUNBOOK.md](RUNBOOK.md) for setup, running, testing, and troubleshooting.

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

Sixteen of the eighteen tools need nothing extra. OCR PDF and PDF to PDF/A need
tesseract and ghostscript: `sudo ./scripts/install-system-deps.sh`. Video to GIF
needs no system package — `imageio-ffmpeg` ships its own static ffmpeg binary.

## Architecture

```
backend/src/app/
  processors/          one module per operation — never one generic processor
    base.py            shared contract: logging + mandatory output validation
    merge_pdf.py  split_pdf.py  remove_pages.py  extract_pages.py
    organize_pdf.py  compress_pdf.py  repair_pdf.py  ocr_pdf.py
    pdf_to_image.py  pdf_to_pdfa.py  rotate_pdf.py
    protect_pdf.py  unlock_pdf.py  video_to_gif.py
  logging_config.py    JSON formatter, filename redaction, audit trail
  services/            shared, never duplicated inside processors
    file_service.py        upload intake, result registration
    validation_service.py  PDF and video inspection; PDF, image, GIF and ZIP
                           output validation
    workspace_service.py   disk layout, TTL purge
    page_selection.py      the "1-5, 8" range syntax, shared by every page tool
    tool_service.py        runs a processor into a result slot
  schemas/             per-tool request/response models
  api/v1/              thin endpoints
    files.py           POST /api/v1/files/upload
    results.py         GET  /api/v1/results/{id}/download
    tools/            merge, split, pages, optimize, convert, edit, security,
                      media
  config.py            YOGAN_-prefixed settings

frontend/
  app/page.tsx              landing: the choice between the three hubs
  app/pdf|images|videos/    one hub per domain — a tool lives on the hub for the
                            file you bring it, not the file it returns
  app/merge-pdf/page.tsx    one page per tool
  app/globals.css           the liquid-glass design system: aurora backdrop,
                            glass panes, rim refraction, motion
  components/               Header, ToolGrid, UploadZone, ToolShell, CompletedState,
                            HubHeader
  lib/tools.ts              tool registry — drives the nav, hubs, grids, categories
  lib/api.ts                typed API client
```

Three rules hold the design together:

**Output is always validated.** `PDFProcessor.process` reopens every result and
deletes it if invalid — so a processor structurally cannot report success on a
file nobody verified. The output suffix picks the check: `.zip` as an archive,
`.pdf` as a PDF, anything else as an image.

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
| Nothing leaves the machine | no LLM tools, no outbound calls; API binds `127.0.0.1` |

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
GET  /api/v1/results/{id}/download   -> the PDF, image, GIF, or ZIP
                                     ?preview=true audits it as a view, not a download
GET  /health
```

Tool responses share one shape: `{status, result_id, filename, page_count?,
file_count?, details}`. `page_count` is set for single PDFs, `file_count` for
ZIPs, and `details` carries tool-specific facts such as compression sizes.

`kind=video` is validated by decoding: the bundled ffmpeg opens the file and
reports its first video stream, and the `details` on the upload response carry
that clip's duration, resolution and frame rate for the tool page to work from.

`kind=damaged_pdf` checks the PDF signature only — Repair's input cannot pass
the normal readable-PDF check, which is the whole reason it needs repairing.

Interactive docs at http://localhost:8000/docs.

## Tests

```bash
cd backend  && uv run pytest                     # 207 tests
cd frontend && npm run lint && npx tsc --noEmit
```
