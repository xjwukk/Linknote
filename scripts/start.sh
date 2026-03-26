#!/bin/zsh
set -euo pipefail

ROOT="/Users/rawley/Desktop/Linknote"
LOG_DIR="$ROOT/logs"
BACKEND_DIR="$ROOT/backend"
FRONTEND_DIR="$ROOT/frontend"

mkdir -p "$LOG_DIR"

if lsof -nP -iTCP:8000 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Backend already running on port 8000"
else
  (
    cd "$BACKEND_DIR"
    if [ ! -d ".venv" ]; then
      python3.13 -m venv .venv
    fi
    source .venv/bin/activate
    pip install -r requirements.txt
    playwright install chromium
    nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > "$LOG_DIR/backend.log" 2>&1 &
    echo $! > "$LOG_DIR/backend.pid"
  )
  echo "Backend started on http://127.0.0.1:8000"
fi

if lsof -nP -iTCP:3000 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Frontend already running on port 3000"
else
  (
    cd "$FRONTEND_DIR"
    export PATH="/opt/homebrew/opt/node@22/bin:$PATH"
    if [ ! -d "node_modules" ]; then
      npm install
    fi
    nohup env NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 NEXT_TELEMETRY_DISABLED=1 npm run dev > "$LOG_DIR/frontend.log" 2>&1 &
    echo $! > "$LOG_DIR/frontend.pid"
  )
  echo "Frontend started on http://localhost:3000"
fi

echo "Done. Logs: $LOG_DIR/backend.log and $LOG_DIR/frontend.log"
