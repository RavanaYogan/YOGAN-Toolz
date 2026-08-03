#!/usr/bin/env bash
# Starts the API and the web UI together, and stops both on Ctrl-C.
#
#   ./scripts/start.sh
#
# Exists because the two halves are useless apart: with the API down the UI
# loads fine and every upload fails.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$PWD"

if [[ ! -x "$ROOT/backend/.venv/bin/python" ]]; then
  echo "Backend venv missing. Run:" >&2
  echo "  cd backend && uv sync" >&2
  exit 1
fi
if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Frontend deps missing. Run:  cd frontend && npm install" >&2
  exit 1
fi

for port in 8000 3000; do
  if ss -ltn "sport = :$port" 2>/dev/null | grep -q LISTEN; then
    echo "Port $port is already in use. Stop the old server first:" >&2
    echo "  pkill -f 'uvicorn app.main:app'   # API" >&2
    echo "  pkill -f next-server              # web" >&2
    exit 1
  fi
done

pids=()
cleanup() {
  echo
  echo "Stopping..."
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting API on :8000 ..."
(cd "$ROOT/backend" && exec .venv/bin/python -m uvicorn app.main:app \
  --app-dir src --port 8000) &
pids+=($!)

# Do not advertise the UI until the API can actually answer.
for _ in $(seq 60); do
  if curl -sf http://localhost:8000/health >/dev/null 2>&1; then break; fi
  sleep 0.5
done
if ! curl -sf http://localhost:8000/health >/dev/null 2>&1; then
  echo "API failed to start. Check the output above." >&2
  exit 1
fi
echo "API ready."

echo "Starting web on :3000 ..."
(cd "$ROOT/frontend" && exec npm run dev) &
pids+=($!)

for _ in $(seq 90); do
  if curl -sf http://localhost:3000 >/dev/null 2>&1; then break; fi
  sleep 0.5
done

echo
echo "  Open http://localhost:3000"
echo "  Audit log: ${YOGAN_AUDIT_LOG_FILE:-$HOME/.local/share/yogan-toolz/audit.log}"
echo "  Ctrl-C stops both."
echo
wait
