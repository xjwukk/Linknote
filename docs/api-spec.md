# API Spec

All endpoints live under `/api/`. CORS is wide open (`*`) — this is a local-only tool.

## GET `/api/health`
- Liveness probe.
- Response: `{"status": "ok"}`

## POST `/api/download/url`
- Download a single video via yt-dlp.
- Works for any yt-dlp-supported site (Bilibili, YouTube, X/Twitter, TikTok, Douyin, Weibo, etc.).
- Query: `?url=https://example.com/video/123`
- Response 200:

```json
{
  "filename": "video-title.mp4",
  "title": "video title",
  "size": 12345678,
  "path": "E:\\LinkNote\\output\\downloads\\video-title.mp4",
  "source": "url",
  "content_type": "video/mp4"
}
```

- Errors:
  - `400` — `url` is missing or invalid
  - `502` — yt-dlp / upstream site failed; `detail` carries the message
  - `500` — internal error (e.g. yt-dlp binary not found)

## POST `/api/download/curl`
- Replay a pasted `curl` command (from browser DevTools "Copy as cURL") and save the response to disk.
- If the response is an m3u8 / HLS playlist, all `.ts` segments + AES keys are downloaded and muxed into `.mp4` via ffmpeg.
- Request type: `application/json`
- Body:

```json
{
  "curl": "curl 'https://example.com/path?token=abc' -H 'Cookie: session=xyz'"
}
```

- Response 200:

```json
{
  "filename": "download.mp4",
  "title": "download",
  "size": 12345678,
  "path": "E:\\LinkNote\\output\\downloads\\download.mp4",
  "source": "curl",
  "content_type": "video/mp4"
}
```

- Errors:
  - `400` — `curl` could not be parsed (no URL, not a curl command, non-http(s) target)
  - `404` — upstream returned 404
  - `502` — upstream / m3u8 / ffmpeg failure; `detail` carries the message
  - `500` — internal error (e.g. ffmpeg binary not found)

## Output

- All downloads land in `output/downloads/`. Files are flat — no per-task subdirectories.
- Filename collisions get a `-1`, `-2` suffix automatically.
- HLS downloads materialize in a temp dir; only the final `.mp4` survives.
