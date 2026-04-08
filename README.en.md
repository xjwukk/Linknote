# LinkNote

LinkNote is a local-first workspace for turning long-form content into reusable notes.

It can:
- download or ingest source content locally
- extract text from articles and videos
- generate structured markdown notes with AI
- keep all task artifacts under the local `output/` directory

## Current Capabilities

Supported inputs:
- article URL
- local video upload
- authenticated Knowledge Planet video `curl (cmd)` input

Current processing flow:
- source detection and ingestion
- original asset export
- transcript generation
- AI summary and note generation
- markdown rendering and file download

## Long Video ASR

The project now uses two ASR paths:
- `SenseVoiceSmall` for shorter audio
- `faster-whisper medium` for audio longer than 10 minutes

Current automatic rule:
- audio duration `<= 10 minutes`: `SenseVoiceSmall`
- audio duration `> 10 minutes`: `faster-whisper medium`

Why this split exists:
- `SenseVoiceSmall` is faster for short clips
- `faster-whisper medium` is more stable for long-form course and lecture audio

## Knowledge Planet Video Import

The home page supports pasting a full Windows `curl (cmd)` copied from a Knowledge Planet video request.

Expected input:
- complete `curl` command
- `m3u8` URL from `videos.zsxq.com`
- valid `zsxq_access_token` cookie

Processing behavior:
- create task immediately
- continue download and transcription in the background
- avoid long blocking HTTP requests on the frontend

Notes:
- signed `m3u8` links expire quickly
- paste the `curl` right after copying it from the browser
- only a masked source marker is stored in task metadata; raw cookies are not persisted there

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

## Runtime Notes

- `ffmpeg` must be installed and available in `PATH`
- backend settings are stored in `backend/settings.json`
- output files are written under `output/<task_id>/`
- logs are written to `logs/backend.log` and `logs/frontend.log`

## Task Behavior

Task creation now returns quickly and processing continues in the background.

This applies especially to:
- Knowledge Planet authenticated video tasks
- long-running ASR tasks

Frontend behavior:
- create task
- navigate to task detail page
- poll task status until processing completes

## Main Output Files

For video tasks, the most important files are usually:
- `raw/video.mp4`
- `extracted/transcript.txt`
- `extracted/segments.json`
- `ai/summary.json`
- `rendered/original.md`
- `rendered/note.md`

## Backend Dependencies

Important runtime components:
- FastAPI
- Next.js
- `ffmpeg`
- `funasr`
- `modelscope`
- `faster-whisper`

If you pull new changes affecting ASR, reinstall backend dependencies:

```powershell
cd backend
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Known Limits

- some protected article sites may still require login state
- Knowledge Planet video links are time-limited
- AI note quality depends on transcript quality and configured LLM availability
- if configured LLM access fails, LinkNote falls back to a local summary/note path with lower quality

## Docs

- documentation index: `docs/README.md`
- API spec: `docs/api-spec.md`
- demo PRD: `docs/demo-prd.md`
- UI spec: `docs/ui-spec.md`
