"""Health, readiness and system endpoints."""

from __future__ import annotations

import pytest

from app.core.config import settings

pytest_plugins: list[str] = []
prefix = settings.api_v1_prefix


async def test_health_ok(client):
    response = await client.get(f"{prefix}/health")
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["status"] == "ok"
    assert body["error"] is None


async def test_ready_reports_dependencies(client):
    response = await client.get(f"{prefix}/ready")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["database"]["ok"] is True, data["database"]
    assert "gemini_key_configured" in data


async def test_system_status_never_leaks_the_api_key(client):
    response = await client.get(f"{prefix}/system/status")
    assert response.status_code == 200
    data = response.json()["data"]
    assert "gemini_key_configured" in data
    serialized = str(data).lower()
    for secret in (
        settings.gemini_api_key,
        settings.openai_api_key,
        settings.openrouter_api_key,
        settings.nvidia_api_key,
        settings.openai_compatible_api_key,
    ):
        if secret:
            assert secret.lower() not in serialized
    assert "providers" in data
    assert data["data_dir"]


async def test_models_endpoint_reports_capabilities(client):
    response = await client.get(f"{prefix}/system/models")
    data = response.json()["data"]
    assert data["default_model"] == settings.active_default_model
    profiles = {model["id"]: model for model in data["models"]}
    assert profiles[data["default_model"]]["supports_audio"] is True
    assert profiles[data["default_model"]]["is_configured"] is True
    assert data["default_provider"] == settings.ai_provider
    assert data.get("providers")
    # Capability metadata is never assumed: a text-only model is reported as
    # audio-incapable AND not selectable.
    text_model = profiles["gemini-3.0-text-preview"]
    assert text_model["supports_audio"] is False
    assert text_model["is_configured"] is False
    assert "gemini-3.0-text-preview" not in data["selectable_models"]
    assert data["default_model"] in data["selectable_models"]


async def test_quota_endpoint_reports_actual_usage_without_limits(client):
    response = await client.get(f"{prefix}/system/quota")
    data = response.json()["data"]
    assert data["label"] == "Application-tracked usage"
    assert isinstance(data["requests_today"], int)
    assert isinstance(data["tokens_today"], int)
    # The tracker reports real usage only; it must not advertise quota limits.
    for limit_field in ("rpd_limit", "rpm_limit", "tpm_limit", "daily_budget_reached"):
        assert limit_field not in data


async def test_global_model_selection_is_persisted(client):
    """Settings → Model registry writes a server-side default for new analyses."""
    models = (await client.get(f"{prefix}/system/models")).json()["data"]
    original = {
        "provider": models["global_default_provider"],
        "model": models["global_default_model"],
    }
    configured = [
        provider
        for provider in models["providers"]
        if provider["configured"] and any(model["selectable"] for model in provider["models"])
    ]
    if not configured:
        pytest.skip("No configured provider with selectable models")

    provider = next((item for item in configured if item["id"] == original["provider"]), configured[0])
    target = next(
        (model for model in provider["models"] if model["selectable"] and model["id"] != original["model"]),
        None,
    )
    if target is None:
        pytest.skip("Only one selectable model for the provider")

    try:
        response = await client.put(
            f"{prefix}/system/models/selection",
            json={"provider": provider["id"], "model": target["id"]},
        )
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["global_default_provider"] == provider["id"]
        assert data["global_default_model"] == target["id"]

        refreshed = (await client.get(f"{prefix}/system/models")).json()["data"]
        assert refreshed["global_default_provider"] == provider["id"]
        assert refreshed["global_default_model"] == target["id"]

        invalid = await client.put(
            f"{prefix}/system/models/selection",
            json={"provider": provider["id"], "model": "definitely-not-a-model"},
        )
        assert invalid.status_code == 422
    finally:
        await client.put(f"{prefix}/system/models/selection", json=original)
