<p align="center">
  <img src="https://img.shields.io/badge/VidSEO_Studio-vid--seo--studio-blue?style=for-the-badge" alt="VidSEO Studio"/>
  <br/>
  <strong>Upload once. Let AI write your SEO. Publish metadata in one click.</strong>
  <br/>
  Built with FastAPI · React · Gemini / OpenAI-compatible AI · Docker
</p>

---

## What this is

**VidSEO Studio** is a specialized, local-first automation tool for people who run a
YouTube channel. It is *not* a general-purpose AI app: every part of it exists for one job —
turning a finished video into ranking-ready YouTube metadata and getting that metadata onto
the video without copy-pasting between tools.

The creator workflow it automates:

1. **Drop in your finished video file** (any length — resumable uploads handle 10+ hour files).
2. **AI listens to the audio** (extracted locally with FFmpeg, sent in chunks) and returns an
   SEO-optimized **title, description with chapters, tags, topic timeline, SEO score, and a
   thumbnail prompt**.
3. **Review and edit** in the studio — score gauge, chapter validation, version history.
4. **Connect your YouTube channel once** (OAuth), pick the video you uploaded to YouTube,
   and **apply the metadata + optional thumbnail in one click** — Private by default, so
   nothing goes public until you say so.

Everything runs on your own machine (Docker or native). No accounts, no cloud database, no
tracking. Your video file never leaves your computer — only extracted audio chunks are sent
to the AI provider you choose.

## Who it's for

- Creators publishing long-form videos who hate writing titles/descriptions/tags from scratch.
- Channels uploading lectures, tutorials, podcasts, or documentaries where chapters matter.
- Anyone who wants the SEO research step automated *and* the result applied to YouTube
  without leaving one app.

## Key features

| Feature | Description |
| --- | --- |
| **AI SEO generation** | Optimized title (≤100 chars), description (≤5000, with YouTube chapters), tags (≤60), topic timeline, SEO score, improvement suggestions, thumbnail prompt.(The Timestamp Can Produce In-accurate Result this is the current limitation.) |
| **AI chapters that are grounded** | Chapter timestamps are checked against the detected timeline (first chapter `00:00`, ascending, spacing, within duration) — not invented by the model. |
| **Multiple AI providers** | Google **Gemini** (default), **OpenAI**, **OpenRouter**, and **NVIDIA** NIM via one OpenAI-compatible client, plus an offline `mock` provider. Switch with one `.env` line. |
| **Long-video pipeline** | Resumable 32 MiB-part uploads, lossless FLAC extraction, 1-hour chunks (Gemini) with map–reduce analysis, timeline normalization + fuzzy dedup, repair loops, live SSE progress. |
| **Prompt templates** | Editable Jinja2 system/user prompts per use-case (tutorial, podcast, review…), variables, preview, duplicate. Jobs snapshot the exact template used. |
| **One-click YouTube metadata publish** | OAuth connect once, browse your videos/playlists, apply title/description/tags/visibility + optional custom thumbnail. Defaults to **Private**. |
| **Local-first & private** | All services bind to `127.0.0.1`, data lives in local folders + local PostgreSQL. No sign-up, no analytics. |
| **History & versions** | Every analysis keeps chunk results, timeline, event log, and versioned SEO outputs you can edit/restore/regenerate. |
| **Dark / light theme** | Full theme support everywhere, persisted locally. |

## AI providers

The same pipeline (upload → extract → chunk → map → timeline → reduce → validate) runs for
all providers; only how audio/JSON are sent differs. Every provider key/model list comes from
`.env`. `AI_PROVIDER` chooses the **default** provider pre-selected in the UI. Any provider
whose key/endpoint is configured in `.env` (and whose models are allow-listed) can be chosen
per analysis from the New Analysis or Settings page — no backend restart is needed to switch
between already-configured providers. Changing `.env` values still needs a backend restart.

| `AI_PROVIDER` | Endpoint | Audio handling | Default model | Good to know |
| --- | --- | --- | --- | --- |
| `gemini` (default) | Google Gemini | Files API upload per chunk (1-hour FLAC chunks) | `gemini-3.5-flash-lite` | Free tier friendly; pacing defaults suit it. |
| `openai` | `api.openai.com/v1` | Inline `input_audio` (wav/mp3) | `gpt-audio-1.5` | Strict `json_schema` output. |
| `openrouter` | `openrouter.ai/api/v1` | Inline `input_audio` | `openai/gpt-audio` | One key, many backends; `json_object` mode. |
| `nvidia` | `integrate.api.nvidia.com/v1` | Inline `audio_url` data-URL | `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` | NIM models vary — check the model card. |
| `openai-compatible` | **Any base URL you set** | `input_audio` (default; can be `audio_url` via `OPENAI_COMPATIBLE_AUDIO_INPUT_KIND`) | `""` (empty — must be set explicitly) | The generic escape hatch: LM Studio, Ollama, vLLM, or any hosted gateway. Key optional for local servers. |
| `mock` | — (offline) | — | — | Deterministic responses for offline testing and development; a full first-class provider, no key needed. |

The named presets (`openai`, `openrouter`, `nvidia`) are convenience defaults for those hosted endpoints — they all share one OpenAI-compatible client class internally — `openai` does **not** mean GPT-specific models. Whenever you need a different endpoint, use the generic provider below with your own base URL and model name; your endpoint must accept OpenAI-style chat-completions audio input (see dialect settings).

**Choosing providers:**

In the app, open **Settings → Model registry** or **New Analysis → Provider, model & template**
and pick any configured provider and its audio model. The default is
`AI_PROVIDER` + that provider's model. To change what is available, edit `.env`:

```bash
# .env
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-audio-1.5
# or: AI_PROVIDER=openrouter + OPENROUTER_API_KEY=...
# or: AI_PROVIDER=nvidia     + NVIDIA_API_KEY=...
# or ANY OpenAI-compatible endpoint (local or hosted):
# AI_PROVIDER=openai-compatible
# OPENAI_COMPATIBLE_BASE_URL=http://localhost:1234/v1   # e.g. LM Studio (Ollama: http://localhost:11434/v1)
# OPENAI_COMPATIBLE_MODEL=your-model-name
# OPENAI_COMPATIBLE_API_KEY=                            # empty is fine for local servers
# OPENAI_COMPATIBLE_AUDIO_INPUT_KIND=input_audio        # or audio_url, matching your endpoint
# OPENAI_COMPATIBLE_STRUCTURED_KIND=json_object         # or json_schema | none
```

then restart the backend (`docker compose up -d --force-recreate backend`, or restart the
local `uvicorn` process) so it re-reads `.env`.

**Important for OpenAI-compatible providers:** audio is transcoded to MP3 and sent inline
(base64), so hour-long lossless chunks are impractical. Use shorter chunks, e.g.
`CHUNK_DURATION_SECONDS=600`, and keep uploads under `AI_COMPAT_MAX_AUDIO_MB` (default 25 MB).
The app-side pacing limits (`GEMINI_RPM_LIMIT`, `GEMINI_TPM_LIMIT`, `GEMINI_RPD_LIMIT`,
`GEMINI_MIN_INTERVAL_SECONDS`, `MAX_GEMINI_RETRIES`) apply to whichever provider is active
— despite the `GEMINI_*` prefix, they are global, not Gemini-specific.

**Model registry:** the settings and new-analysis pages show every provider declared in the
backend env (Gemini, OpenAI, OpenRouter, NVIDIA, generic OpenAI-compatible, and mock) with its configured
state. For each configured provider the backend asks the provider's own API for its current
model list (Gemini models API; `GET {base_url}/models` for OpenAI-style endpoints), caches it
briefly, and shows every offered model so the user can pick any of them. Models listed in
**that provider's** `*_ALLOWED_MODELS` or declared in
`backend/app/services/ai/model_registry.py` come first with known audio/structured-output
metadata; other discovered models are marked `from provider` with audio support unverified.
If the live list cannot be loaded, the configured allow-list is shown as a fallback plus a
warning. A model's provider is resolved and frozen into the job, so jobs can use different
providers without a restart. The generic `openai-compatible` provider needs only
`OPENAI_COMPATIBLE_BASE_URL` (API key optional for local servers; model list and per-job model
selection come from discovery), using your `OPENAI_COMPATIBLE_AUDIO_INPUT_KIND` /
`OPENAI_COMPATIBLE_STRUCTURED_KIND` dialect settings — that's the intended way to plug in
arbitrary compatible endpoints and providers without code changes.

## System architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                     Docker Compose (vid-seo-studio)             │
│                                                                        │
│  ┌─────────────────┐   ┌─────────────────────┐   ┌──────────────────┐  │
│  │ PostgreSQL 16   │◀──│ Backend (FastAPI)   │◀──│ Frontend          │  │
│  │ 127.0.0.1:5430  │   │ 127.0.0.1:8000      │   │ 127.0.0.1:8080    │  │
│  │ (internal 5432) │   │ + in-process worker │   │ Nginx + React SPA │  │
│  └─────────────────┘   └─────────────────────┘   └──────────────────┘  │
│                                 │  FFmpeg · AI provider · YouTube API   │
└────────────────────────────────────────────────────────────────────────┘
        Local native mode (side-by-side): backend 127.0.0.1:8001, Vite dev 127.0.0.1:5173,
        sharing the same PostgreSQL container on 5430.
```

### Backend pipeline (per job)

1. **Upload** — resumable 32 MiB parts, streamed to disk; resume after a refresh sends only
   missing parts. Job creation snapshots model, prompt template, SEO context, and pipeline
   config, and estimates cost (chunks + tokens) up front.
2. **Validation** — `ffprobe` finds duration + audio stream (no duration cap).
3. **Extraction** — FFmpeg pulls lossless FLAC (or WAV), metadata stripped.
4. **Chunking** — 3600 s chunks with 60 s overlap (Gemini default), split further if the
   token estimate exceeds 180k; chunk rows are persisted before files are cut.
5. **Mapping (per chunk)** — the provider analyzes the chunk audio and returns topics with
   *relative* timestamps (≤20/chunk), schema-validated; results persist per chunk.
6. **Normalization** — relative → absolute timestamps, invalid topics dropped, fuzzy
   deduplication (RapidFuzz ≥0.88 + temporal proximity) merges overlaps.
7. **Reduction** — text-only final generation from the timeline + your template (hierarchical
   compression if the timeline is huge), then strict SEO validation: title/description/tag
   limits, chapter grounding, score. Failures feed a repair loop (2 re-asks). Every attempt is
   rate-limited (1 concurrent, min-interval pacing, rolling RPM/TPM, daily cap), logged, and
   retried with backoff on transient errors. Output is saved as a new immutable SEO version.

A single in-process worker loop (no Celery/Redis) claims and processes queued jobs
concurrently — up to `worker_max_concurrent_jobs` (default 3) jobs at a time. The global
rate limiter still serializes Gemini inference calls, so concurrent jobs only overlap during
I/O-bound stages (FFmpeg extraction, chunking, SSE). The backend runs with **one**
Uvicorn worker because the rate limiter is a process-wide singleton; multiple Uvicorn
workers would each get their own independent rate limiter and break the
one-inference-at-a-time guarantee. Crash recovery re-queues stalled jobs from their last
completed stage; cancel/retry/regenerate are supported from the UI and API, and progress
streams live over SSE.

### Frontend

React 18 + Vite 6 + Tailwind, Zustand (client state) + TanStack Query (server state).

| Route | Purpose |
| --- | --- |
| `/` | Dashboard: stats, recent jobs, system health, AI quota |
| `/new-analysis` | Upload video, SEO context, provider + model + template picker |
| `/processing/:jobId` | Live pipeline view (SSE): stages, chunks, event log |
| `/jobs/:jobId` | SEO result editor, versions, timeline, config, regenerate |
| `/jobs/:jobId/timeline` | Full searchable timeline (downloadable JSON) |
| `/history` | Search/filter/sort all analyses |
| `/prompt-templates` (+ editor) | Template library and editor with variable reference |
| `/settings` | Dependency checklist, configured providers, model registry, quota, storage/cleanup, theme |
| `/jobs/:jobId/publish-youtube` | YouTube publish page (metadata from the job) |
| `/jobs/:jobId/publish-youtube/videos` | Pick a video/playlist from your channel |

### Database

PostgreSQL 16 via async SQLAlchemy + Alembic (single initial migration,
auto-applied on container start). Core tables: `jobs`, `upload_sessions/parts`,
`audio_chunks`, `seo_results` (versioned), `job_events`, `ai_request_logs`,
`prompt_templates`, `worker_states`, `app_settings`.

### YouTube publishing flow

1. Add `client_secrets.json` (Google Cloud OAuth client with YouTube Data API v3 enabled) to
   the repo root — see [DOCKER.md](DOCKER.md) / prerequisites below.
2. In the app: **Publish to YouTube → Connect YouTube** (OAuth popup; tokens stored locally
   in `data/youtube-tokens/` in Docker mode).
3. Pick the video you already uploaded to YouTube (channel videos/playlists or paste a link/ID).
4. Review title/description/tags (pre-filled from the SEO result), optional thumbnail,
   visibility (**Private** default) → **Publish** applies the metadata to that video.

> Note: publishing applies *metadata* to an existing YouTube video — the video file itself is
> uploaded through YouTube (Studio/app) as usual. This studio automates the SEO research and
> metadata step around that upload.

## Quick start

### Docker (recommended)

Prerequisites: [Docker Desktop](https://www.docker.com/products/docker-desktop/) running, and
a free [Gemini API key](https://aistudio.google.com/app/apikey) (or another provider's key —
see [AI providers](#ai-providers)).

```bash
cp .env.example .env        # set AI_PROVIDER + that provider's API key
docker compose up -d --build
docker compose ps           # vid-seo-studio-* should be healthy
curl http://127.0.0.1:8000/api/v1/health
```

Open **http://localhost:8080**. Full Docker guide (images, volumes, logs, updates, cleanup):
[DOCKER.md](DOCKER.md).

### Local native mode (can run alongside Docker)

Native and Docker coexist without port conflicts: native backend uses fixed port **8001**,
Vite dev **5173**, and both share the one PostgreSQL container on **5430**.

```bash
docker compose up -d postgres                                   # shared database (5430)
cd backend && uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
cd frontend && npm run dev                                      # http://localhost:5173
```

`Makefile` targets wrap these (`make db-up`, `make dev-backend`, `make dev-frontend`).
On Windows PowerShell, activate the venv (`.venv\Scripts\Activate.ps1`) and run the same
commands directly. For local YouTube OAuth testing, the backend process must also see
`YOUTUBE_REDIRECT_URI=http://localhost:8001/api/v1/youtube/auth/callback`,
`YOUTUBE_FRONTEND_URL=http://localhost:5173`, and
`YOUTUBE_CLIENT_SECRETS_PATH=../client_secrets.json` in its environment (export them in the
shell before starting uvicorn — the app does not inject `.env` values into `os.environ`), and
the `8001` redirect URI must be registered in Google Cloud Console.

### ⚠️ Important — read before you start

**1. Install FFmpeg (native mode only)**

Native mode needs `ffmpeg` and `ffprobe` on PATH. Docker images include them already.

```powershell
# Windows (PowerShell):
winget install ffmpeg
# or:
choco install ffmpeg

# Verify:
ffmpeg -version
ffprobe -version
```

**1.5. Use Python 3.12 (native mode only)**

The backend targets Python **3.12**. Do not run it on a newer system Python (e.g. 3.14): SQLAlchemy model loading fails with a `TypeError` on Python 3.14+. Use the provided virtual environment, which is Python 3.12.10:

```powershell
# Check your Python version
python --version   # must be 3.12.x

# Activate the project venv (Python 3.12)
.venv\Scripts\Activate.ps1
```

**2. Copy `.env.example` to `.env` and set required values**

```powershell
cp .env.example .env
```

Then edit `.env` and set at minimum:

| Variable | What to set |
|----------|-------------|
| `APP_PASSWORD` | Your access password for state-changing endpoints (uploads, jobs, settings, etc.) |
| `GEMINI_API_KEY` | Your Gemini API key (or set `AI_PROVIDER=mock` to run offline without a key) |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5430/vidseo_studio` (native) |

**3. Set the password in the Settings UI before uploading**

After the backend is running with `APP_PASSWORD` set, open **http://localhost:5173/settings** → **Setup password** → enter the same `APP_PASSWORD` value → **Save password**. Without this, uploads and job creation will be rejected with `401 Unauthorized`.

**4. Keep ports bound to `127.0.0.1` only — do not expose to the internet**

This is a **local-first, single-user** application. All services bind to `127.0.0.1` by design. Do **not** change bindings to `0.0.0.0` or expose the backend/frontend ports to your network or the internet. There is no multi-user authentication system.

### Fixed Ports & Busy-Port Rules (mandatory)

**All ports are fixed. There is no fallback/alternate port for any service.** Required port
variables must be present in `.env`; if one is missing, startup fails instead of substituting
another port. Never silently change this project's port because a fixed port is busy.

| Service | Mode | Fixed host port | Inside container |
| ------- | ---- | --------------- | ---------------- |
| PostgreSQL | Docker / production-local **and** local (same shared container) | **5430** (`POSTGRES_PORT`) | 5432 (internal only) |
| Backend (FastAPI) | Docker / production-local | **8000** (`BACKEND_PORT`) | 8000 |
| Backend (FastAPI) | Local native `uvicorn` only | **8001** (fixed, no env var) | — |
| Frontend (Nginx) | Docker / production-local | **8080** (`FRONTEND_PORT`) | 80 (internal only) |
| Frontend Vite dev server | Local native dev only (`npm run dev`) | **5173** | — |
| Frontend preview | Local native only (`npm run preview`) | **8080** (same fixed frontend port) | — |

Container-internal ports (PostgreSQL `5432`, backend `8000`, Nginx `80`) are not host ports
and never change; only the host bindings above are fixed.

**If a fixed port is busy at startup:**

1. **Identify what owns the port first** — never guess. E.g. `docker ps` (look for
   `vid-seo-studio-postgres` / `vid-seo-studio-backend` /
   `vid-seo-studio-frontend`) and on Windows:
   `Get-NetTCPConnection -LocalPort <port> -State Listen` to find the owning process.
2. **Owner is this project's own old session** (its `vid-seo-studio-*` containers, or
   this project's native backend/frontend/database processes): **kill/stop that old session
   and restart this project.** Do not ask the user — restarting this same project is always allowed.
3. **Owner is another project or process:** **stop and ask the user** — "This fixed port is
   used by <other project/process>. Should I stop it, or wait until it is free?" Proceed only
   after the user's answer. Never kill another project's process without being told to, and
   **never switch this project to a different port** as a workaround.

## Configuration

All configuration is via `.env` (copy `.env.example`). Key groups:

| Group | Important variables |
| --- | --- |
| App | `APP_ENV`, `LOG_LEVEL`, `APP_NAME`, `API_V1_PREFIX`, `LOG_MAX_LINES` |
| Database | `DATABASE_URL` (native; Docker overrides host), `POSTGRES_DB/USER/PASSWORD`, `POSTGRES_PORT=5430` |
| AI provider | `AI_PROVIDER` (default provider: `gemini`/`openai`/`openrouter`/`nvidia`/`openai-compatible`/`mock`), `GEMINI_*`, `OPENAI_*`, `OPENROUTER_*`, `NVIDIA_*`, `OPENAI_COMPATIBLE_*`, `AI_COMPAT_TIMEOUT_SECONDS`, `AI_COMPAT_MAX_AUDIO_MB` |
| AI pacing (all providers) | `GEMINI_RPM_LIMIT`, `GEMINI_TPM_LIMIT`, `GEMINI_RPD_LIMIT`, `GEMINI_MIN_INTERVAL_SECONDS`, `MAX_GEMINI_RETRIES`, `MAX_SCHEMA_REPAIR_ATTEMPTS`, `GEMINI_MAX_CONCURRENCY` |
| Processing | `CHUNK_DURATION_SECONDS` (3600 Gemini / ~600 compatible), `CHUNK_OVERLAP_SECONDS`, `MAP_MAX_TOPICS_PER_CHUNK`, `AUDIO_FORMAT`, token budgets (`AUDIO_TOKENS_PER_SECOND`, `REDUCE_SAFE_INPUT_TOKENS`) |
| Worker | `WORKER_POLL_INTERVAL_SECONDS`, `WORKER_STALE_SECONDS`, `WORKER_HEARTBEAT_SECONDS`, `WORKER_ERROR_BACKOFF_SECONDS`, `WORKER_ERROR_BACKOFF_MAX_SECONDS`, `worker_max_concurrent_jobs` |
| Model discovery | `MODEL_DISCOVERY_ENABLED`, `MODEL_DISCOVERY_TIMEOUT_SECONDS`, `MAP_THINKING_LEVEL`, `REDUCE_THINKING_LEVEL` |
| Timeline | `TIMELINE_SIMILARITY_THRESHOLD` (0.88), `TIMELINE_PROXIMITY_SECONDS` |
| Storage / media | `STALE_UPLOAD_HOURS` (24), `FFMPEG_EXTRACT_TIMEOUT_SECONDS` (12h), `FFMPEG_CHUNK_TIMEOUT_SECONDS` (2h) |
| Web/ports | `FRONTEND_PORT=8080`, `BACKEND_PORT=8000`, `CORS_ORIGINS`, `VITE_API_BASE_URL` (local only) |
| YouTube | `YOUTUBE_REDIRECT_URI`, `YOUTUBE_FRONTEND_URL` (Docker: `8000`/`8080`; local: `8001`/`5173`) |

## Privacy & local-first guarantees

- Services bind to `127.0.0.1` only; there is no user account system — don't expose the ports.
- Videos, uploads, chunks, results, and YouTube tokens stay in local folders
  (`data/`, `postgres_data/`) and local PostgreSQL. `.env` and `client_secrets.json` are
  git-ignored and must never be committed.
- Only extracted **audio chunks** are sent to the configured AI provider — never the video file.
- YouTube tokens are stored unencrypted on disk locally; treat `data/youtube-tokens/` like a password.

## Known limitations

- Publishing updates metadata on an **existing** YouTube video; it does not upload the video
  file itself. The SEO `thumbnail_prompt` is text you can use in an image generator — the app
  does not generate thumbnail images.
- One global YouTube connection (single token) — switching accounts = Disconnect → Connect.
- Provider keys, model allow-lists and the default provider come from `.env`; changing them
  requires a backend restart. Selecting between already-configured providers is supported
  per job in the UI.
- OpenAI-compatible providers need shorter chunks (see [AI providers](#ai-providers)).
- No built-in CI pipeline yet; tests are run manually via `make test` (below).

## Project structure

```
vid-seo-studio/
├── docker-compose.yml          # postgres + backend + frontend (project: vid-seo-studio)
├── DOCKER.md                   # Docker guide
├── .env.example                # configuration template (copy to .env)
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, system, uploads, jobs, results, templates, youtube
│   │   ├── services/           # media (FFmpeg), ai (providers), jobs, timeline, seo, prompts
│   │   ├── repositories/ models/ schemas/   # SQLAlchemy + Pydantic layers
│   │   ├── worker/             # in-process job worker, recovery, AI dispatcher
│   │   └── core/ db/ templates/
│   ├── alembic/                # migrations (0001 initial)
│   └── tests/                  # unit / integration / e2e (pytest)
├── frontend/
│   ├── src/pages|components|stores|queries|services/
│   ├── tests/                  # vitest
│   └── nginx.conf vite.config.js
├── data/                       # local runtime data (git-ignored)
└── postgres_data/              # local PostgreSQL data (git-ignored)
```

## Development & tests

```bash
make test            # backend pytest + frontend vitest
make test-backend    # python -m pytest -q            (in backend/)
make test-frontend   # npm run test -- --run          (in frontend/)
make lint            # ruff (backend) + eslint (frontend)
make format          # ruff format + prettier
make docker-up       # docker compose up -d --build
make db-up           # PostgreSQL only (for native dev)
make dev-backend     # uvicorn on 127.0.0.1:8001
make dev-frontend    # Vite dev server on 5173
make migrate         # alembic upgrade head
make seed            # seed default prompt templates
```

Backend unit tests run without PostgreSQL/FFmpeg/API keys (DB-dependent suites skip
automatically); integration/e2e suites use the `mock` provider against a real database.

## Troubleshooting

- **Page won't load / connection refused** — is Docker Desktop running? `docker compose ps`
  should show the three `vid-seo-studio-*` containers healthy. See the busy-port rules
  above if a port is taken.
- **Backend unhealthy** — `docker compose logs -f backend`. A failing migration stops the
  container on purpose; fix the error and recreate it.
- **"FFmpeg not found"** — native mode needs FFmpeg/FFprobe on PATH; Docker images include it.
  Install on Windows: `winget install ffmpeg` (or `choco install ffmpeg`), then restart your
  terminal so `ffmpeg` and `ffprobe` are on PATH. Verify with `ffmpeg -version`.
- **AI key errors / rate limits** — check `AI_PROVIDER` and the matching `*_API_KEY` in `.env`
  (restart the backend after changing). Daily caps are app-side (`GEMINI_RPD_LIMIT`); wait or
  raise it for paid tiers. Use `AI_PROVIDER=mock` to run the pipeline offline.
- **YouTube Connect fails locally** — native backend needs the `YOUTUBE_*` env vars in its
  process environment (see Local mode above) and both redirect URIs registered in Google
  Cloud Console. In Docker, ensure `client_secrets.json` exists in the repo root and recreate
  the backend container after changing it.
- **First Docker build is slow / apt fails** — the backend image installs FFmpeg via apt;
  retry once networking to Debian mirrors is available, then `docker compose up -d --build`.

## License

MIT — see [LICENSE](LICENSE).

---

*Built for creators who would rather press "analyze" than write metadata by hand.*
