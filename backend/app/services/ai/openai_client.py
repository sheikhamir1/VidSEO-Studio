"""OpenAI-compatible chat-completions client (OpenAI / OpenRouter / NVIDIA).

Implements the same ``GeminiClient`` protocol as the Gemini adapter, so the
Map/Reduce services, rate limiter, retry logic, and validation pipeline work
unchanged. Differences handled here:

- Audio is sent inline as base64 (these APIs have no Files-API equivalent).
  Chunks (FLAC by default) are transcoded to small MP3s with FFmpeg first:
  OpenAI accepts only wav/mp3 as ``input_audio``, and MP3 keeps hour-long
  chunks far smaller than lossless audio.
- Per-model dialect comes from the model registry (``audio_input_kind``):
  ``input_audio`` (OpenAI/OpenRouter) vs ``audio_url`` data-URL (NVIDIA).
- Structured output follows the registry too: strict ``json_schema`` where
  supported, otherwise ``json_object`` (app-side validation still applies).
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import httpx

from app.core.config import settings
from app.core.errors import ErrorCode, GeminiError
from app.core.logging import get_logger
from app.services.ai.client import StructuredResponse, UploadedFile, UsageMetadata
from app.services.ai.model_registry import get_profile

logger = get_logger(__name__)

_KEY_ENV = {
    "openai": "OPENAI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "nvidia": "NVIDIA_API_KEY",
    "openai-compatible": "OPENAI_COMPATIBLE_API_KEY",
}
_BASE_ENV = {
    "openai": "OPENAI_BASE_URL",
    "openrouter": "OPENROUTER_BASE_URL",
    "nvidia": "NVIDIA_BASE_URL",
    "openai-compatible": "OPENAI_COMPATIBLE_BASE_URL",
}
_DEFAULT_DIALECT = {
    "openai": "input_audio",
    "openrouter": "input_audio",
    "nvidia": "audio_url",
    "openai-compatible": "input_audio",
}
_DEFAULT_STRUCTURED = {
    "openai": "json_schema",
    "openrouter": "json_object",
    "nvidia": "json_object",
    "openai-compatible": "json_object",
}
_TMP_PREFIX = "yss-compat-"


def _strictify_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Make a plain schema strict: no extra properties, every property required."""

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            out = {key: walk(value) for key, value in node.items()}
            properties = out.get("properties")
            if isinstance(properties, dict) and properties:
                out["additionalProperties"] = False
                out["required"] = list(properties.keys())
            return out
        if isinstance(node, list):
            return [walk(item) for item in node]
        return node

    return walk(schema)


class OpenAICompatibleClient:
    """Chat-completions adapter for any OpenAI-compatible endpoint."""

    def __init__(
        self,
        *,
        provider_name: str,
        api_key: str,
        base_url: str,
        timeout_seconds: float = 600.0,
        max_audio_mb: float = 25.0,
        http_referer: str = "",
        transport: httpx.AsyncBaseTransport | None = None,
        api_key_required: bool = True,
    ) -> None:
        self._provider = provider_name.lower()
        self._api_key = api_key
        if api_key_required and not self._api_key:
            env_name = _KEY_ENV.get(self._provider, "AI provider API key")
            raise GeminiError(
                f"{self._provider} API key is not configured. Set {env_name} in your .env file.",
                code=ErrorCode.GEMINI_NOT_CONFIGURED,
                http_status=503,
            )
        if not base_url:
            env_name = _BASE_ENV.get(self._provider, "AI provider base URL")
            raise GeminiError(
                f"{self._provider} base URL is not configured. Set {env_name} in your .env file.",
                code=ErrorCode.GEMINI_NOT_CONFIGURED,
                http_status=503,
            )
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._max_audio_bytes = max_audio_mb * 1024 * 1024
        self._http_referer = http_referer
        self._transport = transport

    @property
    def provider_name(self) -> str:
        return self._provider

    async def upload_file(self, path: Path, *, mime_type: str | None = None) -> UploadedFile:
        """Prepare the chunk for inline sending: transcode to MP3 when needed."""
        try:
            mp3_path = await asyncio.to_thread(self._transcode_to_mp3, path)
        except GeminiError:
            raise
        except Exception as exc:
            raise GeminiError(
                "The audio chunk could not be prepared for the AI provider.",
                details=str(exc)[:500],
                code=ErrorCode.GEMINI_FILE_UPLOAD_ERROR,
                http_status=502,
            ) from exc
        return UploadedFile(
            name=mp3_path.name,
            uri=str(mp3_path),
            mime_type="audio/mpeg",
            local_path=mp3_path,
        )

    async def wait_until_ready(self, file: UploadedFile) -> UploadedFile:
        return file

    async def delete_file(self, file: UploadedFile) -> None:
        # Only our own transcoded temp files are removed - never original chunks.
        path = file.local_path
        if path is not None and path.name.startswith(_TMP_PREFIX):
            path.unlink(missing_ok=True)

    async def generate_structured(
        self,
        *,
        model: str,
        system_instruction: str,
        user_prompt: str,
        schema: dict[str, Any],
        audio_file: UploadedFile | None = None,
        thinking_level: str | None = None,
    ) -> StructuredResponse:
        profile = get_profile(model, self._provider)
        dialect = (
            profile.audio_input_kind
            if profile.capability_known
            else _DEFAULT_DIALECT.get(self._provider, "input_audio")
        )
        structured_kind = (
            profile.structured_output_kind
            if profile.capability_known
            else _DEFAULT_STRUCTURED.get(self._provider, "json_object")
        )
        if structured_kind not in ("json_schema", "json_object", "none"):
            structured_kind = "json_object"
        if thinking_level:
            logger.debug("thinking_level=%s ignored by %s provider", thinking_level, self._provider)

        user_content: str | list[dict[str, Any]] = user_prompt
        if audio_file is not None:
            audio_path = audio_file.local_path or Path(audio_file.uri)
            encoded = await self._encode_audio(audio_path)
            text_part = {"type": "text", "text": user_prompt}
            if dialect == "audio_url":
                audio_part = {
                    "type": "audio_url",
                    "audio_url": {"url": f"data:audio/mpeg;base64,{encoded}"},
                }
            else:
                audio_part = {
                    "type": "input_audio",
                    "input_audio": {"data": encoded, "format": "mp3"},
                }
            user_content = [text_part, audio_part]

        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_content},
            ],
        }
        if structured_kind == "json_schema":
            schema_name = "map_response" if "topics" in schema.get("properties", {}) else "seo_response"
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": schema_name, "strict": True, "schema": _strictify_schema(schema)},
            }
        elif structured_kind == "json_object":
            payload["response_format"] = {"type": "json_object"}

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if self._provider == "openrouter":
            headers["X-Title"] = "YouTube SEO Studio"
            if self._http_referer:
                headers["HTTP-Referer"] = self._http_referer

        async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
            response = await client.post(
                f"{self._base_url}/chat/completions", json=payload, headers=headers
            )
        self._raise_for_status(response)
        return self._parse_response(response)

    # ---------------------------------------------------------------- internals
    def _transcode_to_mp3(self, path: Path) -> Path:
        if path.suffix.lower() == ".mp3":
            return path
        with tempfile.NamedTemporaryFile(
            prefix=_TMP_PREFIX, suffix=".mp3", delete=False
        ) as handle:
            out_path = Path(handle.name)
        command = [
            settings.ffmpeg_binary,
            "-y",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "64k",
            str(out_path),
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1800, check=False)
        except FileNotFoundError as exc:
            raise GeminiError(
                "FFmpeg is not available to prepare audio for the AI provider.",
                details=f"{settings.ffmpeg_binary}: {exc}",
                code=ErrorCode.GEMINI_FILE_UPLOAD_ERROR,
                http_status=502,
            ) from exc
        if result.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
            raise GeminiError(
                "FFmpeg could not transcode the audio chunk to MP3.",
                details=(result.stderr or "")[-800:],
                code=ErrorCode.GEMINI_FILE_UPLOAD_ERROR,
                http_status=502,
            )
        return out_path

    async def _encode_audio(self, path: Path) -> str:
        size = path.stat().st_size
        if size > self._max_audio_bytes:
            raise GeminiError(
                f"Audio chunk is too large for the {self._provider} provider "
                f"({size / 1024 / 1024:.1f} MB > limit {self._max_audio_bytes / 1024 / 1024:.0f} MB). "
                "Reduce CHUNK_DURATION_SECONDS (e.g. 600) for OpenAI-compatible providers and retry.",
                code=ErrorCode.GEMINI_REQUEST_INVALID,
                http_status=400,
            )
        raw = await asyncio.to_thread(path.read_bytes)
        return base64.b64encode(raw).decode("ascii")

    def _raise_for_status(self, response: httpx.Response) -> None:
        status = response.status_code
        if status < 400:
            return
        body = response.text[:800]
        if status in (401, 403):
            code = ErrorCode.GEMINI_AUTH_ERROR
        elif status == 404:
            code = ErrorCode.GEMINI_MODEL_UNSUPPORTED
        elif status == 429:
            code = ErrorCode.GEMINI_RATE_LIMIT
        elif status == 400:
            code = ErrorCode.GEMINI_REQUEST_INVALID
        else:
            code = ErrorCode.GEMINI_TRANSIENT_ERROR
        error = GeminiError(
            f"{self._provider} API error ({status}).",
            details=body,
            code=code,
            http_status=status,
        )
        retry_after = response.headers.get("retry-after") or response.headers.get("Retry-After")
        if retry_after:
            with contextlib.suppress(ValueError):
                error.retry_after = float(retry_after)  # type: ignore[attr-defined]
        raise error

    def _parse_response(self, response: httpx.Response) -> StructuredResponse:
        try:
            body = response.json()
        except ValueError as exc:
            raise GeminiError(
                f"{self._provider} did not return valid JSON.",
                code=ErrorCode.GEMINI_SCHEMA_ERROR,
            ) from exc
        choices = body.get("choices") or []
        if not choices:
            raise GeminiError(
                f"{self._provider} returned no choices.",
                code=ErrorCode.GEMINI_SCHEMA_ERROR,
                details=str(body)[:800],
            )
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            text = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        elif isinstance(content, str):
            text = content
        else:
            text = ""
        if not text.strip():
            raise GeminiError(
                f"{self._provider} returned an empty response.",
                code=ErrorCode.GEMINI_SCHEMA_ERROR,
            )
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.split("\n", 1)[-1] if "\n" in cleaned else cleaned
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise GeminiError(
                f"{self._provider} did not return valid JSON content.",
                details=cleaned[:800],
                code=ErrorCode.GEMINI_SCHEMA_ERROR,
            ) from exc
        if not isinstance(payload, dict):
            raise GeminiError(
                f"{self._provider} returned JSON that is not an object.",
                code=ErrorCode.GEMINI_SCHEMA_ERROR,
                details=cleaned[:800],
            )
        usage_raw = body.get("usage") or {}
        reasoning = (usage_raw.get("completion_tokens_details") or {}).get("reasoning_tokens")
        usage = UsageMetadata(
            input_tokens=usage_raw.get("prompt_tokens"),
            output_tokens=usage_raw.get("completion_tokens"),
            total_tokens=usage_raw.get("total_tokens"),
            thinking_tokens=reasoning,
        )
        return StructuredResponse(
            payload=payload,
            usage=usage,
            raw_text=text,
            finish_reason=choices[0].get("finish_reason"),
        )
