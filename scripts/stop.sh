#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
LOG_DIR="$ROOT/logs"

stop_pid_file() {
  name="$1"
  pid_file="$LOG_DIR/$name.pid"
  if [ -f "$pid_file" ]; then
    pid=$(cat "$pid_file")
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill "$pid" >/dev/null 2>&1 || true
      echo "Stopped $name (pid $pid)"
    fi
    rm -f "$pid_file"
  fi
}

stop_port() {
  port="$1"
  label="$2"
  if command -v lsof >/dev/null 2>&1; then
    pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
    if [ -n "$pids" ]; then
      for pid in $pids; do
        kill "$pid" >/dev/null 2>&1 || true
        echo "Stopped $label listener on port $port (pid $pid)"
      done
    fi
  fi
}

stop_pid_file backend
stop_pid_file frontend
stop_port 8000 backend
stop_port 3000 frontend

echo "Done."
