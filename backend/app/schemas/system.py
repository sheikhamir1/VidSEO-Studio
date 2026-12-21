"""System status / model registry / quota schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DependencyStatus(BaseModel):
    ok: bool
    detail: str | None = None


class DiskInfo(BaseModel):
    path: str
    total_bytes: float
    used_bytes: float
    free_bytes: float
    used_percent: float


class WorkerStatusRead(BaseModel):
    worker_id: str
    status: str
    last_heartbeat_at: str | None
    heartbeat_age_seconds: float | None
    current_job_id: str | None
    current_stage: str | None
    alive: bool


class ProviderStatus(BaseModel):
    id: str
    label: str
    configured: bool
    is_active: bool = False
    api_key_env: str | None = None
    base_url_env: str | None = None
    default_model: str = ""


class SystemStatus(BaseModel):
    app_env: str
    app_name: str
    database: DependencyStatus
    ffmpeg: DependencyStatus
    ffprobe: DependencyStatus
    gemini_key_configured: bool
    ai_key_configured: bool = True
    ai_provider: str
    ai_provider_label: str | None = None
    default_model: str
    providers: list[ProviderStatus] = Field(default_factory=list)
    configured_providers: list[str] = Field(default_factory=list)
    worker: WorkerStatusRead | None
    data_dir: str
    disk: DiskInfo | None
    queued_jobs: int
    active_jobs: int


class ModelProfile(BaseModel):
    id: str
    label: str
    supports_audio: bool
    supports_structured_output: bool
    capability_known: bool = True
    thinking_level_default: str | None = None
    notes: str | None = None
    provider: str = "gemini"
    audio_input_kind: str = "file_uri"
    structured_output_kind: str = "gemini_schema"
    #: True when the model id came from the provider's live model list.
    discovered: bool = False
    is_default: bool = False
    #: True when the model is enabled in its provider's allow-list.
    is_configured: bool = True
    #: True when the provider has a key/endpoint configured in env.
    provider_configured: bool = True
    #: True when the model may be chosen for a new analysis right now.
    selectable: bool = False
    provider_label: str | None = None


class ProviderCatalogEntry(BaseModel):
    id: str
    label: str
    configured: bool
    is_active: bool = False
    api_key_env: str | None = None
    base_url_env: str | None = None
    allowed_models_env: str | None = None
    default_model: str = ""
    models: list[ModelProfile] = Field(default_factory=list)
    #: Error from the live model-list request, if it failed.
    models_error: str | None = None


class ModelsResponse(BaseModel):
    models: list[ModelProfile]
    default_model: str
    default_provider: str | None = None
    #: Model ids that may be selected right now (configured providers only).
    selectable_models: list[str] = []
    providers: list[ProviderCatalogEntry] = Field(default_factory=list)


class QuotaResponse(BaseModel):
    """Application-tracked usage only - never a claim about Google's own quota."""

    label: str = "Application-tracked usage"
    requests_today: int
    rpd_limit: int
    rolling_minute_requests: int
    rpm_limit: int
    rolling_minute_tokens: int
    tpm_limit: int
    min_interval_seconds: float
    estimated_next_request_tokens: int | None = None
    daily_budget_reached: bool = False
    warning: str | None = None


class CleanupResponse(BaseModel):
    aborted_upload_sessions: int
    deleted_files: int
    freed_bytes: int
    orphan_directories: list[str] = Field(default_factory=list)
    details: list[dict[str, Any]] = Field(default_factory=list)


class StorageUsageResponse(BaseModel):
    jobs: int
    source_bytes: float
    audio_bytes: float
    chunk_bytes: float
    output_bytes: float
    total_bytes: float
    available_bytes: float
    data_dir: str
