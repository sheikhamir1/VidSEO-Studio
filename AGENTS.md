# VidSEO Studio — Agent Instructions

## Tech stack
- **Backend**: FastAPI + SQLAlchemy (async) + PostgreSQL 16 + Alembic + Pydantic. Python 3.12.
- **Frontend**: React 18 + Vite 6 + Tailwind CSS + Zustand + TanStack Query.
- **AI provider**: Gemini (default), OpenAI, OpenRouter, NVIDIA NIM, OpenAI-compatible, or mock. OpenAI, OpenRouter, NVIDIA NIM, and OpenAI-compatible all share one OpenAI-compatible client class — they differ only in config key, base URL, default model, allowed-model list, and audio dialect. Rate-limited via a process-wide singleton.
- **Worker loop**: in-process, no Celery/Redis. Runs multiple jobs concurrently (up to `worker_max_concurrent_jobs`, default 3); Gemini inference calls are serialized by the rate limiter.
- **Pipeline**: validate → extract audio (FFmpeg FLAC) → chunk → map (topics per chunk) → normalize → reduce (SEO) → validate/repair.
- **Ports** (fixed, no fallbacks): PostgreSQL 5430, native backend 8001, Vite frontend 5173, Docker backend 8000, Docker frontend 8080.

## How to run
- Native: `start-dev.bat` (one console, keeps PostgreSQL + backend + Vite).
- Docker: `docker compose up -d` (rebuild images after backend/frontend changes).
- Tests: `make test` (backend + frontend). Backend unit suite runs without PostgreSQL/FFmpeg/Gemini key.
- Lint: `make lint` (backend ruff + frontend eslint). Format: `make format`.

## Port rules (never change)
- PostgreSQL: 5430, backend native: 8001, Vite: 5173, Docker backend: 8000, Docker frontend: 8080.
- Busy port: identify owner first. If it's this project's own process, kill/restart freely. If another project, stop and ask the user. Never kill a foreign process and never change this project's fixed port.
- Never kill port 8931 (browser/MCP). If closed, restart with `npx @playwright/mcp@latest --port 8931` in a new terminal and leave it running.

## Secrets
- Never commit `.env`, `client_secrets.json`, `*.pem`, `start-dev.bat`, `GITHUB_COMMANDS.md`, `data/`, `logs/`, `postgres_data/`, `.kilo-temp/`.
- These are gitignored. `client_secrets.json` contains a live Google OAuth secret — rotate it before sharing.

## Commit style
- Conventional prefixes: `feat:`, `fix:`, `refactor:`, `chore:`, `frontend:`, etc.
- Ask before git operations unless explicitly requested. Stage only intended files; never commit secrets.

## Key files
- `backend/app/core/config.py` — settings/env vars.
- `backend/app/api/v1/` — route modules (jobs, uploads, results, system, youtube, prompt_templates, health).
- `backend/app/services/jobs/orchestrator.py` — job pipeline.
- `backend/app/worker/loop.py` — concurrent worker loop.
- `backend/app/services/ai/rate_limiter.py` — inference pacing.
- `frontend/src/services/api/` — API client modules.
- `frontend/src/pages/` — pages; `frontend/src/components/ui/` — design system.

## YouTube OAuth (single-user, local-first)
- `client_secrets.json` holds a live Google OAuth client secret — never commit it.
- One global YouTube connection (single token). Switching accounts = Disconnect → Connect.
- Redirect URI differs by mode: Docker `8000`/`8080`, native `8001`/`5173`.