# LinkNote

LinkNote is a **local video downloader** that saves videos and authenticated resources straight to `output/downloads/`.

It provides two entry points:

- **Video URL** — paste any yt-dlp-supported link (Bilibili, YouTube, X/Twitter, TikTok, Douyin, Weibo, etc.) and the file is downloaded locally.
- **Paste curl** — paste any `curl` command copied from browser DevTools; the system replays it verbatim. If the response is an m3u8 / HLS playlist, all segments are downloaded and muxed into mp4 with ffmpeg.

## Start Services

macOS / Linux:

```bash
sh scripts/start.sh
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

## Stop Services

macOS / Linux:

```bash
sh scripts/stop.sh
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

## Local URLs

- frontend: `http://127.0.0.1:3000`
- backend: `http://127.0.0.1:8000`
- backend health: `http://127.0.0.1:8000/api/health`

## API

| Method | Path                  | Body / Query           | Purpose |
|--------|-----------------------|------------------------|---------|
| GET    | `/api/health`         | —                      | Liveness probe |
| POST   | `/api/download/url`   | `?url=https://...`     | yt-dlp download |
| POST   | `/api/download/curl`  | `{"curl": "curl ..."}` | Replay pasted curl |

Response example:

```json
{
  "filename": "video-title.mp4",
  "title": "video title",
  "size": 12345678,
  "path": "E:\\LinkNote\\output\\downloads\\video-title.mp4",
  "source": "url"
}
```

## Runtime Notes

- `ffmpeg` must be installed and on `PATH` (for HLS muxing)
- `yt-dlp` is provided by the backend venv; the providers auto-resolve its path
- All artifacts land flat in `output/downloads/`; filename collisions get a `-1`, `-2` suffix
- HLS downloads materialize in a temp dir; only the final `.mp4` survives
- Logs are written to `logs/backend.log`

## Docs

- documentation index: `docs/README.md`
- API spec: `docs/api-spec.md`
