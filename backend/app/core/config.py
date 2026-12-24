"""Central application configuration.

Every tunable value used by business logic lives here (or in the database
AppSettings record) and is injected - never hardcoded across services.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven settings (see .env.example at the repository root)."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application -----------------------------------------------------------
    app_env: str = "development"
    app_name: str = "VidSEO Studio"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    # Local-first setup password (single-user). Empty = auth disabled until the
    # user sets APP_PASSWORD in .env. Stored as a hash, never plaintext.
    app_password: str = ""
    # Plain-text file log (rotated at log_max_lines lines, app1.log, app2.log...).
    # None -> <repo root>/logs/app.log. Set LOG_DIR to override.
    log_dir: str | None = None
    log_max_lines: int = 20_000
    debug: bool = False
    enable_docs: bool = True

    # Database --------------------------------------------------------------
    # Fixed host port 5430 (see README "Fixed Ports & Busy-Port Rules").
    # .env DATABASE_URL must use this port; there is no fallback port.
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5430/youtube_seo_studio"
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_recycle_seconds: int = 1800
    db_echo: bool = False
    db_migrate_on_startup: bool = False

    # AI provider -----------------------------------------------------------
    ai_provider: str = "gemini"  # gemini | mock | openai | openrouter | nvidia | openai-compatible
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_allowed_models: str = "gemini-3.5-flash-lite,gemini-3.8-flash"
    # OpenAI-compatible providers (OpenAI / OpenRouter / NVIDIA NIM share one client).
    # Only the ACTIVE provider's key/model/allow-list are used (see properties below).
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-audio-1.5"
    openai_allowed_models: str = "gpt-audio-1.5,gpt-audio-mini"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openai/gpt-audio"
    openrouter_allowed_models: str = "openai/gpt-audio,openai/gpt-audio-mini,mistralai/voxtral-small-24b-2507"
    openrouter_http_referer: str = ""
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
    nvidia_allowed_models: str = (
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning,microsoft/phi-4-multimodal-instruct"
    )
    ai_compat_timeout_seconds: float = 600.0
    ai_compat_max_audio_mb: float = 25.0
    # Ask each configured provider for its live model list (cached briefly).
    model_discovery_enabled: bool = True
    model_discovery_timeout_seconds: float = 10.0
    # Generic OpenAI-compatible provider: ANY endpoint speaking the OpenAI
    # chat-completions dialect (LM Studio, Ollama, vLLM, hosted gateways...).
    # The presets above are just defaults for those hosted APIs; this block
    # points at whatever base URL the user configures. API key may be empty
    # for local servers that do not check it. A model listed here is treated
    # as audio-capable because the user explicitly configured it (see the
    # model registry); set the dialect fields to match your endpoint.
    openai_compatible_api_key: str = ""
    openai_compatible_base_url: str = ""
    openai_compatible_model: str = ""
    openai_compatible_allowed_models: str = ""
    openai_compatible_audio_input_kind: str = "input_audio"
    openai_compatible_structured_kind: str = "json_object"
    gemini_rpm_limit: int = 15
    gemini_tpm_limit: int = 250_000
    gemini_rpd_limit: int = 500
    gemini_min_interval_seconds: float = 60.0
    gemini_max_concurrency: int = 1
    gemini_file_poll_seconds: float = 3.0
    gemini_file_ready_timeout_seconds: float = 300.0
    audio_tokens_per_second: float = 32.0
    max_gemini_retries: int = 8
    max_schema_repair_attempts: int = 2
    map_thinking_level: str = "high"
    reduce_thinking_level: str = "high"
    # Per-job default for "generate chapters for long videos". New Analysis can
    # override this per job; existing jobs keep whatever was frozen at creation.
    generate_chapters_for_long_videos: bool = True

    # Processing ------------------------------------------------------------
    chunk_duration_seconds: float = 3600.0
    chunk_overlap_seconds: float = 60.0
    map_max_topics_per_chunk: int = 20
    audio_format: str = "flac"
    max_safe_input_tokens: int = 180_000
    reduce_safe_input_tokens: int = 180_000
    timeline_similarity_threshold: float = 0.88
    timeline_proximity_seconds: float = 90.0
    worker_poll_interval_seconds: float = 1.5
    # How many jobs the worker loop processes concurrently. The global rate
    # limiter still serializes Gemini inference calls, so concurrent jobs only
    # overlap during I/O-bound stages (FFmpeg extraction, chunking, SSE).
    worker_max_concurrent_jobs: int = 3
    # Backoff applied when the database (or any dependency) is temporarily
    # unavailable: the worker loop must survive transient outages.
    worker_error_backoff_seconds: float = 1.0
    worker_error_backoff_max_seconds: float = 30.0
    worker_stale_seconds: int = 60
    worker_id: str = "worker-1"
    # How often the in-flight job's heartbeat is refreshed while long-running
    # stages (e.g. a single Gemini call) are in flight, so recovery does not
    # mistake a busy job for a dead one. Must stay well below worker_stale_seconds.
    worker_heartbeat_seconds: float = 15.0
    upload_part_size_mb: int = 32
    stale_upload_hours: int = 24
    ffmpeg_binary: str = "ffmpeg"
    ffprobe_binary: str = "ffprobe"
    ffmpeg_extract_timeout_seconds: int = 60 * 60 * 12
    ffmpeg_chunk_timeout_seconds: int = 60 * 60 * 2

    # Storage ---------------------------------------------------------------
    data_dir: Path = Path("./data")

    # Web -------------------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ------------------------------------------------------------------ utils
    @field_validator("audio_format")
    @classmethod
    def _validate_audio_format(cls, value: str) -> str:
        allowed = {"flac", "wav"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"AUDIO_FORMAT must be one of {sorted(allowed)}")
        return normalized

    @field_validator("ai_provider")
    @classmethod
    def _validate_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"gemini", "mock", "openai", "openrouter", "nvidia", "openai-compatible"}:
            raise ValueError(
                "AI_PROVIDER must be 'gemini', 'mock', 'openai', 'openrouter', "
                "'nvidia' or 'openai-compatible'"
            )
        return normalized

    @field_validator("chunk_overlap_seconds")
    @classmethod
    def _validate_overlap(cls, value: float) -> float:
        if value < 0:
            raise ValueError("CHUNK_OVERLAP_SECONDS must be >= 0")
        return value

    # ---------------------------------------------------------------- derived
    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # ------------------------------------------------------ per-provider helpers
    def provider_allowed_models(self, provider: str) -> list[str]:
        raw = {
            "openai": self.openai_allowed_models,
            "openrouter": self.openrouter_allowed_models,
            "nvidia": self.nvidia_allowed_models,
            "openai-compatible": (self.openai_compatible_allowed_models or self.openai_compatible_model),
        }.get(provider, self.gemini_allowed_models if provider in ("gemini", "mock") else "")
        return [m.strip() for m in raw.split(",") if m.strip()]

    def provider_default_model(self, provider: str) -> str:
        return {
            "openai": self.openai_model,
            "openrouter": self.openrouter_model,
            "nvidia": self.nvidia_model,
            "openai-compatible": self.openai_compatible_model,
        }.get(provider, self.gemini_model if provider in ("gemini", "mock") else "")

    def provider_api_key(self, provider: str) -> str:
        return {
            "openai": self.openai_api_key,
            "openrouter": self.openrouter_api_key,
            "nvidia": self.nvidia_api_key,
            "openai-compatible": self.openai_compatible_api_key,
        }.get(provider, self.gemini_api_key)

    def provider_base_url(self, provider: str) -> str:
        return {
            "openai": self.openai_base_url,
            "openrouter": self.openrouter_base_url,
            "nvidia": self.nvidia_base_url,
            "openai-compatible": self.openai_compatible_base_url,
        }.get(provider, "")

    def provider_key_configured(self, provider: str) -> bool:
        if provider == "mock":
            return True
        if provider == "openai-compatible":
            # Only the base URL is required: the model list can be discovered
            # from GET {base_url}/models and the user picks one in the UI.
            return bool(self.openai_compatible_base_url)
        return bool(self.provider_api_key(provider))

    @property
    def allowed_models(self) -> list[str]:
        return self.provider_allowed_models(self.ai_provider)

    @property
    def active_default_model(self) -> str:
        return self.provider_default_model(self.ai_provider)

    @property
    def active_api_key(self) -> str:
        return self.provider_api_key(self.ai_provider)

    @property
    def active_base_url(self) -> str:
        return self.provider_base_url(self.ai_provider)

    @property
    def active_key_configured(self) -> bool:
        """Whether the active (default) provider is usable for status UIs."""
        return self.provider_key_configured(self.ai_provider)

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def is_test_provider(self) -> bool:
        return self.ai_provider == "mock"

    def ensure_data_dirs(self) -> None:
        """Create the storage roots if they do not exist yet."""
        for directory in (self.data_dir, self.jobs_dir, self.uploads_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def job_dir(self, job_id: Any) -> Path:
        """Directory for a job's files, keyed by UUID - never by filename."""
        return self.jobs_dir / str(job_id)


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor (import-time friendly, overridable in tests)."""
    return Settings()


settings = get_settings()
