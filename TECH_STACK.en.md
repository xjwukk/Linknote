# Linknote Technical Stack

## Overview

Linknote is a local-first content processing and note generation application. It accepts video links, article links, or local video uploads, extracts structured text, optionally performs ASR transcription, and generates AI-organized Markdown notes.

The project is split into:

- a `FastAPI` backend for task orchestration, file generation, settings, model management, and content processing
- a `Next.js` frontend for the local web UI
- local filesystem storage for task artifacts, settings, temporary files, and model files

## Architecture

### Frontend

- Framework: `Next.js 15.5.7`
- Runtime model: App Router with server-rendered routes and client components where interaction is needed
- UI library: `React 19.1.0`
- Language: `TypeScript 5.8.3`
- Styling: hand-written global CSS in `frontend/app/globals.css`
- Package manager: `npm`
- Route model:
  - `/` workspace and intake UI
  - `/history` task history and batch deletion
  - `/settings` local configuration and model management
  - `/tasks/[taskId]` task detail and exported files

### Backend

- Web framework: `FastAPI 0.116.1`
- ASGI server: `uvicorn[standard] 0.35.0`
- Validation and settings models: `Pydantic 2.11.7`
- HTTP client: `httpx 0.28.1`
- Multipart upload handling: `python-multipart 0.0.20`
- Language: `Python 3`

### Storage and Execution Model

- Task data is stored on local disk under the project output directory
- Temporary working files are stored in a temp directory
- Downloaded model files are stored in a models directory
- Application settings are persisted in `backend/settings.json`
- The app is designed to run locally with frontend and backend as separate local processes

## Frontend Stack Details

### Application Framework

- `Next.js` App Router is used for page composition and data fetching
- Client components are used for interactive flows such as:
  - homepage intake actions
  - history batch selection and deletion
  - settings save/test/model operations
  - task deletion buttons

### Type System

- `TypeScript` is used throughout the frontend
- Shared API payload types live in `frontend/lib/types.ts`
- API access functions live in `frontend/lib/api.ts`

### Styling Strategy

- Global stylesheet: `frontend/app/globals.css`
- No CSS framework such as Tailwind is used
- No component library such as MUI, Ant Design, or Chakra is used
- Styling is custom and design-led, with:
  - CSS variables for theme colors
  - custom card, button, toolbar, and responsive layout classes
  - responsive grids for homepage cards, history table, and settings sections

### Frontend UX Patterns

- Localized UI copy via `frontend/components/layout/locale-provider.tsx`
- English and Chinese message dictionaries are maintained in code
- UI uses direct `fetch` calls to backend APIs through a small API wrapper
- Routing/navigation is handled by `next/navigation`

### Frontend Build and Runtime

- Dev script: `next dev -H 0.0.0.0 -p 3000`
- Production build: `next build`
- Production serve: `next start -H 0.0.0.0 -p 3000`
- Frontend is configured with:
  - `typedRoutes: true`
  - `devIndicators: false`
  - `experimental.devtoolSegmentExplorer: false`

## Backend Stack Details

### API Layer

The backend exposes REST-style endpoints for:

- task creation from URL
- task creation from uploaded local video
- task listing and task detail retrieval
- single task deletion and batch task deletion
- settings retrieval and update
- AI note configuration testing
- ASR configuration testing
- local model listing, download, and deletion
- file serving for generated outputs

Primary route modules include:

- `backend/app/api/routes/tasks.py`
- `backend/app/api/routes/settings.py`
- `backend/app/api/routes/models.py`
- `backend/app/api/routes/files.py`

### Core Processing Capabilities

The backend contains domain logic for:

- task pipeline orchestration
- local task persistence
- content extraction from links and articles
- ASR transcription
- AI note generation
- Markdown and structured output rendering

Representative backend areas:

- `backend/app/core/pipeline/`
- `backend/app/core/storage/`
- `backend/app/core/extractors/`
- `backend/app/core/ai/`
- `backend/app/core/renderer/`
- `backend/app/core/models/`
- `backend/app/core/providers/`

### Data Modeling

- Request and response models are defined with `Pydantic`
- Task and settings models are stored in `backend/app/models/` and `backend/app/schemas/`
- Settings are modeled as a strongly typed `AppSettings` object

## AI and Content Processing Stack

### LLM Integration

- Client transport: `httpx`
- Request style: OpenAI-compatible `chat/completions` endpoint pattern
- Configurable parameters include:
  - provider name
  - API base URL
  - API key
  - model name
  - note prompt template

LLM responsibilities in the project:

- generate structured note JSON
- transform extracted content into reusable Markdown-oriented notes
- support connection testing from the settings page

### Prompting

- Prompt templates are stored as part of settings
- A default Chinese note-generation prompt is built into the backend
- Prompt composition logic lives in `backend/app/core/ai/prompts.py`

### ASR Stack

- Primary ASR package: `funasr 1.3.1`
- Model family: `SenseVoiceSmall`
- Torch runtime:
  - `torch 2.8.0`
  - `torchaudio 2.8.0`
- Supported configuration fields include:
  - ASR provider
  - model ID
  - local model path
  - language
  - device
  - compute type

ASR responsibilities:

- transcribe uploaded or processed video audio
- generate plain text transcript output
- generate timestamped segment JSON output
- validate local ASR model configuration from settings

### Model Management

- Model download helper: `huggingface_hub 1.6.0`
- Local model management currently focuses on ASR model download/delete/list operations
- Local model metadata is managed in `backend/app/core/models/registry.py`

## Content Acquisition and Extraction Stack

### Web and Article Parsing

- HTML parsing: `beautifulsoup4 4.13.4`
- HTTP requests: `requests 2.32.5` and `httpx 0.28.1`
- Main-content extraction: `trafilatura 1.12.2`
- Browser fallback for hard sites: `playwright 1.53.0`
- The backend supports layered article extraction with browser-like HTTP retrieval and browser fallback

### Video and Platform Processing

- Video/link download tool: `yt-dlp 2026.3.3`
- Media processing tool integration: `ffmpeg` via configurable path
- The app follows a generic downloader-first strategy, then applies platform-specific handling where needed

## Output Formats and Files

Generated task artifacts may include:

- original video file
- article HTML snapshot
- extracted plain text
- transcript segments JSON
- summary JSON
- `original.md`
- `note.md`

Document export support includes:

- Markdown outputs by default
- Word-related dependency present: `python-docx 1.2.0`

## Configuration and Environment

### Local Settings

Key runtime settings include:

- server host
- backend/frontend port
- output directory
- temp directory
- models directory
- `ffmpeg` path
- `yt-dlp` path
- LLM connection settings
- note prompt template
- ASR model/runtime settings

### Environment Variables

Observed/project-used environment variables include:

- `NEXT_PUBLIC_API_BASE`
- `NEXT_TELEMETRY_DISABLED`

### Startup Scripts

Project-level helper scripts:

- `scripts/start.sh`
- `scripts/stop.sh`

These scripts are used to start and stop the local development services from the repo root.

## Dependency Summary

### Frontend Dependencies

- `next`
- `react`
- `react-dom`
- `typescript`
- `@types/node`
- `@types/react`
- `@types/react-dom`

### Backend Dependencies

- `fastapi`
- `uvicorn[standard]`
- `pydantic`
- `httpx`
- `beautifulsoup4`
- `trafilatura`
- `playwright`
- `python-multipart`
- `certifi`
- `funasr`
- `huggingface_hub`
- `torch`
- `torchaudio`
- `python-docx`
- `requests`
- `yt-dlp`

## Development Notes

### Current Frontend Stability Note

This project has recently shown a recurring `Next.js 15` development-mode instability involving:

- React Client Manifest lookup failures
- chunk resolution failures such as `Cannot find module './294.js'`
- webpack runtime mismatches in `.next/server/webpack-runtime.js`

Mitigations currently applied:

- `experimental.devtoolSegmentExplorer: false` in `frontend/next.config.ts`
- safe restart flow that stops the existing frontend process before clearing `.next`
- avoiding deletion of `.next` while an existing dev server is still running

### Recommended Local Run Order

1. Start backend
2. Start frontend
3. If frontend dev runtime becomes corrupted, stop the running frontend process first
4. Then delete `frontend/.next`
5. Restart frontend cleanly

## Repo Structure Snapshot

High-level layout:

```text
Linknote/
├─ backend/
│  ├─ app/
│  │  ├─ api/
│  │  ├─ core/
│  │  ├─ models/
│  │  └─ schemas/
│  ├─ requirements.txt
│  └─ settings.json
├─ frontend/
│  ├─ app/
│  ├─ components/
│  ├─ lib/
│  ├─ package.json
│  └─ next.config.ts
├─ scripts/
│  ├─ start.sh
│  └─ stop.sh
├─ README.en.md
├─ README.zh-CN.md
├─ TECH_STACK.en.md
└─ TECH_STACK.zh-CN.md
```

## Summary

Linknote uses a relatively lean stack:

- `Next.js + React + TypeScript` for the local UI
- `FastAPI + Pydantic + Uvicorn` for the backend API and task orchestration
- `funasr + torch` for local ASR
- OpenAI-compatible LLM HTTP integration for note generation
- `yt-dlp + ffmpeg + trafilatura + Playwright` for content acquisition and extraction
- local filesystem-based persistence for outputs, settings, and models

It is a local productivity pipeline combining link ingestion, speech/text extraction, AI note structuring, and exportable Markdown artifacts.
