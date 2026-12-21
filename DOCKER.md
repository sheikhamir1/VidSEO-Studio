# Docker Guide — YouTube SEO Studio

Everything in this project runs locally with **one Docker Compose file** (project name
`5-youtube-seo-studio`): PostgreSQL + FastAPI backend (with its in-process job worker) +
React frontend behind Nginx. No Redis, no Celery, no separate worker container — the backend
process *is* the worker, so it must always run as exactly **one** Uvicorn worker.

This guide covers images, containers, ports, volumes, everyday commands, and troubleshooting.
For product/architecture details see [README.md](README.md).

## Topology

| Service | Image | Container name | Host port (your PC) | Internal port |
| --- | --- | --- | --- | --- |
| `postgres` | `postgres:alpine` (PostgreSQL 16) | `5-youtube-seo-studio-postgres` | `127.0.0.1:5430` | 5432 |
| `backend` | `5-youtube-seo-studio-backend` (built from `./backend`) | `5-youtube-seo-studio-backend` | `127.0.0.1:8000` | 8000 |
| `frontend` | `5-youtube-seo-studio-frontend` (built from `./frontend`) | `5-youtube-seo-studio-frontend` | `127.0.0.1:8080` | 80 (Nginx) |

- Startup order is strict: frontend waits for a **healthy** backend, backend waits for a
  **healthy** PostgreSQL (`depends_on: condition: service_healthy`).
- All host bindings are `127.0.0.1` (localhost only) — this is a single-user local app with
  no authentication. **Never expose these ports to a network.**
- **Ports are fixed with no fallbacks** (see "Fixed ports" below). The container-internal
  ports (`5432`, `8000`, `80`) never change; only the host bindings are configured, via
  `POSTGRES_PORT`, `BACKEND_PORT`, `FRONTEND_PORT` in `.env`.

## Prerequisites

- Docker Desktop (or Docker Engine + Compose v2) running.
- A `.env` file in the repo root (`cp .env.example .env`) with at least:
  - `AI_PROVIDER` + that provider's API key (`GEMINI_API_KEY` by default)
  - `POSTGRES_PORT=5430`, `BACKEND_PORT=8000`, `FRONTEND_PORT=8080` (fixed — startup fails if missing)
  - `CORS_ORIGINS`, `YOUTUBE_REDIRECT_URI`, `YOUTUBE_FRONTEND_URL` (mandatory in Compose)
- Optional, only for YouTube publishing: `client_secrets.json` in the repo root
  (Google Cloud OAuth client with YouTube Data API v3 enabled; redirect URI
  `http://localhost:8000/api/v1/youtube/auth/callback`). It is bind-mounted read-only into
  the backend — if the file is missing, create it (an empty placeholder file is not enough;
  Docker will mount whatever exists at that path).

## Everyday commands

```bash
docker compose up -d --build     # build images + start everything (detached)
docker compose ps                # container status (5-youtube-seo-studio-*)
docker compose logs -f           # follow all logs
docker compose logs -f backend   # just the backend (API + worker)
docker compose stop              # stop containers, keep data
docker compose start             # start stopped containers again
docker compose down              # remove containers/network, KEEP bind-mounted data
docker compose build backend     # rebuild only the backend image
docker compose up -d --force-recreate backend   # recreate backend (applies .env/code changes)
```

URLs when up:

- App: http://localhost:8080
- API health: http://127.0.0.1:8000/api/v1/health
- API docs: http://127.0.0.1:8000/docs
- Readiness: http://127.0.0.1:8000/api/v1/ready

## How the images are built

**Backend** (`backend/Dockerfile`, `python:3.12-slim`): installs FFmpeg/FFprobe via apt,
then Python deps from `requirements.txt` (cached layer), then app code + Alembic.
Entrypoint (`backend/docker-entrypoint.sh`): runs `alembic upgrade head` (**fatal** if it
fails — the container must not pretend to be healthy), seeds default prompt templates
(non-fatal), then `exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`
(inside the container network only; the host side is bound to localhost by Compose).

**Frontend** (`frontend/Dockerfile`): multi-stage — `node:20-alpine` builds the Vite bundle
(`npm ci` when a lockfile exists), `nginx:1.27-alpine` serves it. `frontend/nginx.conf`
proxies `/api/` to `backend:8000`, disables buffering for the SSE job-progress stream
(3600 s timeouts), allows 32 MiB upload parts, and falls back to `index.html` for SPA routes.

**PostgreSQL**: stock `postgres:alpine` image; credentials come from `POSTGRES_DB/USER/PASSWORD`.

Rebuild only what changed: code under `backend/app/` → rebuild `backend`; code under
`frontend/src/` → rebuild `frontend`. Changing `.env` values does **not** need a rebuild —
recreate the affected container (`--force-recreate`) so it re-reads the environment.

> Build gotcha: the backend image needs network access to Debian apt mirrors for FFmpeg.
> If the build fails with "Unable to locate package ffmpeg", fix/allow the outbound network
> (proxy/firewall) and retry — previously built images keep working meanwhile.

## Data & volumes (important)

Data is **bind-mounted to folders in this repo**, so it survives `docker compose down`:

| Host path | Container path | Contents |
| --- | --- | --- |
| `./postgres_data/DATA/` | `/var/lib/postgresql` | PostgreSQL data files |
| `./data/` | `/app/data` | Uploads, extracted audio/chunks, job outputs, logs, YouTube tokens (`youtube-tokens/`) |
| `./client_secrets.json` (ro) | `/app/client_secrets.json` | Google OAuth client (publishing only) |

- `docker compose down` and even `down -v` do **not** delete these bind mounts (they only
  remove containers/networks and named volumes; the declared `postgres_data` named volume is
  unused — the bind mount above is the source of truth).
- **Full reset** (loses all jobs/settings/tokens): `docker compose down`, then delete the
  contents of `./postgres_data/DATA/` and `./data/jobs`, `./data/uploads` (keep
  `data/youtube-tokens/` only if you want to stay connected to YouTube), then
  `docker compose up -d`.
- Back up by copying `./postgres_data/` and `./data/` while the stack is stopped.
- Never commit `.env`, `client_secrets.json`, `data/`, or `postgres_data/` — all are git-ignored.

## Environment variables in Docker

Compose reads the repo-root `.env` for interpolation and injects values into the backend
container (there is no `env_file:` — unset variables fall back to the defaults in
`backend/app/core/config.py`, except the mandatory port/URL variables which fail startup).

Fixed by Compose (not from `.env`): `DATA_DIR=/app/data`,
`DATABASE_URL=postgresql+asyncpg://…@postgres:5432/…` (hostname `postgres`, internal port),
`YOUTUBE_CLIENT_SECRETS_PATH=/app/client_secrets.json`, `YOUTUBE_TOKEN_DIR=/app/data/youtube-tokens`.

Passed through (examples): `AI_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_*`, `OPENROUTER_*`,
`NVIDIA_*`, `OPENAI_COMPATIBLE_*` (generic endpoint), `AI_COMPAT_*`, pacing limits, chunk settings, `POSTGRES_DB/USER/PASSWORD`,
`CORS_ORIGINS`, `YOUTUBE_REDIRECT_URI`, `YOUTUBE_FRONTEND_URL`. Ports
(`POSTGRES_PORT`/`BACKEND_PORT`/`FRONTEND_PORT`) are used only for host binding.

`AI_PROVIDER` + its key/model select the **default** provider and model. Any provider whose
key/endpoint is present in `.env` can be picked per analysis in the UI (Settings → Model
registry or New Analysis) without restarting the backend. After changing `.env` (keys,
model allow-lists, or the default provider), recreate the backend so it re-reads the file:

```bash
docker compose up -d --force-recreate backend
```

## Fixed ports & busy-port procedure

Ports are **fixed with no fallbacks** — if a required port variable is missing, Compose
fails fast instead of substituting another port. Full rules are in
[README.md → Fixed Ports & Busy-Port Rules](README.md#fixed-ports--busy-port-rules); in short:

1. Identify the owner first (`docker ps`, `Get-NetTCPConnection -LocalPort <port> -State Listen`).
2. Owner is this project's own containers/processes → stop them and restart (no need to ask).
3. Owner is another project → ask the user whether to stop it or wait. Never switch this
   project to a different port.

## Running Docker + local native mode at the same time

This is supported and conflict-free by design:

- Docker stack on `8000` (API) + `8080` (frontend), native backend on **`8001`**, Vite dev on
  **`5173`**, all sharing the single PostgreSQL container on host port `5430` (native mode
  starts only the `postgres` service: `docker compose up -d postgres`).
- In simultaneous mode, don't run `npm run preview` (fixed `8080`) while the Docker frontend
  is up — use Vite dev (`5173`) locally.
- Native YouTube OAuth uses redirect `8001` + frontend `5173` and needs the `YOUTUBE_*`
  variables in the backend process environment (see README local-mode notes). Docker keeps
  using `8000`/`8080` with the values from `.env`. Token stores differ per mode
  (Docker: `./data/youtube-tokens/`, native: `~/.youtube-publisher/`).

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Container `unhealthy`/`Exited` | `docker compose logs <service>`; backend exits fatally if migrations fail — fix the migration/DB error it prints, then recreate. |
| `port is already allocated` | Busy-port procedure above. Remember the host defaults that clash often: native PostgreSQL on `5432` (this project uses `5430`), other projects on `8000`/`8080`. |
| Frontend loads but API calls fail | Backend must be healthy (`http://127.0.0.1:8000/api/v1/health`). Nginx returns 502 until it is. |
| Live progress freezes | SSE needs the unbuffered Nginx location — don't add buffering/cache headers to `/events/stream`; check `docker compose logs backend` for the stream requests. |
| Uploads fail with 413 | Parts are 32 MiB and Nginx allows 64 MiB bodies / 600 s — if you changed part size upward, keep it below the Nginx limit. |
| `.env` change had no effect | Recreate the container (`up -d --force-recreate <service>`); restart alone does not re-read interpolated env. Code changes need a rebuild. |
| YouTube connect 500s | `client_secrets.json` must exist at the repo root and the redirect URI in `.env`/Google Console must match `http://localhost:8000/api/v1/youtube/auth/callback` exactly. Recreate the backend after fixing. |
| Old images lying around | `docker images | grep youtube-seo-studio` — remove stale pre-`5-` images (`youtube-seo-studio-backend`, `yss-*` containers) with `docker rm`/`docker rmi` once the `5-youtube-seo-studio-*` stack is verified. |

## Production-local notes

This Compose stack is a **production-style local deployment**, not a public hosting setup:
single-user, no authentication, localhost-only bindings, one backend worker (required by the
in-process job worker). For any non-local deployment you would need, at minimum: a reverse
proxy with TLS + auth in front, secrets management instead of bind-mounted files, pinned base
images, a non-root container user, and externalised PostgreSQL — none of which are included
by design.
