#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
LOG_DIR="$ROOT/logs"
BACKEND_DIR="$ROOT/backend"
FRONTEND_DIR="$ROOT/frontend"

mkdir -p "$LOG_DIR"

is_listening() {
  port="$1"
  if command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
    return $?
  fi
  if command -v netstat >/dev/null 2>&1; then
    netstat -an 2>/dev/null | grep "[\.:]$port .*LISTEN" >/dev/null 2>&1
    return $?
  fi
  return 1
}

if is_listening 8000; then
  echo "Backend already running on port 8000"
else
  (
    cd "$BACKEND_DIR"
    if [ ! -d ".venv" ]; then
      python3 -m venv .venv
    fi
    . .venv/bin/activate
    pip install -r requirements.txt
    HF_ENDPOINT=https://hf-mirror.com python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$LOG_DIR/backend.log" 2>&1 &
    echo $! > "$LOG_DIR/backend.pid"
  )
  echo "Backend started on http://127.0.0.1:8000"
fi

if is_listening 3000; then
  echo "Frontend already running on port 3000"
else
  (
    cd "$FRONTEND_DIR"
    if [ ! -d "node_modules" ]; then
      npm install
    fi
    NEXT_SERVER_API_BASE=http://127.0.0.1:8000 NEXT_PUBLIC_APP_URL=http://127.0.0.1:3000 NEXT_TELEMETRY_DISABLED=1 npm run dev > "$LOG_DIR/frontend.log" 2>&1 &
    echo $! > "$LOG_DIR/frontend.pid"
  )
  echo "Frontend started on http://127.0.0.1:3000"
fi

echo "Done. Logs: $LOG_DIR/backend.log and $LOG_DIR/frontend.log"
