# Linknote

Linknote is a local-first single-link workspace for exporting original assets, extracted text, and AI-organized Markdown notes.

## Language Versions

- Chinese project overview: `README.zh-CN.md`
- English project overview: `README.en.md`

## Documentation

- Documentation index: `docs/README.md`
- Chinese tech stack: `TECH_STACK.zh-CN.md`
- English tech stack: `TECH_STACK.en.md`

## Quick Start

### Backend

```bash
cd /Users/rawley/Desktop/Linknote/backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd /Users/rawley/Desktop/Linknote/frontend
npm install
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 npm run dev
```

## Current Highlights

- Local video upload with original asset export
- Video and article link processing workflow
- Local ASR with `funasr`
- AI note generation with configurable LLM settings
- Layered article extraction using browser-like HTTP fetch, `trafilatura`, and Playwright fallback

## Notes

- Some sites such as Zhihu may still require a logged-in cookie or site-specific authorization flow
- If Next.js development mode becomes unstable, stop the current frontend process first, clear `frontend/.next`, and restart cleanly
