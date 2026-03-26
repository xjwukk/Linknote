#!/bin/zsh
set -euo pipefail

ROOT="/Users/rawley/Desktop/Linknote"
LOG_DIR="$ROOT/logs"

stop_pid_file() {
  local name="$1"
  local pid_file="$LOG_DIR/$name.pid"
  if [ -f "$pid_file" ]; then
    local pid
    pid=$(cat "$pid_file")
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill "$pid" >/dev/null 2>&1 || true
      echo "Stopped $name (pid $pid)"
    fi
    rm -f "$pid_file"
  fi
}

stop_port() {
  local port="$1"
  local label="$2"
  local pids
  pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$pids" ]; then
    for pid in ${(f)pids}; do
      kill "$pid" >/dev/null 2>&1 || true
      echo "Stopped $label listener on port $port (pid $pid)"
    done
  fi
}

stop_pid_file backend
stop_pid_file frontend
stop_port 8000 backend
stop_port 3000 frontend

echo "Done."
