"""Multi-provider AI: settings, registry, and the OpenAI-compatible client."""

from __future__ import annotations

import json
import shutil
import wave
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.errors import ErrorCode, GeminiError
from app.services.ai.client import UploadedFile, build_client
from app.services.ai.model_registry import get_profile, validate_model_for_audio
from app.services.ai.openai_client import OpenAICompatibleClient

SCHEMA = {
    "type": "object",
    "properties": {
        "topics": {"type": "array", "items": {"type": "object"}},
    },
}


def _ok_handler(captured: list[dict]):
    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": '{"topics": []}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 11,
                    "completion_tokens": 7,
                    "total_tokens": 18,
                },
            },
        )

    return handler


def _client(handler, provider: str = "openai") -> OpenAICompatibleClient:
    return OpenAICompatibleClient(
        provider_name=provider,
        api_key="test-key",
        base_url="https://example.test/v1",
        transport=httpx.MockTransport(handler),
    )


class TestProviderSettings:
    def test_validator_accepts_all_providers(self):
        for provider in ("gemini", "mock", "openai", "openrouter", "nvidia", "openai-compatible"):
            assert Settings(ai_provider=provider).ai_provider == provider

    def test_validator_rejects_unknown_provider(self):
        with pytest.raises(ValidationError):
            Settings(ai_provider="bogus")

    def test_active_provider_properties(self):
        s = Settings(
            ai_provider="openrouter",
            openrouter_api_key="rk-test",
            openrouter_model="openai/gpt-audio",
            openrouter_allowed_models="openai/gpt-audio, openai/gpt-audio-mini",
        )
        assert s.active_api_key == "rk-test"
        assert s.active_default_model == "openai/gpt-audio"
        assert s.allowed_models == ["openai/gpt-audio", "openai/gpt-audio-mini"]
        assert s.active_base_url.startswith("https://openrouter.ai")


class TestProviderRegistry:
    @pytest.mark.parametrize(
        ("model_id", "provider", "dialect"),
        [
            ("gpt-audio-1.5", "openai", "input_audio"),
            ("gpt-audio-mini", "openai", "input_audio"),
            ("openai/gpt-audio", "openrouter", "input_audio"),
            ("mistralai/voxtral-small-24b-2507", "openrouter", "input_audio"),
            (
                "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
                "nvidia",
                "audio_url",
            ),
            ("microsoft/phi-4-multimodal-instruct", "nvidia", "audio_url"),
        ],
    )
    def test_compat_profiles_declare_audio(self, model_id, provider, dialect):
        profile = get_profile(model_id)
        assert profile.capability_known is True
        assert profile.supports_audio is True
        assert profile.provider == provider
        assert profile.audio_input_kind == dialect

    def test_provider_allowlists_are_validated_per_provider(self, monkeypatch):
        monkeypatch.setattr(settings, "ai_provider", "openai")
        monkeypatch.setattr(settings, "openai_allowed_models", "gpt-audio-1.5,gpt-audio-mini")
        monkeypatch.setattr(settings, "gemini_allowed_models", "gemini-3.5-flash-lite")
        assert validate_model_for_audio("gpt-audio-1.5").supports_audio is True
        # A model from another configured provider stays usable (per-job provider choice).
        assert validate_model_for_audio("gemini-3.5-flash-lite").provider == "gemini"
        # A model not allow-listed by its own provider is rejected with that env var name.
        with pytest.raises(GeminiError) as excinfo:
            validate_model_for_audio("gpt-audio-9")  # unknown OpenAI model, not allow-listed
        assert excinfo.value.code == ErrorCode.GEMINI_MODEL_UNSUPPORTED
        assert "OPENAI_ALLOWED_MODELS" in str(excinfo.value)
        # Explicit mismatching provider is rejected.
        with pytest.raises(GeminiError) as mismatch:
            validate_model_for_audio("gpt-audio-1.5", provider="gemini")
        assert mismatch.value.code == ErrorCode.GEMINI_MODEL_UNSUPPORTED


class TestCompatClient:
    def test_missing_key_is_not_configured(self):
        with pytest.raises(GeminiError) as excinfo:
            OpenAICompatibleClient(
                provider_name="openrouter", api_key="", base_url="https://example.test/v1"
            )
        assert excinfo.value.code == ErrorCode.GEMINI_NOT_CONFIGURED

    async def test_openai_input_audio_and_strict_json_schema(self, tmp_path: Path):
        captured: list[dict] = []
        client = _client(_ok_handler(captured), provider="openai")
        audio = tmp_path / "chunk.mp3"
        audio.write_bytes(b"fake-mp3-bytes")
        uploaded = UploadedFile(
            name=audio.name, uri=str(audio), mime_type="audio/mpeg", local_path=audio
        )

        result = await client.generate_structured(
            model="gpt-audio-1.5",
            system_instruction="sys",
            user_prompt="user",
            schema=SCHEMA,
            audio_file=uploaded,
        )

        payload = captured[0]
        parts = payload["messages"][1]["content"]
        assert parts[0] == {"type": "text", "text": "user"}
        assert parts[1]["type"] == "input_audio"
        assert parts[1]["input_audio"]["format"] == "mp3"
        response_format = payload["response_format"]
        assert response_format["type"] == "json_schema"
        assert response_format["json_schema"]["strict"] is True
        assert response_format["json_schema"]["schema"]["additionalProperties"] is False
        assert result.payload == {"topics": []}
        assert result.usage.total_tokens == 18
        assert result.finish_reason == "stop"

    async def test_nvidia_uses_audio_url_data_uri(self, tmp_path: Path):
        captured: list[dict] = []
        client = _client(_ok_handler(captured), provider="nvidia")
        audio = tmp_path / "chunk.mp3"
        audio.write_bytes(b"fake-mp3-bytes")
        uploaded = UploadedFile(
            name=audio.name, uri=str(audio), mime_type="audio/mpeg", local_path=audio
        )

        await client.generate_structured(
            model="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            system_instruction="sys",
            user_prompt="user",
            schema=SCHEMA,
            audio_file=uploaded,
        )

        payload = captured[0]
        parts = payload["messages"][1]["content"]
        assert parts[1]["type"] == "audio_url"
        assert parts[1]["audio_url"]["url"].startswith("data:audio/mpeg;base64,")
        assert payload["response_format"] == {"type": "json_object"}

    async def test_text_only_request(self):
        captured: list[dict] = []
        client = _client(_ok_handler(captured), provider="openrouter")

        await client.generate_structured(
            model="openai/gpt-audio",
            system_instruction="sys",
            user_prompt="user",
            schema=SCHEMA,
        )

        payload = captured[0]
        assert payload["messages"][1]["content"] == "user"
        assert payload["response_format"] == {"type": "json_object"}

    async def test_429_maps_to_rate_limit_with_retry_after(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, headers={"Retry-After": "7"}, json={"error": "slow down"})

        client = _client(handler)
        with pytest.raises(GeminiError) as excinfo:
            await client.generate_structured(
                model="gpt-audio-1.5",
                system_instruction="sys",
                user_prompt="user",
                schema=SCHEMA,
            )
        assert excinfo.value.code == ErrorCode.GEMINI_RATE_LIMIT
        assert getattr(excinfo.value, "retry_after", None) == 7.0

    async def test_401_maps_to_auth_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"error": "bad key"})

        client = _client(handler)
        with pytest.raises(GeminiError) as excinfo:
            await client.generate_structured(
                model="gpt-audio-1.5",
                system_instruction="sys",
                user_prompt="user",
                schema=SCHEMA,
            )
        assert excinfo.value.code == ErrorCode.GEMINI_AUTH_ERROR


class TestBuildClient:
    def test_build_openai_client(self, monkeypatch):
        monkeypatch.setattr(settings, "openai_api_key", "sk-test")
        client = build_client("openai")
        assert isinstance(client, OpenAICompatibleClient)
        assert client.provider_name == "openai"

    def test_build_unknown_provider_raises(self):
        with pytest.raises(GeminiError) as excinfo:
            build_client("bogus")
        assert excinfo.value.code == ErrorCode.GEMINI_NOT_CONFIGURED


@pytest.mark.skipif(shutil.which(settings.ffmpeg_binary) is None, reason="ffmpeg not available")
class TestTranscode:
    async def test_flac_chunk_transcodes_to_mp3(self, tmp_path: Path):
        wav_path = tmp_path / "chunk.wav"
        with wave.open(str(wav_path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(b"\x00\x00" * 800)
        client = _client(_ok_handler([]))
        uploaded = await client.upload_file(wav_path)
        assert uploaded.local_path is not None
        assert uploaded.local_path.suffix == ".mp3"
        assert uploaded.local_path.exists() and uploaded.local_path.stat().st_size > 0
        generated = uploaded.local_path
        await client.delete_file(uploaded)
        assert not generated.exists()


class TestGenericCompatibleProvider:
    """AI_PROVIDER=openai-compatible: any base URL the user configures."""

    def test_settings_properties(self):
        s = Settings(
            ai_provider="openai-compatible",
            openai_compatible_api_key="",
            openai_compatible_base_url="http://localhost:1234/v1",
            openai_compatible_model="my/local-model",
        )
        assert s.active_default_model == "my/local-model"
        assert s.allowed_models == ["my/local-model"]
        assert s.active_base_url == "http://localhost:1234/v1"
        # No key needed for local servers; configured base URL counts.
        assert s.active_key_configured is True

    def test_known_model_id_under_openai_compatible_resolves_to_compatible(self, monkeypatch):
        monkeypatch.setattr(settings, "ai_provider", "openai-compatible")
        monkeypatch.setattr(settings, "openai_compatible_base_url", "http://localhost:1234/v1")
        monkeypatch.setattr(settings, "openai_compatible_allowed_models", "gpt-audio-1.5")
        profile = validate_model_for_audio("gpt-audio-1.5", provider="openai-compatible")
        assert profile.provider == "openai-compatible"
        assert profile.supports_audio is True

    def test_user_declared_model_validates_with_configured_dialect(self, monkeypatch):
        monkeypatch.setattr(settings, "ai_provider", "openai-compatible")
        monkeypatch.setattr(settings, "openai_compatible_allowed_models", "my/custom-model")
        monkeypatch.setattr(settings, "openai_compatible_audio_input_kind", "audio_url")
        monkeypatch.setattr(settings, "openai_compatible_structured_kind", "json_object")
        profile = validate_model_for_audio("my/custom-model")
        assert profile.provider == "openai-compatible"
        assert profile.supports_audio is True
        assert profile.audio_input_kind == "audio_url"

    def test_build_client_without_key_and_base_url(self, monkeypatch):
        monkeypatch.setattr(settings, "openai_compatible_api_key", "")
        monkeypatch.setattr(settings, "openai_compatible_base_url", "http://localhost:1234/v1")
        monkeypatch.setattr(settings, "openai_compatible_model", "my/local-model")
        client = build_client("openai-compatible")
        assert client.provider_name == "openai-compatible"

    def test_build_client_requires_base_url(self, monkeypatch):
        monkeypatch.setattr(settings, "openai_compatible_api_key", "")
        monkeypatch.setattr(settings, "openai_compatible_base_url", "")
        monkeypatch.setattr(settings, "openai_compatible_model", "my/local-model")
        with pytest.raises(GeminiError) as excinfo:
            build_client("openai-compatible")
        assert excinfo.value.code == ErrorCode.GEMINI_NOT_CONFIGURED

    def test_build_client_without_explicit_model_uses_discovered_model(self, monkeypatch):
        monkeypatch.setattr(settings, "openai_compatible_api_key", "")
        monkeypatch.setattr(settings, "openai_compatible_base_url", "http://localhost:1234/v1")
        monkeypatch.setattr(settings, "openai_compatible_model", "")
        # Only the base URL is required; the model is chosen per job from the
        # provider's live model list.
        client = build_client("openai-compatible")
        assert client.provider_name == "openai-compatible"

    async def test_no_authorization_header_without_key(self):
        seen_headers: list[httpx.Headers] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen_headers.append(request.headers)
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": '{"topics": []}'}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                },
            )

        client = OpenAICompatibleClient(
            provider_name="openai-compatible",
            api_key="",
            base_url="http://localhost:1234/v1",
            api_key_required=False,
            transport=httpx.MockTransport(handler),
        )
        await client.generate_structured(
            model="my/local-model",
            system_instruction="sys",
            user_prompt="user",
            schema=SCHEMA,
        )
        assert "authorization" not in seen_headers[0]
