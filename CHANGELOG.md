# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Fixed

- Cancelling a running analysis now takes effect promptly. The Map/Reduce
  inference retry/backoff loops and the rate-limiter pacing wait are all
  interruptible, so a cancel aborts an in-flight request or pacing wait within
  ~1-2s instead of waiting for it or a long backoff. A cancel that arrives
  mid-stage finalizes the job as CANCELED (no failed chunk, no
  INTERNAL_ERROR) instead of being overridden by the next stage transition.

### Changed

- Provider-aware model registry: Settings and New Analysis list every provider from the
  backend env with its configured state and allow-listed models. Any configured provider
  can be selected per job (the provider is frozen into the job); `AI_PROVIDER` is the
  default. The backend builds/caches a client per provider and resolves a model's provider
  from the registry.
- Settings and dashboard checks list every provider dynamically instead of a hardcoded
  Gemini key row, and show which providers are configured.
- Fixed horizontal overflow on the New Analysis page when a long video filename is shown.

## [0.1.0] - 2026-12-21

First MVP release — local-first AI YouTube SEO generation and publishing.

### Added

- AI-powered SEO generation: upload a video, FFmpeg extracts audio locally,
  Gemini (map-reduce over chunks) returns an optimized title, description,
  tags, and topic timeline/chapters. Only extracted audio chunks leave the
  machine — never the full video.
- Resumable multipart uploads for very long videos, with live processing
  progress (SSE) and a persistent in-process worker with stale-job recovery.
- Job history, SEO result editing/versioning/validation, prompt-template
  editor with sandboxed Jinja2 templates, settings (model, quota, storage,
  theme), and dark/light themes.
- YouTube publishing (Phase 2): Google OAuth connect, channel video/playlist
  browsing, pre-filled SEO metadata, custom thumbnail upload, and one-click
  publish via YouTube Data API v3. Default visibility is Private.
- Local-first Docker stack (PostgreSQL + FastAPI backend + React/Nginx
  frontend) with fixed ports — PostgreSQL `5430`, Docker backend `8000`,
  Docker frontend `8080`, local backend `8001`, Vite dev `5173` — so local
  and Docker modes can run at the same time. Images/containers are named
  with the `5-youtube-seo-studio-` prefix.
- Multiple AI providers: Google Gemini (default), OpenAI, OpenRouter, and
  NVIDIA NIM via one OpenAI-compatible client (inline MP3 audio, per-model
  audio/structured-output dialects in the model registry), a fully generic
  `openai-compatible` provider for **any** base URL (local LM Studio/Ollama/
  vLLM or hosted gateways; key optional for local servers), plus the offline
  `mock` provider for tests and development without an API key.

### Notes

- Single-user, local-only application: all services bind to `127.0.0.1` and
  there is no account system. See README "Fixed Ports & Busy-Port Rules".
- Requires a free Gemini API key (Phase 1) and, only for publishing, a
  Google Cloud OAuth client (`client_secrets.json`).
