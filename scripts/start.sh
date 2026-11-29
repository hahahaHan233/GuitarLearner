#!/usr/bin/env bash
# Launch Guitar Leaner (FastAPI + Vite) from the repo root, whether invoked
# from scripts/ or from the project root.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-python3}"
PREFERRED_API_PORT="${API_PORT:-8000}"
PREFERRED_UI_PORT="${UI_PORT:-5173}"
BACKGROUND=0
if [[ "${1:-}" == "--background" ]]; then
  BACKGROUND=1
fi

port_in_use() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    ss -tlnH "sport = :$port" 2>/dev/null | grep -q .
  else
    python3 - "$port" <<'PY'
import socket, sys
port = int(sys.argv[1])
s = socket.socket()
try:
    s.bind(("127.0.0.1", port))
except OSError:
    sys.exit(0)
finally:
    s.close()
sys.exit(1)
PY
  fi
}

find_port() {
  local start="$1"
  local port="$start"
  local i
  for i in 0 1 2 3 4 5 6 7 8 9; do
    port=$((start + i))
    if ! port_in_use "$port"; then
      echo "$port"
      return 0
    fi
  done
  echo "No free port found near $start" >&2
  return 1
}

API_PORT="$(find_port "$PREFERRED_API_PORT")"
UI_PORT="$(find_port "$PREFERRED_UI_PORT")"

if [[ ! -d "$ROOT/backend/.venv" ]]; then
  echo "Creating backend virtualenv..."
  "$PYTHON" -m venv "$ROOT/backend/.venv"
fi

# shellcheck disable=SC1091
source "$ROOT/backend/.venv/bin/activate"
python -m pip install -q -r "$ROOT/backend/requirements.txt"

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Installing frontend dependencies..."
  (cd "$ROOT/frontend" && npm install)
fi

mkdir -p "$ROOT/backend/data"

echo "Starting API on http://127.0.0.1:${API_PORT}"
echo "Starting UI  on http://127.0.0.1:${UI_PORT}"
if [[ "$API_PORT" != "8000" ]]; then
  echo "Note: API is not on 8000. The Vite proxy in frontend/vite.config.js still targets 8000 by default."
  echo "      Either free port 8000, or temporarily point the proxy at this port."
fi

(
  cd "$ROOT/backend"
  python -m uvicorn app.main:app --reload --host 127.0.0.1 --port "$API_PORT"
) &
API_PID=$!

(
  cd "$ROOT/frontend"
  npm run dev -- --host 127.0.0.1 --port "$UI_PORT"
) &
UI_PID=$!

echo "$API_PID" > "$ROOT/.api.pid"
echo "$UI_PID" > "$ROOT/.ui.pid"

echo
echo "Guitar Leaner is starting"
echo "  API     http://127.0.0.1:${API_PORT}"
echo "  API docs http://127.0.0.1:${API_PORT}/docs"
echo "  UI      http://127.0.0.1:${UI_PORT}"
echo "  PIDs    API=${API_PID}  UI=${UI_PID}"
echo

cleanup() {
  kill "$API_PID" "$UI_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

if [[ "$BACKGROUND" -eq 1 ]]; then
  trap - EXIT
  exit 0
fi

wait
