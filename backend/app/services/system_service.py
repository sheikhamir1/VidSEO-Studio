"""SystemService: status, quota, models and storage reporting for the UI."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.enums import ACTIVE_JOB_STATUSES, JobStatus
from app.core.errors import GeminiError
from app.core.security import disk_usage
from app.repositories.ai_requests import AIRequestRepository
from app.repositories.jobs import JobRepository
from app.repositories.settings import AppSettingsRepository
from app.repositories.workers import WorkerStateRepository
from app.services.ai.model_discovery import refresh_configured_models
from app.services.ai.model_registry import (
    all_models,
    default_model,
    default_provider,
    provider_catalog,
    provider_label,
    require_provider_configured,
    validate_model_for_audio,
)
from app.services.ai.usage import estimate_chunk_input_tokens
from app.services.media.ffmpeg_runner import binary_available
from app.services.prompts.defaults import MAP_SYSTEM_PROMPT
from app.services.storage import StorageService


class SystemService:
    def __init__(self, session: AsyncSession, *, storage: StorageService | None = None) -> None:
        self.session = session
        self.storage = storage or StorageService()

    # ---------------------------------------------------------- global default
    async def _global_selection(self) -> tuple[str, str]:
        """Return the persisted (provider, model) default, or a safe fallback."""
        record = await AppSettingsRepository(self.session).get_or_create()
        provider = (record.default_provider or settings.ai_provider).strip().lower()
        model = (record.default_model or "").strip()
        if provider and model and self._is_valid_selection(provider, model):
            return provider, model
        fallback_provider = settings.ai_provider
        return fallback_provider, default_model(fallback_provider)

    @staticmethod
    def _is_valid_selection(provider: str, model: str) -> bool:
        if not settings.provider_key_configured(provider):
            return False
        try:
            validate_model_for_audio(model, provider=provider)
        except GeminiError:
            return False
        return True

    async def update_model_selection(self, provider: str, model: str) -> dict[str, Any]:
        """Persist the global default used by new analyses."""
        provider = provider.strip().lower()
        require_provider_configured(provider)
        profile = validate_model_for_audio(model, provider=provider)
        repo = AppSettingsRepository(self.session)
        record = await repo.get_or_create()
        await repo.update(record, default_provider=profile.provider, default_model=model)
        return await self.models()

    # ------------------------------------------------------------------ status
    async def status(self) -> dict[str, Any]:
        database_ok, database_detail = await self._check_database()

        ffmpeg_ok = binary_available(settings.ffmpeg_binary)
        ffprobe_ok = binary_available(settings.ffprobe_binary)

        worker_payload: dict[str, Any] | None = None
        queued = 0
        active = 0

        if database_ok:
            worker_row = await WorkerStateRepository(self.session).get_first()
            counts = await JobRepository(self.session).counts_by_status()
            queued = counts.get(JobStatus.QUEUED.value, 0)
            active = sum(counts.get(status, 0) for status in ACTIVE_JOB_STATUSES)
            if worker_row is not None:
                from app.core.timeutils import utcnow

                age = (utcnow() - worker_row.last_heartbeat_at).total_seconds()
                worker_payload = {
                    "worker_id": worker_row.worker_id,
                    "status": worker_row.status,
                    "last_heartbeat_at": worker_row.last_heartbeat_at.isoformat(),
                    "heartbeat_age_seconds": round(age, 1),
                    "current_job_id": str(worker_row.current_job_id) if worker_row.current_job_id else None,
                    "current_stage": worker_row.current_stage,
                    "alive": age <= settings.worker_stale_seconds,
                }

        disk = None
        try:
            info = disk_usage(settings.data_dir)
            disk = {
                "path": info["path"],
                "total_bytes": info["total_bytes"],
                "used_bytes": info["used_bytes"],
                "free_bytes": info["free_bytes"],
                "used_percent": info["used_percent"],
            }
        except OSError:
            disk = None

        return {
            "app_env": settings.app_env,
            "app_name": settings.app_name,
            "database": {"ok": database_ok, "detail": database_detail},
            "ffmpeg": {
                "ok": ffmpeg_ok,
                "detail": "available" if ffmpeg_ok else "FFmpeg is not installed or not on PATH.",
            },
            "ffprobe": {
                "ok": ffprobe_ok,
                "detail": "available" if ffprobe_ok else "FFprobe is not installed or not on PATH.",
            },
            # The API key itself is never returned - only whether it is configured.
            # ``gemini_key_configured`` reflects Gemini specifically; the active
            # provider's state is in ``ai_key_configured`` and every provider is
            # listed in ``providers`` so the UI never hardcodes Gemini.
            "gemini_key_configured": settings.provider_key_configured("gemini"),
            "ai_key_configured": settings.provider_key_configured(settings.ai_provider),
            "ai_provider": settings.ai_provider,
            "ai_provider_label": provider_label(settings.ai_provider),
            "default_model": default_model(),
            "providers": [
                {
                    "id": provider["id"],
                    "label": provider["label"],
                    "configured": provider["configured"],
                    "is_active": provider["is_active"],
                    "api_key_env": provider["api_key_env"],
                    "base_url_env": provider["base_url_env"],
                    "default_model": provider["default_model"],
                }
                for provider in provider_catalog()
            ],
            "configured_providers": [
                provider["id"] for provider in provider_catalog() if provider["configured"]
            ],
            "worker": worker_payload,
            "data_dir": str(settings.data_dir),
            "disk": disk,
            "queued_jobs": queued,
            "active_jobs": active,
        }

    async def models(self) -> dict[str, Any]:
        # Ask configured providers for their live model lists (cached, safe on failure).
        await refresh_configured_models()
        global_provider, global_model = await self._global_selection()
        default = default_model()
        active = default_provider()
        providers = provider_catalog()

        # Flat list (kept for compatibility) with provider-aware flags.
        models: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for provider in providers:
            for model in provider["models"]:
                key = (model["provider"], model["id"])
                if key in seen:
                    continue
                seen.add(key)
                models.append(model)
        for profile, is_configured in all_models():
            key = (profile.provider, profile.id)
            if key in seen:
                continue
            seen.add(key)
            models.append(
                {
                    **profile.to_dict(
                        is_default=profile.id == default and profile.provider == active,
                        is_configured=is_configured,
                        provider_configured=settings.provider_key_configured(profile.provider),
                    ),
                    "provider_label": provider_label(profile.provider),
                }
            )

        return {
            "models": models,
            "default_model": default,
            "default_provider": active,
            "global_default_provider": global_provider,
            "global_default_model": global_model,
            "selectable_models": [
                model["id"]
                for model in models
                if model.get("supports_audio") and model.get("is_configured")
            ],
            "providers": providers,
        }

    # ------------------------------------------------------------------- quota
    async def quota(self) -> dict[str, Any]:
        repo = AIRequestRepository(self.session)
        requests_today = await repo.requests_today()
        tokens_today = await repo.tokens_today()
        rolling_requests = await repo.rolling_minute_requests()
        rolling_tokens = await repo.rolling_minute_tokens()

        # Estimate the next Map request cost from a nominal chunk.
        estimated_next = estimate_chunk_input_tokens(
            settings.chunk_duration_seconds, system_prompt=MAP_SYSTEM_PROMPT
        )

        return {
            "label": "Application-tracked usage",
            "requests_today": requests_today,
            "tokens_today": tokens_today,
            "rolling_minute_requests": rolling_requests,
            "rolling_minute_tokens": rolling_tokens,
            "min_interval_seconds": settings.gemini_min_interval_seconds,
            "estimated_next_request_tokens": estimated_next,
        }

    async def storage_usage(self) -> dict[str, Any]:
        return self.storage.storage_usage()

    # --------------------------------------------------------------- internals
    async def _check_database(self) -> tuple[bool, str | None]:
        try:
            await self.session.execute(text("SELECT 1"))
            return True, None
        except Exception as exc:
            return False, exc.__class__.__name__
