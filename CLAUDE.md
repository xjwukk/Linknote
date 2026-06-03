# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Linknote is a **local video downloader**. It exposes two paths:

1. **Video URL** — paste any yt-dlp-supported link (Bilibili, YouTube, X/Twitter, TikTok, Douyin, Weibo, etc.) and the file is saved to `output/downloads/`.
2. **Paste curl** — paste a request copied from browser DevTools ("Copy as cURL"). The system replays it verbatim; if the response is an m3u8 / HLS playlist it auto-downloads all segments and muxes them with ffmpeg.

There is no transcription, no LLM, no note generation, no task history. Submit a request, wait for the file, done.

## Project Structure

```
backend/                       # FastAPI backend (Python 3.11+)
  app/
    api/routes/download.py     # The only router — two POST endpoints + health
    core/
      intake/curl_parser.py    # Parse a pasted curl into a requests.Request
      providers/
        bilibili.py            # yt-dlp downloader (works for any yt-dlp site)
        generic_curl.py        # Replay curl, handle m3u8/HLS via ffmpeg
    utils/paths.py             # OUTPUT_ROOT, DOWNLOADS_DIR
  settings.json                # Runtime config (paths, ffmpeg/ytdlp binary)
  requirements.txt             # fastapi, uvicorn, pydantic, requests, yt-dlp

frontend/                      # Next.js 15 frontend (React 19, TypeScript)
  app/page.tsx                 # Single page with two input cards
  components/
    home/hero-input.tsx        # URL card + curl card
    layout/{app-shell,top-nav,locale-provider}.tsx
  lib/{api,types,constants,format}.ts

output/
  downloads/                   # All downloaded files land here (flat)

scripts/                       # start.ps1 / start.sh + stop equivalents
```

## API

| Method | Path                  | Body / Query           | Returns |
|--------|-----------------------|------------------------|---------|
| GET    | `/api/health`         | —                      | `{"status":"ok"}` |
| POST   | `/api/download/url`   | `?url=https://...`     | `DownloadResult` JSON |
| POST   | `/api/download/curl`  | `{"curl": "curl ..."}` | `DownloadResult` JSON |

`DownloadResult`:

```json
{
  "filename": "video-title.mp4",
  "title": "video title",
  "size": 12345678,
  "path": "E:\\LinkNote\\output\\downloads\\video-title.mp4",
  "source": "url" | "curl",
  "content_type": "video/mp4"
}
```

Errors:
- `400` — curl command unparseable / wrong shape
- `404` — upstream returned 404
- `502` — upstream site / yt-dlp failed; `detail` carries the message
- `500` — server-side issue (binary missing, disk full, etc.)

## Commands

### Backend
```bash
cd backend
./.venv/Scripts/python -m pip install -r requirements.txt   # Windows
./.venv/Scripts/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev     # http://127.0.0.1:3000
npm run build   # Production build
```

Or use the wrapper scripts:
```bash
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1   # starts both
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

## Important Notes

- **ffmpeg** must be on PATH (or next to the Python executable) for HLS muxing
- **yt-dlp** is installed in the venv; the providers auto-resolve its path
- Files are written **flat** into `output/downloads/` (no per-task subdirs)
- Filename collisions get a `-1`, `-2` suffix automatically
- HLS downloads materialize in a temp dir; only the final `.mp4` survives in `output/downloads/`
- CORS is wide open (`*`) — local-only tool, no auth
