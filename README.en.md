# Linknote

Local-first single-link workspace for exporting original assets, extracted text, and AI-organized markdown notes.

Current input modes:
- URL input for articles, posts, and future remote videos
- Local video upload with original video export

## Backend
```bash
cd /Users/rawley/Desktop/Linknote/backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Frontend
```bash
cd /Users/rawley/Desktop/Linknote/frontend
npm install
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 npm run dev
```

## Current Status
- Article pipeline is implemented end-to-end
- Bilibili and Xiaohongshu providers are scaffolded
- Local video upload is implemented with original video export
- Local ASR pipeline is wired with `funasr` and `ffmpeg`
- If ASR dependencies or runtime fail, Linknote falls back to a diagnostic placeholder transcript
- Article extraction now uses layered fetching: browser-like HTTP retrieval, readability-style extraction, and Playwright fallback

## Stable Runtime Baseline
- Python `3.13.12`
- Node.js `22.22.1` LTS
- Next.js `15.5.7`

## ASR Notes
- Install backend dependencies again after pulling the latest changes
- Ensure `ffmpeg` is installed and configured in Settings
- Uploaded video tasks now try to produce a real `transcript.txt` and `segments.json`

## Article Extraction Notes
- Some sites such as Zhihu may block anonymous access even with browser fallback
- The current article pipeline supports:
  - browser-like HTTP fetching
  - `trafilatura`-based main-content extraction
  - Playwright browser fallback for harder sites
- For strongly protected sites, a logged-in cookie or site-specific authorization flow may still be required
