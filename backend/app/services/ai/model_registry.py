"""Model capability registry.

Capabilities are declared explicitly. Unknown models are reported as unknown and
must be configured before use - the application never silently assumes support.

The registry is provider-aware: every provider declared in the environment
(Gemini, OpenAI, OpenRouter, NVIDIA, generic OpenAI-compatible, mock) can be
inspected and used when its key/endpoint is configured. ``AI_PROVIDER`` only
chooses the default provider/model pre-selected in the UI; a job may pick any
configured provider's allowed audio model.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from app.core.config import settings
from app.services.ai import model_discovery


@dataclass(frozen=True)
class ModelProfile:
    id: str
    label: str
    supports_audio: bool
    supports_structured_output: bool
    capability_known: bool = True
    thinking_level_default: str | None = None
    notes: str | None = None
    provider: str = "gemini"
    # How audio is sent: file_uri (Gemini Files API) | input_audio | audio_url.
    audio_input_kind: str = "file_uri"
    # How JSON output is requested: gemini_schema | json_schema | json_object | none.
    structured_output_kind: str = "gemini_schema"
    # True when the model id came from the provider's live model list.
    discovered: bool = False

    def to_dict(
        self,
        *,
        is_default: bool = False,
        is_configured: bool = True,
        selectable: bool | None = None,
        provider_configured: bool | None = None,
    ) -> dict:
        payload = asdict(self)
        payload["is_default"] = is_default
        # ``is_configured`` = the model is enabled in its provider's allow-list
        # and may therefore be chosen when that provider is configured.
        payload["is_configured"] = is_configured
        if provider_configured is None:
            provider_configured = settings.provider_key_configured(self.provider)
        if selectable is None:
            selectable = self.supports_audio and is_configured and provider_configured
        payload["provider_configured"] = bool(provider_configured)
        payload["selectable"] = bool(selectable)
        return payload


MODEL_PROFILES: dict[str, ModelProfile] = {
    "gemini-3.5-flash-lite": ModelProfile(
        id="gemini-3.5-flash-lite",
        label="Gemini 3.5 Flash lite",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default="high",
        notes="Default model: audio understanding with long-context support.",
    ),
    "gemini-3.1-flash-lite": ModelProfile(
        id="gemini-3.1-flash-lite",
        label="Gemini 3.1 Flash lite",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default="high",
        notes="2nd Model: audio understanding with long-context support.",
    ),
    "gemini-3.8-flash": ModelProfile(
        id="gemini-3.8-flash",
        label="Gemini 3.8 Flash",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default="low",
        notes="New Model But Limited RPD",
    ),
    "gemini-3.5-flash": ModelProfile(
        id="gemini-3.5-flash",
        label="Gemini 3.5 Flash",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default=None,
        notes="Audio understanding with long-context support.",
    ),
    "gemini-3.6-flash": ModelProfile(
        id="gemini-3.6-flash",
        label="Gemini 3.6 Flash",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default=None,
        notes="Audio understanding with long-context support.",
    ),
    "gemini-3.7-flash": ModelProfile(
        id="gemini-3.7-flash",
        label="Gemini 3.7 Flash",
        supports_audio=True,
        supports_structured_output=True,
        thinking_level_default=None,
        notes="Audio understanding with long-context support.",
    ),
    # OpenAI (audio input via input_audio wav/mp3 parts; gpt-audio-1.5 is the
    # current generally available audio model after the 4o-audio deprecations).
    "gpt-audio-1.5": ModelProfile(
        id="gpt-audio-1.5",
        label="GPT Audio 1.5 (OpenAI)",
        supports_audio=True,
        supports_structured_output=True,
        provider="openai",
        audio_input_kind="input_audio",
        structured_output_kind="json_schema",
        notes="OpenAI audio model. Use shorter chunks via CHUNK_DURATION_SECONDS.",
    ),
    "gpt-audio-mini": ModelProfile(
        id="gpt-audio-mini",
        label="GPT Audio Mini (OpenAI)",
        supports_audio=True,
        supports_structured_output=True,
        provider="openai",
        audio_input_kind="input_audio",
        structured_output_kind="json_schema",
        notes="Cost-efficient OpenAI audio model.",
    ),
    # OpenRouter (chat-completions input_audio; defaults to json_object because
    # routing may land on backends without strict json_schema support).
    "openai/gpt-audio": ModelProfile(
        id="openai/gpt-audio",
        label="GPT Audio via OpenRouter",
        supports_audio=True,
        supports_structured_output=True,
        provider="openrouter",
        audio_input_kind="input_audio",
        structured_output_kind="json_object",
        notes="OpenAI GPT Audio routed through OpenRouter.",
    ),
    "openai/gpt-audio-mini": ModelProfile(
        id="openai/gpt-audio-mini",
        label="GPT Audio Mini via OpenRouter",
        supports_audio=True,
        supports_structured_output=True,
        provider="openrouter",
        audio_input_kind="input_audio",
        structured_output_kind="json_object",
        notes="Cost-efficient GPT Audio Mini via OpenRouter.",
    ),
    "mistralai/voxtral-small-24b-2507": ModelProfile(
        id="mistralai/voxtral-small-24b-2507",
        label="Voxtral Small 24B (OpenRouter)",
        supports_audio=True,
        supports_structured_output=True,
        provider="openrouter",
        audio_input_kind="input_audio",
        structured_output_kind="json_object",
        notes="Mistral audio-understanding model via OpenRouter.",
    ),
    # NVIDIA NIM (audio_url data-URL parts).
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": ModelProfile(
        id="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        label="Nemotron 3 Nano Omni (NVIDIA)",
        supports_audio=True,
        supports_structured_output=True,
        provider="nvidia",
        audio_input_kind="audio_url",
        structured_output_kind="json_object",
        notes="NVIDIA omni model with audio input via audio_url.",
    ),
    "microsoft/phi-4-multimodal-instruct": ModelProfile(
        id="microsoft/phi-4-multimodal-instruct",
        label="Phi-4 Multimodal (NVIDIA)",
        supports_audio=True,
        supports_structured_output=True,
        provider="nvidia",
        audio_input_kind="audio_url",
        structured_output_kind="json_object",
        notes="Microsoft multimodal model on NVIDIA NIM (wav/mp3 audio).",
    ),
    # A deliberately declared-but-incapable profile so the UI can prove that
    # audio-incapable models are disabled rather than silently switched.
    "gemini-3.0-text-preview": ModelProfile(
        id="gemini-3.0-text-preview",
        label="Gemini 3.0 Text Preview",
        supports_audio=False,
        supports_structured_output=True,
        thinking_level_default=None,
        notes="Text-only preview model: audio analysis is not supported.",
    ),
}


# Provider metadata used by the API/UI and for clear error messages.
PROVIDER_ORDER: tuple[str, ...] = (
    "gemini",
    "openai",
    "openrouter",
    "nvidia",
    "openai-compatible",
)

PROVIDER_INFO: dict[str, dict[str, str | None]] = {
    "gemini": {
        "label": "Google Gemini",
        "api_key_env": "GEMINI_API_KEY",
        "base_url_env": None,
        "allowed_models_env": "GEMINI_ALLOWED_MODELS",
        "default_model_env": "GEMINI_MODEL",
    },
    "openai": {
        "label": "OpenAI",
        "api_key_env": "OPENAI_API_KEY",
        "base_url_env": "OPENAI_BASE_URL",
        "allowed_models_env": "OPENAI_ALLOWED_MODELS",
        "default_model_env": "OPENAI_MODEL",
    },
    "openrouter": {
        "label": "OpenRouter",
        "api_key_env": "OPENROUTER_API_KEY",
        "base_url_env": "OPENROUTER_BASE_URL",
        "allowed_models_env": "OPENROUTER_ALLOWED_MODELS",
        "default_model_env": "OPENROUTER_MODEL",
    },
    "nvidia": {
        "label": "NVIDIA NIM",
        "api_key_env": "NVIDIA_API_KEY",
        "base_url_env": "NVIDIA_BASE_URL",
        "allowed_models_env": "NVIDIA_ALLOWED_MODELS",
        "default_model_env": "NVIDIA_MODEL",
    },
    "openai-compatible": {
        "label": "OpenAI-compatible",
        "api_key_env": "OPENAI_COMPATIBLE_API_KEY",
        "base_url_env": "OPENAI_COMPATIBLE_BASE_URL",
        "allowed_models_env": "OPENAI_COMPATIBLE_ALLOWED_MODELS",
        "default_model_env": "OPENAI_COMPATIBLE_MODEL",
    },
    "mock": {
        "label": "Mock (offline)",
        "api_key_env": None,
        "base_url_env": None,
        "allowed_models_env": None,
        "default_model_env": None,
    },
}


def provider_label(provider: str) -> str:
    return str(PROVIDER_INFO.get(provider, {}).get("label") or provider)


def allowed_models_env(provider: str) -> str:
    return str(
        PROVIDER_INFO.get(provider, {}).get("allowed_models_env") or "GEMINI_ALLOWED_MODELS"
    )


def get_profile(model_id: str, provider: str | None = None) -> ModelProfile:
    """Return a profile for a configured model id.

    ``provider`` lets the generic OpenAI-compatible endpoint declare arbitrary
    models as audio-capable without registering a static profile. An explicit
    ``openai-compatible`` provider always wins, even when the model id matches
    a built-in preset (any gateway may serve any model name).
    """
    inferred_provider = (provider or "").strip().lower()
    if not inferred_provider and settings.ai_provider == "openai-compatible":
        inferred_provider = "openai-compatible"
    discovered = model_id in model_discovery.discovered_model_ids(inferred_provider)
    if inferred_provider == "openai-compatible":
        structured_kind = settings.openai_compatible_structured_kind or "json_object"
        known = MODEL_PROFILES.get(model_id)
        return ModelProfile(
            id=model_id,
            label=known.label if known is not None else model_id,
            supports_audio=True,
            supports_structured_output=structured_kind != "none",
            capability_known=True,
            discovered=discovered,
            notes="User-configured OpenAI-compatible model (any base URL).",
            provider="openai-compatible",
            audio_input_kind=settings.openai_compatible_audio_input_kind or "input_audio",
            structured_output_kind=structured_kind,
        )
    profile = MODEL_PROFILES.get(model_id)
    if profile is not None:
        return profile
    if discovered:
        # The provider itself listed this model, but we do not know whether it
        # accepts audio. Let the user pick it (the provider will validate) and
        # flag the capability as unverified.
        dialect = {
            "gemini": ("file_uri", "gemini_schema"),
            "openrouter": ("input_audio", "json_object"),
            "nvidia": ("audio_url", "json_object"),
            "openai": ("input_audio", "json_schema"),
        }.get(inferred_provider, ("input_audio", "json_object"))
        return ModelProfile(
            id=model_id,
            label=model_id,
            supports_audio=True,
            supports_structured_output=True,
            capability_known=False,
            discovered=True,
            notes="Listed by the provider. Audio support is not verified.",
            provider=inferred_provider or settings.ai_provider,
            audio_input_kind=dialect[0],
            structured_output_kind=dialect[1],
        )
    # Unknown model from environment configuration: capability metadata is
    # explicitly unknown, so the UI requires confirmation before use.
    return ModelProfile(
        id=model_id,
        label=model_id,
        supports_audio=False,
        supports_structured_output=False,
        capability_known=False,
        notes="Unknown model: capability metadata must be configured before use.",
        provider=inferred_provider or settings.ai_provider,
    )


def resolve_provider(model_id: str, provider: str | None = None) -> str:
    """Resolve which provider serves ``model_id``.

    Known models carry their provider in the registry so any configured
    provider can be used from the same backend process. Unknown models use the
    explicit provider when given, otherwise the active provider.
    """
    explicit = (provider or "").strip().lower()
    if explicit == "openai-compatible":
        return "openai-compatible"
    profile = MODEL_PROFILES.get(model_id)
    if profile is not None:
        return profile.provider
    if explicit:
        return explicit
    if settings.ai_provider == "openai-compatible":
        return "openai-compatible"
    for candidate in PROVIDER_ORDER:
        if candidate == "gemini":
            continue
        if model_id in provider_model_ids(candidate):
            return candidate
    if model_id in provider_model_ids("gemini"):
        return "gemini"
    return settings.ai_provider


def configured_model_ids(provider: str | None = None) -> list[str]:
    resolved = (provider or settings.ai_provider).strip().lower()
    allowed = [model_id for model_id in settings.provider_allowed_models(resolved) if model_id]
    if allowed:
        return allowed
    default = settings.provider_default_model(resolved)
    return [default] if default else []


def provider_model_ids(provider: str | None = None) -> list[str]:
    """All model ids for a provider: env allow-list first, then discovered ids."""
    resolved = (provider or settings.ai_provider).strip().lower()
    ordered: list[str] = []
    for model_id in configured_model_ids(resolved):
        if model_id not in ordered:
            ordered.append(model_id)
    for model_id in model_discovery.discovered_model_ids(resolved):
        if model_id not in ordered:
            ordered.append(model_id)
    return ordered


def available_models(provider: str | None = None) -> list[ModelProfile]:
    """All models offered by one provider (configured allow-list + live list)."""
    resolved = (provider or settings.ai_provider).strip().lower()
    return [get_profile(model_id, resolved) for model_id in provider_model_ids(resolved)]


def provider_catalog() -> list[dict]:
    """Every provider plus its allowed models and configured state.

    The active ``AI_PROVIDER`` is listed as the default; all other providers are
    still shown so the UI is driven by what is actually configured in env.
    """
    providers = list(PROVIDER_ORDER)
    if settings.ai_provider == "mock":
        providers.append("mock")

    catalog: list[dict] = []
    for provider in providers:
        info = PROVIDER_INFO.get(provider, {})
        configured = settings.provider_key_configured(provider)
        default = default_model(provider)
        models: list[dict] = []
        for profile in available_models(provider):
            models.append(
                {
                    **profile.to_dict(
                        is_default=profile.id == default,
                        is_configured=True,
                        provider_configured=configured,
                    ),
                    "provider_label": provider_label(provider),
                }
            )
        catalog.append(
            {
                "id": provider,
                "label": provider_label(provider),
                "configured": configured,
                "is_active": provider == settings.ai_provider,
                "api_key_env": info.get("api_key_env"),
                "base_url_env": info.get("base_url_env"),
                "allowed_models_env": info.get("allowed_models_env"),
                "default_model": default,
                "models": models,
                "models_error": model_discovery.discovered_models_error(provider),
            }
        )
    return catalog


def all_models() -> list[tuple[ModelProfile, bool]]:
    """Every model the UI may show, paired with its selectable flag.

    Configured (allow-listed) models for every provider come first; known
    profiles that are not enabled anywhere follow so the interface can display
    them as unavailable instead of hiding them.
    """
    ordered: list[tuple[ModelProfile, bool]] = []
    seen: set[tuple[str, str]] = set()
    for provider in (*PROVIDER_ORDER, "mock"):
        for model_id in provider_model_ids(provider):
            profile = get_profile(model_id, provider)
            key = (profile.provider, profile.id)
            if key in seen:
                continue
            seen.add(key)
            ordered.append((profile, True))
    for model_id, profile in MODEL_PROFILES.items():
        key = (profile.provider, model_id)
        if key in seen:
            continue
        seen.add(key)
        ordered.append((profile, False))
    return ordered


def validate_model_for_audio(model_id: str, provider: str | None = None) -> ModelProfile:
    """Raise a clear error when a model cannot process audio on its provider."""
    from app.core.errors import ErrorCode, GeminiError

    resolved_provider = resolve_provider(model_id, provider)
    if provider and provider.strip().lower() != resolved_provider:
        raise GeminiError(
            f"Model '{model_id}' belongs to provider '{resolved_provider}', not '{provider}'.",
            code=ErrorCode.GEMINI_MODEL_UNSUPPORTED,
            http_status=422,
        )

    if model_id not in provider_model_ids(resolved_provider):
        env_name = allowed_models_env(resolved_provider)
        raise GeminiError(
            f"Model '{model_id}' is not offered by provider '{resolved_provider}'. "
            f"Pick a model from the provider's model list or add it to {env_name} in .env.",
            code=ErrorCode.GEMINI_MODEL_UNSUPPORTED,
            http_status=422,
        )

    profile = get_profile(model_id, resolved_provider)
    discovered = model_id in model_discovery.discovered_model_ids(resolved_provider)
    if not profile.capability_known and not discovered:
        raise GeminiError(
            f"Model '{model_id}' has unknown capabilities. Configure capability metadata before use.",
            code=ErrorCode.GEMINI_MODEL_UNSUPPORTED,
            http_status=422,
        )
    if not profile.supports_audio:
        raise GeminiError(
            "Audio input not supported by the selected model.",
            code=ErrorCode.GEMINI_AUDIO_UNSUPPORTED,
            http_status=422,
        )
    return profile


def require_provider_configured(provider: str) -> None:
    """Raise when the provider's key/endpoint is missing from the environment."""
    from app.core.errors import ErrorCode, GeminiError

    resolved = provider.strip().lower()
    if settings.provider_key_configured(resolved):
        return
    info = PROVIDER_INFO.get(resolved, {})
    key_env = info.get("api_key_env")
    base_env = info.get("base_url_env")
    if resolved == "openai-compatible":
        message = (
            "The OpenAI-compatible provider is not configured. Set "
            "OPENAI_COMPATIBLE_BASE_URL in .env (and OPENAI_COMPATIBLE_API_KEY "
            "if your endpoint needs one) and restart the backend."
        )
    else:
        env_name = key_env or f"{resolved.upper()}_API_KEY"
        message = (
            f"The {provider_label(resolved)} provider is not configured. Set {env_name} "
            "in .env and restart the backend."
        )
    raise GeminiError(
        message,
        code=ErrorCode.GEMINI_NOT_CONFIGURED,
        http_status=503,
        details={"provider": resolved, "key_env": key_env, "base_url_env": base_env},
    )


def default_model(provider: str | None = None) -> str:
    resolved = (provider or settings.ai_provider).strip().lower()
    configured_default = settings.provider_default_model(resolved)
    if configured_default:
        return configured_default
    available = provider_model_ids(resolved)
    return available[0] if available else ""


def default_provider() -> str:
    return settings.ai_provider
