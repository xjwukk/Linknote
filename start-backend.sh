#!/bin/zsh
set -e

cd /Users/rawley/Desktop/Linknote/backend

if [ ! -d ".venv" ]; then
  python3.13 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
