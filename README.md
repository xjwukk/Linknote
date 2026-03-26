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

### Start Services

```bash
zsh /Users/rawley/Desktop/Linknote/scripts/start.sh
```

### Stop Services

```bash
zsh /Users/rawley/Desktop/Linknote/scripts/stop.sh
```

## Current Highlights

- Local video upload with original asset export
- Video and article link processing workflow
- Local ASR with `funasr`
- AI note generation with configurable LLM settings
- Layered article extraction using browser-like HTTP fetch, `trafilatura`, and Playwright fallback
- Unified project control scripts for local start/stop

## Notes

- Some sites such as Zhihu may still require a logged-in cookie or site-specific authorization flow
- If Next.js development mode becomes unstable, stop the current frontend process first, clear `frontend/.next`, and restart cleanly
- Logs are written to `logs/backend.log` and `logs/frontend.log`
