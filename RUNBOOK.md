# Runbook

Operational guide: setup, running, testing, adding tools, and troubleshooting.

## 1. Prerequisites

Everything below is needed on a machine that has never seen this repo. Nothing
else is: there is no database, no message broker, no cloud account, no API key.

| Requirement | Version tested | Needed for | Check |
|---|---|---|---|
| Python | 3.12 (3.12+ required) | backend | `python3 -V` |
| uv | 0.12 | backend deps and venv | `uv --version` |
| Node.js | 24 (>= 20.9 required by Next 16) | frontend | `node -v` |
| npm | 11 (ships with Node) | frontend deps | `npm -v` |
| tesseract | 5.3 | OCR PDF only | `tesseract --version` |
| ghostscript | 10.x | OCR PDF, PDF to PDF/A only | `gs --version` |

Install uv if it is missing (it also fetches a matching Python for you, so a box
without 3.12 still works):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # or: pipx install uv
```

Install the two system packages — needed by 2 of the 18 tools, so the other 16
work without them:

```bash
sudo ./scripts/install-system-deps.sh   # Debian/Ubuntu
```

That script installs `tesseract-ocr`, `tesseract-ocr-eng`, `ghostscript` and
`qpdf`. For OCR in other languages, add the matching data package
(`tesseract-ocr-fra`, `-deu`, ...) — the language code sent by the UI must have
one installed or OCR fails. `qpdf` is the CLI only, for manual debugging:
`pikepdf` bundles `libqpdf`, so encrypt, unlock, repair and compress work
without it.

**Do not install a system ffmpeg.** Video to GIF uses the static binary inside
the `imageio-ffmpeg` wheel, which is what the tests run against. A system copy
is ignored.

On non-Debian systems install the equivalents by hand: Fedora
`sudo dnf install tesseract tesseract-langpack-eng ghostscript qpdf`, Arch
`sudo pacman -S tesseract tesseract-data-eng ghostscript qpdf`, macOS
`brew install tesseract ghostscript qpdf`.

### What gets installed for you

Nothing here needs a manual step; both package managers read a lockfile. This is
only so you know what is on the box and why.

Backend (`backend/pyproject.toml`, pinned by `backend/uv.lock`):

| Package | Why |
|---|---|
| `fastapi`, `uvicorn[standard]`, `python-multipart` | the HTTP API and file uploads |
| `pydantic-settings` | the `YOGAN_`-prefixed configuration |
| `pypdf` | merge, split, rotate, remove/extract/organize pages |
| `pikepdf` | protect, unlock, repair, compression structure (bundles libqpdf) |
| `PyMuPDF` | rendering: PDF to JPG, crop, watermark placement |
| `Pillow` | image encode/decode, JPG to PDF, GIF output checks |
| `ocrmypdf` | OCR PDF and PDF to PDF/A (calls tesseract and ghostscript) |
| `imageio-ffmpeg` | Video to GIF; bundles a static ffmpeg 7.x |
| `pytest`, `httpx` | dev group: test runner and the API test client |

Frontend (`frontend/package.json`, pinned by `frontend/package-lock.json`):

| Package | Why |
|---|---|
| `next`, `react`, `react-dom` | the app itself |
| `tailwindcss`, `@tailwindcss/postcss` | styling engine behind the glass design system |
| `lucide-react` | tool and UI icons |
| `pdfjs-dist` | client-side page thumbnails for the page-picker tools |
| `typescript`, `eslint`, `eslint-config-next`, `@types/*` | dev only |

## 2. First-time setup

Three commands from a fresh clone:

```bash
cd backend && uv sync          # creates backend/.venv, installs runtime + dev deps
cd ../frontend && npm ci       # installs exactly what package-lock.json pins
cd .. && ./scripts/start.sh    # starts both halves
```

`uv sync` reads `pyproject.toml` and `uv.lock`, creates `backend/.venv` itself,
and downloads a Python 3.12 if the machine has none. Do not create a venv by
hand and do not `pip install` into it — that diverges from the lockfile.

If uv cannot be installed on the box, the pip path still works and installs the
same set:

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # runtime + pytest + httpx
```

Use `npm install` instead of `npm ci` only when you intend to update the lockfile.

npm 11 prints a warning that `sharp` and `unrs-resolver` have install scripts it
did not run. Leave it alone: the build and the app work without them, because
nothing here uses `next/image`. Approving them (`npm approve-scripts sharp`) is
optional and only matters if image optimisation is added later.

**The first frontend build needs network access.** `app/layout.tsx` pulls the
Geist fonts through `next/font/google`, which downloads them at build time and
caches them under `frontend/.next/cache`. An air-gapped machine will fail the
first `npm run dev` or `npm run build` on that fetch; copy a warm `.next/cache`
across, or swap the font import for a local one. Everything else — including all
document processing — is fully offline.

### Verify the install before trusting it

```bash
cd backend  && uv run pytest -q                 # expect: 207 passed
cd ../frontend && npx tsc --noEmit && npm run build
curl -s localhost:8000/health                   # expect: {"status":"ok"}
```

The suite is not gated on the system packages: if tesseract or ghostscript is
missing, the OCR and PDF/A tests **fail** rather than skip. That is the signal to
rerun `scripts/install-system-deps.sh`.

## 3. Run locally

One command starts both and stops both on Ctrl-C:

```bash
./scripts/start.sh
```

It refuses to start if a port is already taken, and waits for the API to answer
before pointing you at the UI. The two halves are useless apart: with the API
down the page still loads and every upload fails.

Or run them yourself, in two terminals.

```bash
# Terminal 1 — API on :8000
cd backend
.venv/bin/python -m uvicorn app.main:app --app-dir src --reload --port 8000

# Terminal 2 — web on :3000
cd frontend
npm run dev
```

Open http://localhost:3000. Check the API with `curl localhost:8000/health`
(expects `{"status":"ok"}`). Interactive API docs: http://localhost:8000/docs.

### When :3000 or :8000 is already taken

`start.sh` refuses to start rather than fight for a port. Free it, or run the two
halves by hand on different ports. The API only accepts browser origins it is
told about, so a moved web port must also be given to the API:

```bash
# API on :8000, told to trust a web server on :3001
YOGAN_CORS_ORIGINS='["http://localhost:3001"]' \
  backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend/src --port 8000

# web on :3001
cd frontend && npm run dev -- -p 3001
```

Moving the *API* off :8000 instead needs the frontend pointed at it:
`NEXT_PUBLIC_API_BASE=http://localhost:8100 npm run dev`. It is read at build
time as well as in dev, so rebuild after changing it.

## 4. Configuration

Backend settings read from env with the `YOGAN_` prefix (`backend/src/app/config.py`):

| Variable | Default | Meaning |
|---|---|---|
| `YOGAN_WORKSPACE_ROOT` | `~/.local/share/yogan-toolz/workspace` | where uploads and results are written |
| `YOGAN_WORKSPACE_TTL_SECONDS` | `900` | idle time after which files are purged |
| `YOGAN_MAX_UPLOAD_BYTES` | `104857600` | 100 MB upload cap |
| `YOGAN_CORS_ORIGINS` | `["http://localhost:3000"]` | allowed browser origins |
| `YOGAN_AUDIT_LOG_FILE` | `~/.local/share/yogan-toolz/audit.log` | JSON audit trail, created `0600` |
| `YOGAN_LOG_FILENAMES` | `false` | log real filenames instead of digests |

Frontend: `NEXT_PUBLIC_API_BASE` (default `http://localhost:8000`).

Uploaded and processed files are deleted once past the TTL by a purge loop that
runs every 5 minutes, plus once at startup. The TTL counts *idle* time: reading
a file resets its clock, so work in progress is never purged out from under you.
Abandoned files still expire on schedule.

## 5. Tests

```bash
cd backend  && uv run pytest                 # 207 processor + API tests
cd frontend && npm run lint && npx tsc --noEmit
cd frontend && npm run build                 # catches build-only failures
```

## 6. Manual smoke test

With both servers running:

```bash
A=$(curl -s -F "file=@a.pdf" localhost:8000/api/v1/files/upload | jq -r .file_id)
B=$(curl -s -F "file=@b.pdf" localhost:8000/api/v1/files/upload | jq -r .file_id)
R=$(curl -s -X POST localhost:8000/api/v1/tools/merge \
      -H 'Content-Type: application/json' \
      -d "{\"file_ids\":[\"$A\",\"$B\"]}" | jq -r .result_id)
curl -s -o merged.pdf localhost:8000/api/v1/results/$R/download
```

Confirm the result opens and has the combined page count. Never treat a
`"status":"completed"` response as proof — open the file.

The video path exercises the bundled ffmpeg, so it is worth running once on a new
machine:

```bash
V=$(curl -s -F "file=@clip.mp4" 'localhost:8000/api/v1/files/upload?kind=video' | jq -r .file_id)
R=$(curl -s -X POST localhost:8000/api/v1/tools/video-to-gif \
      -H 'Content-Type: application/json' \
      -d "{\"file_id\":\"$V\",\"duration\":2,\"fps\":12,\"width\":320}" | jq -r .result_id)
curl -s -o out.gif localhost:8000/api/v1/results/$R/download
```

Open `out.gif` and check it moves. A single-frame GIF would have been rejected by
output validation, so a file that plays is the proof.

## 7. Moving the project to another machine

The repo is the whole product. Copy it, run the three commands in section 2, and
it works — provided the copy is clean.

**Copy:** everything tracked in git. The two lockfiles (`backend/uv.lock`,
`frontend/package-lock.json`) are what make the other machine identical, so they
must travel with it.

**Do not copy** these; they are machine-specific and will break or mislead:

| Path | Why not |
|---|---|
| `backend/.venv/` | absolute paths and a platform-specific interpreter baked in. `uv sync` rebuilds it |
| `frontend/node_modules/` | native binaries (sharp, unrs-resolver) built for the source machine. `npm ci` rebuilds it |
| `frontend/.next/` | build output; stale artifacts produce confusing failures |
| `backend/__pycache__/`, `*.pyc` | stale bytecode |
| `~/.local/share/yogan-toolz/` | not in the repo, but note it exists: the workspace and audit log are per-user data, never part of a transfer |

A clean transfer, ignoring exactly those:

```bash
rsync -a --exclude .venv --exclude node_modules --exclude .next \
      --exclude __pycache__ --exclude .git \
      YOGAN-Toolz/ user@other-machine:~/YOGAN-Toolz/
```

Then on the target machine:

```bash
cd ~/YOGAN-Toolz
sudo ./scripts/install-system-deps.sh   # only if OCR / PDF-A are wanted
cd backend && uv sync
cd ../frontend && npm ci
cd .. && ./scripts/start.sh
```

Network is needed for exactly three things, all at install time: uv fetching
Python wheels, npm fetching packages, and the first Next build fetching the Geist
fonts. After that the app makes no outbound calls at all — it processes
documents entirely offline.

Nothing else carries over: no database to migrate, no config file to hand-edit,
no secrets to provision. Settings are env vars with working defaults (section 4),
so an untouched machine runs correctly.

## 8. Adding a tool

Follow the order below. Finish one tool completely before starting the next;
do not leave several half-built.

1. Processor in `backend/src/app/processors/<tool>.py`, subclassing `PDFProcessor`.
   Implement `_run` only. Return the expected page count so the base class
   validates the output for you.
2. Unit tests for the processor, including the failure paths.
3. Request schema in `schemas/`, endpoint in `api/v1/tools/`, register the router
   in `main.py`.
4. API tests.
5. Page at `frontend/app/<slug>/page.tsx`.
6. Entry in `frontend/lib/tools.ts` with `available: true` and the `domain` that
   decides which hub it appears under (`pdf`, `image` or `video`) — the domain is
   the file you bring the tool, not the file it returns.
7. Run the full workflow in a browser and open the output file.

### Library choice per tool

Pick the mature library for the operation rather than forcing everything through one.

| Operation | Library |
|---|---|
| Merge, Split, Rotate, Remove/Extract/Organize pages | `pypdf` |
| Protect, Unlock, Repair, compression structure | `pikepdf` |
| PDF to JPG, image recompression, thumbnails | `PyMuPDF` |
| Image encoding (WEBP) | `Pillow` |
| OCR PDF | `ocrmypdf` + tesseract |
| PDF to PDF/A | `ocrmypdf` + ghostscript, OCR disabled |
| Video to GIF | `imageio-ffmpeg` (bundled static ffmpeg), two-pass palette |

Do not add a dependency if one already present handles the operation reliably.

## 9. Non-negotiables

- **Never report success before validating output.** The `PDFProcessor` base
  enforces this; do not bypass it by calling `_run` directly.
- **Never log passwords, API keys, or document contents.** `Protect PDF` and
  `Unlock PDF` take passwords — they must not appear in logs or error messages.
- **Never echo a submitted value in an error.** FastAPI's default 422 replays the
  offending input, which would leak a password. `main.py` installs a
  `RequestValidationError` handler that strips `input`/`ctx` and returns only the
  field location and message. Do not remove it, and do not add a handler that
  reflects request bodies.
- **Unlock is not a cracker.** It removes protection from a PDF the user can
  already open. Wrong-password errors stay vague on purpose — they must not
  confirm anything about the password.
- **No `print()`.** Use `logging.getLogger(__name__)` with `extra={...}`.
- **Reserved log keys.** `extra=` must not use `filename`, `module`, `message`,
  `args`, or `name` — Python's `LogRecord` owns them and raises `KeyError` at
  runtime. Use a different key, as the code does with `file`.
- **Log filenames through `file_label()`**, never raw. The formatter also scrubs
  any key named password/secret/token as a backstop.
- **Every tool page starts with upload only.** No controls until a file validates.

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `uv: command not found` | uv not installed | `curl -LsSf https://astral.sh/uv/install.sh \| sh`, then restart the shell |
| `No 'pyproject.toml' found` from `uv sync` | run from the repo root | run it from `backend/` |
| npm install fails on an engine check | Node older than 20.9 | install Node 20.9+ (24 is what this was tested on) |
| Build fails fetching fonts | no network on first build | see section 2: `next/font/google` downloads Geist once |
| `OCR is unavailable: tesseract or ghostscript is not installed.` | system packages missing | `sudo ./scripts/install-system-deps.sh` |
| OCR fails only for one language | that language pack is missing | `sudo apt-get install tesseract-ocr-<lang>` |
| Backend imports fail after a `git pull` | new dependency in the lockfile | `cd backend && uv sync` |
| Frontend behaves oddly after a pull | stale build output or deps | `rm -rf frontend/.next && npm ci` |
| `KeyError: "Attempt to overwrite 'filename' in LogRecord"` | reserved key in `extra=` | rename the key |
| Browser upload fails, API fine via curl | CORS | add the origin to `YOGAN_CORS_ORIGINS` |
| `File not found or expired.` | idle longer than the TTL | re-upload, or raise `YOGAN_WORKSPACE_TTL_SECONDS` |
| `Cannot reach the PDF service` | the API is not running | `./scripts/start.sh`, or start uvicorn per section 3 |
| `The video could not be converted.` | codec ffmpeg cannot decode, or a wedged encode | try a shorter clip, a smaller width, or re-encode the source to H.264 |
| Port 3000 taken by another project | e.g. a Grafana container | run the web half on another port and add that origin to `YOGAN_CORS_ORIGINS` |
| Uploads fail but the page loads | same: the API is down, the UI is not | the UI is static; it needs the API on :8000 |
| `ModuleNotFoundError: app` | running uvicorn without `--app-dir src` | add the flag |
| OCR or PDF/A fails on a dependency | system package missing | `sudo ./scripts/install-system-deps.sh` |
| Frontend can't reach API | wrong base URL | set `NEXT_PUBLIC_API_BASE` |
| Stale page after a code change | an old dev server still holds :3000 | `ss -ltnp \| grep :3000`, then kill that PID |

## 11. Reading the audit trail

Every operation lands in `~/.local/share/yogan-toolz/audit.log` as one JSON
object per line, owner-readable only.

```bash
# Everything that happened, newest last
python3 -c "
import json,sys
for line in open('$HOME/.local/share/yogan-toolz/audit.log'):
    r = json.loads(line)
    if r.get('event'):
        print(r['timestamp'], r['event'], r.get('operation',''), r.get('file',''))
"

# Failed password attempts only
grep unlock.rejected ~/.local/share/yogan-toolz/audit.log
```

Events: `upload.stored`, `tool.started`, `tool.completed`, `tool.failed`,
`protect.succeeded`, `unlock.succeeded`, `unlock.rejected`, `result.previewed`,
`result.downloaded`, `workspace.purged`.

`result.previewed` is the UI rendering an image or GIF result inline
(`?preview=true`). It is separated from `result.downloaded` on purpose: a
preview is not a download, and an audit trail that conflates them cannot answer
"what did this user actually take off the machine".

`file` is a digest of the filename, not the name. Set `YOGAN_LOG_FILENAMES=true`
if you accept real names in the log. Passwords never appear under any setting —
the formatter scrubs any key named password/secret/token as a backstop.

## 12. Current status

18 tools, all working end-to-end. The catalog is closed: every card does
something. Office conversions, Scan to PDF, and the LLM tools (AI Summarizer,
Translate) were removed — the last two because they would have sent documents to
a third-party API.

| Tool | Verified behaviour |
|---|---|
| Merge PDF | 100 files -> one document; order respected |
| Split PDF | ranges -> one PDF; every-page / every-N -> ZIP |
| Remove pages | removing 2-4 of 8 leaves pages 1, 5, 6, 7, 8 |
| Extract pages | "1, 5-6" yields exactly those three pages |
| Organize PDF | drag-reorder and delete, verified by page labels |
| Compress PDF | 57 KB scan -> 37 KB (34.8%) at maximum |
| Repair PDF | chopped xref table -> all 8 pages recovered |
| OCR PDF | image-only scan becomes searchable ("" -> "INVOICE 2026") |
| PDF to JPG | 1 page -> bare image; many -> ZIP; 300 DPI -> 2480x3509 px |
| PDF to PDF/A | output carries pdfaid part=2 conformance=B; text preserved |
| Rotate PDF | /Rotate set per page; two 90 turns accumulate to 180 |
| Protect PDF | AES-256 verified (bits=256, aesv3, R=6); wrong password refused |
| Unlock PDF | encryption removed, pages intact; wrong password rejected |
| Add page numbers | position and start number honoured on every page |
| Add watermark | text stamped at the chosen opacity, angle and size |
| Crop PDF | margins trimmed on one page or the whole document |
| JPG to PDF | images ordered, oriented and margined into one PDF |
| Video to GIF | 4s 640x360 clip -> 320x180 boomerang GIF, 47 frames, 420 KB |

Confidentiality is tested, not asserted: `tests/test_security_hardening.py`
asserts documents are `0600`, filenames are redacted, every operation emits an
audit event, and no password reaches a log or a response.

Nothing is pending. If you want another tool, add the vertical per section 8 and
flip `available` last.
