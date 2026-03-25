#!/bin/zsh
set -e

cd /Users/rawley/Desktop/Linknote/frontend

export PATH="/opt/homebrew/opt/node@22/bin:$PATH"

if [ ! -d "node_modules" ]; then
  npm install
fi

NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 \
NEXT_TELEMETRY_DISABLED=1 \
npm run dev
