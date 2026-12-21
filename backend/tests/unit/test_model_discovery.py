"""Live provider model-list discovery (no real network in tests)."""

from __future__ import annotations

import httpx

from app.core.config import settings
from app.services.ai import model_discovery, model_registry


async def test_openai_style_discovery_lists_and_validates_models(monkeypatch):
    monkeypatch.setattr(settings, "model_discovery_enabled", True)
    monkeypatch.setattr(settings, "openai_compatible_base_url", "https://gateway.test/v1")
    monkeypatch.setattr(settings, "openai_compatible_api_key", "secret-key")
    monkeypatch.setattr(settings, "openai_compatible_model", "")

    captured: dict[str, str | None] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={"data": [{"id": "vendor/audio-1"}, {"id": "vendor/text-2"}]},
        )

    ids = await model_discovery.refresh_provider_models(
        "openai-compatible", force=True, transport=httpx.MockTransport(handler)
    )
    assert ids == ["vendor/audio-1", "vendor/text-2"]
    assert captured["url"] == "https://gateway.test/v1/models"
    assert captured["auth"] == "Bearer secret-key"
    assert model_discovery.discovered_model_ids("openai-compatible") == ids

    assert "vendor/audio-1" in model_registry.provider_model_ids("openai-compatible")
    catalog = {entry["id"]: entry for entry in model_registry.provider_catalog()}
    models = {model["id"]: model for model in catalog["openai-compatible"]["models"]}
    assert models["vendor/audio-1"]["discovered"] is True
    assert models["vendor/audio-1"]["selectable"] is True
    profile = model_registry.validate_model_for_audio(
        "vendor/audio-1", provider="openai-compatible"
    )
    assert profile.provider == "openai-compatible"


async def test_discovery_error_is_safe_and_keeps_previous_models(monkeypatch):
    monkeypatch.setattr(settings, "model_discovery_enabled", True)
    monkeypatch.setattr(settings, "openai_compatible_base_url", "https://gateway.test/v1")
    monkeypatch.setattr(settings, "openai_compatible_api_key", "secret-key")

    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"id": "vendor/model-a"}]})

    first = await model_discovery.refresh_provider_models(
        "openai-compatible", force=True, transport=httpx.MockTransport(ok_handler)
    )
    assert first == ["vendor/model-a"]

    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad key"})

    kept = await model_discovery.refresh_provider_models(
        "openai-compatible", force=True, transport=httpx.MockTransport(fail_handler)
    )
    assert kept == ["vendor/model-a"]
    error = model_discovery.discovered_models_error("openai-compatible")
    assert error is not None
    assert "401" in error
    assert "secret-key" not in error


async def test_gemini_discovery_strips_prefix_and_paginates(monkeypatch):
    monkeypatch.setattr(settings, "model_discovery_enabled", True)
    monkeypatch.setattr(settings, "gemini_api_key", "g-key")

    seen_tokens: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        token = request.url.params.get("pageToken")
        seen_tokens.append(token)
        assert request.url.params.get("key") == "g-key"
        if token is None:
            return httpx.Response(
                200,
                json={"models": [{"name": "models/gemini-9-flash"}], "nextPageToken": "p2"},
            )
        return httpx.Response(200, json={"models": [{"name": "models/gemini-9-pro"}]})

    ids = await model_discovery.refresh_provider_models(
        "gemini", force=True, transport=httpx.MockTransport(handler)
    )
    assert ids == ["gemini-9-flash", "gemini-9-pro"]
    assert seen_tokens == [None, "p2"]


async def test_failed_discovery_reports_error_in_catalog(monkeypatch):
    monkeypatch.setattr(settings, "model_discovery_enabled", True)
    monkeypatch.setattr(settings, "gemini_api_key", "g-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="upstream failed")

    await model_discovery.refresh_provider_models(
        "gemini", force=True, transport=httpx.MockTransport(handler)
    )
    catalog = {entry["id"]: entry for entry in model_registry.provider_catalog()}
    assert catalog["gemini"]["models_error"] is not None
    # Configured allow-list models are still shown as a fallback.
    assert catalog["gemini"]["models"]
