"""Discover the live model list offered by each configured AI provider.

The static registry only declares known capabilities. This module asks each
configured provider's own API which models it currently offers, so the UI can
show the provider's real model list instead of a hardcoded subset.

Results are cached in memory with a short TTL. Discovery failures never break
the app: the last good list is kept and the error is reported to the UI.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"
_CACHE_TTL_SECONDS = 300.0
_ERROR_TTL_SECONDS = 30.0
_OPENAI_STYLE_PROVIDERS = ("openai", "openrouter", "nvidia", "openai-compatible")


@dataclass
class _CacheEntry:
    fetched_at: float
    models: list[str] = field(default_factory=list)
    error: str | None = None
    ttl_seconds: float = _CACHE_TTL_SECONDS

    def fresh(self) -> bool:
        return (time.monotonic() - self.fetched_at) < self.ttl_seconds


_cache: dict[str, _CacheEntry] = {}


def discovered_model_ids(provider: str) -> list[str]:
    """Last successfully discovered model ids for ``provider`` (may be empty)."""
    entry = _cache.get(provider.strip().lower())
    return list(entry.models) if entry is not None else []


def discovered_models_error(provider: str) -> str | None:
    """Last discovery error for ``provider``, if any."""
    entry = _cache.get(provider.strip().lower())
    return entry.error if entry is not None else None


def set_cached_models(
    provider: str, model_ids: list[str], error: str | None = None
) -> None:
    _cache[provider.strip().lower()] = _CacheEntry(
        fetched_at=time.monotonic(),
        models=list(model_ids),
        error=error,
        ttl_seconds=_CACHE_TTL_SECONDS if error is None else _ERROR_TTL_SECONDS,
    )


def clear_model_cache() -> None:
    _cache.clear()


def _safe_error(exc: Exception) -> str:
    """Build an error message that never contains URLs or API keys."""
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status in (401, 403):
            return f"Provider rejected the credentials (HTTP {status})."
        return f"Provider returned HTTP {status} while listing models."
    if isinstance(exc, httpx.TimeoutException):
        return "Provider model list request timed out."
    if isinstance(exc, httpx.RequestError):
        return f"Could not reach the provider to list models ({type(exc).__name__})."
    if isinstance(exc, ValueError):
        return "Provider returned an unexpected model list format."
    return f"Model discovery failed ({type(exc).__name__})."


def _parse_openai_style(payload: Any) -> list[str]:
    entries: list[Any]
    if isinstance(payload, dict):
        entries = payload.get("data") or payload.get("models") or []
    elif isinstance(payload, list):
        entries = payload
    else:
        entries = []
    model_ids: list[str] = []
    for entry in entries:
        if isinstance(entry, str):
            model_id = entry
        elif isinstance(entry, dict):
            model_id = entry.get("id") or entry.get("name") or ""
        else:
            model_id = ""
        model_id = str(model_id).strip()
        if model_id and model_id not in model_ids:
            model_ids.append(model_id)
    return model_ids


def _parse_gemini(payload: Any) -> tuple[list[str], str | None]:
    if not isinstance(payload, dict):
        return [], None
    entries = payload.get("models") or []
    model_ids: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or "").strip()
        if name.startswith("models/"):
            name = name[len("models/") :]
        if name and name not in model_ids:
            model_ids.append(name)
    next_page = payload.get("nextPageToken")
    return model_ids, str(next_page) if next_page else None


async def _fetch_gemini_models(
    *, transport: httpx.AsyncBaseTransport | None = None
) -> list[str]:
    api_key = settings.gemini_api_key
    if not api_key:
        raise httpx.RequestError("Gemini API key is not configured.")
    model_ids: list[str] = []
    page_token: str | None = None
    async with httpx.AsyncClient(
        timeout=settings.model_discovery_timeout_seconds, transport=transport
    ) as client:
        for _ in range(20):  # hard page guard
            params: dict[str, Any] = {"key": api_key, "pageSize": 1000}
            if page_token:
                params["pageToken"] = page_token
            response = await client.get(GEMINI_MODELS_URL, params=params)
            response.raise_for_status()
            ids, next_page = _parse_gemini(response.json())
            for model_id in ids:
                if model_id not in model_ids:
                    model_ids.append(model_id)
            if not next_page:
                break
            page_token = next_page
    return model_ids


async def _fetch_openai_style_models(
    provider: str, *, transport: httpx.AsyncBaseTransport | None = None
) -> list[str]:
    base_url = (settings.provider_base_url(provider) or "").rstrip("/")
    if not base_url:
        return []
    headers = {"Accept": "application/json"}
    api_key = settings.provider_api_key(provider)
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if provider == "openrouter":
        headers["X-Title"] = "YouTube SEO Studio"
        if settings.openrouter_http_referer:
            headers["HTTP-Referer"] = settings.openrouter_http_referer
    async with httpx.AsyncClient(
        timeout=settings.model_discovery_timeout_seconds, transport=transport
    ) as client:
        response = await client.get(f"{base_url}/models", headers=headers)
        response.raise_for_status()
        return _parse_openai_style(response.json())


async def _fetch_provider_models(
    provider: str, *, transport: httpx.AsyncBaseTransport | None = None
) -> list[str]:
    if provider == "gemini":
        return await _fetch_gemini_models(transport=transport)
    if provider in _OPENAI_STYLE_PROVIDERS:
        return await _fetch_openai_style_models(provider, transport=transport)
    return []


async def refresh_provider_models(
    provider: str,
    *,
    force: bool = False,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[str]:
    """Refresh and cache the model list for one provider."""
    resolved = provider.strip().lower()
    if resolved == "mock":
        return []
    if not settings.model_discovery_enabled:
        return discovered_model_ids(resolved)
    previous = _cache.get(resolved)
    if previous is not None and previous.fresh() and not force:
        return list(previous.models)
    if not settings.provider_key_configured(resolved):
        set_cached_models(resolved, [])
        return []
    try:
        model_ids = await _fetch_provider_models(resolved, transport=transport)
        error = None
    except Exception as exc:  # never let discovery break the app
        model_ids = list(previous.models) if previous is not None else []
        error = _safe_error(exc)
        logger.warning("model_discovery_failed provider=%s error=%s", resolved, error)
    set_cached_models(resolved, model_ids, error)
    return model_ids


async def refresh_configured_models(
    *, force: bool = False, transport: httpx.AsyncBaseTransport | None = None
) -> dict[str, list[str]]:
    """Refresh model lists for every configured provider concurrently."""
    if not settings.model_discovery_enabled:
        return {}
    # Lazy import avoids a circular import with the model registry.
    from app.services.ai.model_registry import PROVIDER_ORDER

    providers = [provider for provider in PROVIDER_ORDER if settings.provider_key_configured(provider)]
    if not providers:
        return {}
    results = await asyncio.gather(
        *(
            refresh_provider_models(provider, force=force, transport=transport)
            for provider in providers
        ),
        return_exceptions=True,
    )
    return {
        provider: (result if isinstance(result, list) else [])
        for provider, result in zip(providers, results, strict=True)
    }
