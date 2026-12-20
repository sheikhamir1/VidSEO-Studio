"""Model capability registry.

Capabilities are declared explicitly. Unknown models are reported as unknown and
must be configured before use - the application never silently assumes support.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from app.core.config import settings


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

    def to_dict(self, *, is_default: bool = False, is_configured: bool = True) -> dict:
        payload = asdict(self)
        payload["is_default"] = is_default
        # ``is_configured`` = the model is enabled in GEMINI_ALLOWED_MODELS and
        # may therefore be selected for a new analysis.
        payload["is_configured"] = is_configured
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


def get_profile(model_id: str) -> ModelProfile:
    """Return a profile for a configured model id."""
    profile = MODEL_PROFILES.get(model_id)
    if profile is not None:
        return profile
    # Generic OpenAI-compatible provider: the user explicitly configured this
    # endpoint + model, which declares its audio/structured capabilities via
    # the OPENAI_COMPATIBLE_* dialect settings.
    if settings.ai_provider == "openai-compatible":
        structured_kind = settings.openai_compatible_structured_kind or "json_object"
        return ModelProfile(
            id=model_id,
            label=model_id,
            supports_audio=True,
            supports_structured_output=structured_kind != "none",
            capability_known=True,
            notes="User-configured OpenAI-compatible model (any base URL).",
            provider="openai-compatible",
            audio_input_kind=settings.openai_compatible_audio_input_kind or "input_audio",
            structured_output_kind=structured_kind,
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
        provider=settings.ai_provider,
    )


def available_models() -> list[ModelProfile]:
    """Models allowed by configuration, ordered with the default first."""
    return [get_profile(model_id) for model_id in configured_model_ids()]


def configured_model_ids() -> list[str]:
    configured = [model_id for model_id in settings.allowed_models if model_id]
    if configured:
        return configured
    return [settings.active_default_model] if settings.active_default_model else []


def all_models() -> list[tuple[ModelProfile, bool]]:
    """Every model the UI may show, paired with its selectable flag.

    Configured models come first (in configured order); known profiles that are
    not enabled follow so the interface can display them as unavailable instead
    of hiding them, which would look like the capability check is missing.
    """
    configured = configured_model_ids()
    ordered: list[tuple[ModelProfile, bool]] = [(profile, True) for profile in available_models()]
    for model_id, profile in MODEL_PROFILES.items():
        if model_id not in configured:
            ordered.append((profile, False))
    return ordered


def validate_model_for_audio(model_id: str) -> ModelProfile:
    """Raise a clear error when a model cannot process audio."""
    from app.core.errors import ErrorCode, GeminiError

    if model_id not in configured_model_ids():
        allowed_env = {
            "openai": "OPENAI_ALLOWED_MODELS",
            "openrouter": "OPENROUTER_ALLOWED_MODELS",
            "nvidia": "NVIDIA_ALLOWED_MODELS",
            "openai-compatible": "OPENAI_COMPATIBLE_ALLOWED_MODELS",
        }.get(settings.ai_provider, "GEMINI_ALLOWED_MODELS")
        raise GeminiError(
            f"Model '{model_id}' is not enabled for provider '{settings.ai_provider}'. "
            f"Add it to {allowed_env} in .env to use it.",
            code=ErrorCode.GEMINI_MODEL_UNSUPPORTED,
            http_status=422,
        )

    profile = get_profile(model_id)
    if not profile.capability_known:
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


def default_model() -> str:
    return settings.active_default_model
