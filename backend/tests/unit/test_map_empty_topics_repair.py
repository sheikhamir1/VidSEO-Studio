"""Regression: a schema-valid but empty Map response must get one bounded repair."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from app.core.errors import ErrorCode, GeminiError
from app.services.ai.client import StructuredResponse, UploadedFile, UsageMetadata
from app.services.ai.map_service import GeminiMapService
from app.services.ai.rate_limiter import GeminiRateLimiter
from tests.fakes import (
    FakeAIRequestRepo,
    FakeChunk,
    FakeChunkRepo,
    FakeClock,
    FakeEventRepo,
    FakeHistory,
)

VALID_TOPIC = {
    "topic": "Opening overview",
    "summary": "The speaker introduces the subject and its scope.",
    "start_seconds": 0.0,
    "end_seconds": 120.0,
}


class ScriptedMapClient:
    """Returns scripted MAP payloads in order and records the prompts sent."""

    def __init__(self, payloads: list[dict]) -> None:
        self.payloads = payloads
        self.prompts: list[str] = []
        self.calls = 0

    @property
    def provider_name(self) -> str:
        return "scripted"

    async def upload_file(self, path: Path, *, mime_type: str | None = None) -> UploadedFile:
        return UploadedFile(
            name="files/test",
            uri="https://test.invalid/file",
            mime_type=mime_type or "audio/flac",
            state="ACTIVE",
        )

    async def wait_until_ready(self, file: UploadedFile) -> UploadedFile:
        return file

    async def generate_structured(self, **kwargs) -> StructuredResponse:
        self.prompts.append(kwargs["user_prompt"])
        index = min(self.calls, len(self.payloads) - 1)
        self.calls += 1
        return StructuredResponse(
            payload=self.payloads[index],
            usage=UsageMetadata(input_tokens=100, output_tokens=50, total_tokens=150),
            raw_text="[test]",
            finish_reason="STOP",
        )

    async def delete_file(self, file: UploadedFile) -> None:
        return None


@pytest.fixture
def audio_chunk(tmp_path: Path) -> FakeChunk:
    path = tmp_path / "chunk-00000.flac"
    path.write_bytes(b"audio-bytes")
    return FakeChunk(chunk_index=0, start=0.0, end=3600.0, path=str(path))


@pytest.fixture
def runtime() -> GeminiRateLimiter:
    clock = FakeClock()
    history = FakeHistory()
    return GeminiRateLimiter(
        history=history,
        clock=clock,
        min_interval_seconds=0.0,
        rpm_limit=1000,
        tpm_limit=1_000_000,
        rpd_limit=1000,
    )


def _service(client, runtime, chunk_repo, event_repo, ai_repo) -> GeminiMapService:
    return GeminiMapService(
        client=client,
        limiter=runtime,
        ai_repo=ai_repo,
        chunk_repo=chunk_repo,
        event_repo=event_repo,
        model="gemini-3.5-flash",
    )


async def test_empty_map_response_is_retried_with_repair_instruction(audio_chunk, runtime):
    client = ScriptedMapClient([{"topics": []}, {"topics": [VALID_TOPIC]}])
    chunk_repo = FakeChunkRepo(audio_chunk)
    event_repo = FakeEventRepo()
    ai_repo = FakeAIRequestRepo()
    service = _service(client, runtime, chunk_repo, event_repo, ai_repo)

    result = await service.analyze_chunk(job_id=uuid.uuid4(), chunk=audio_chunk)

    assert len(client.prompts) == 2
    assert "REPAIR NOTICE" not in client.prompts[0]
    assert "REPAIR NOTICE" in client.prompts[1]
    assert result["topics"]
    assert chunk_repo.marked["completed"]["relative_result"]["topics"]


async def test_repeated_empty_map_response_fails_after_one_repair(audio_chunk, runtime):
    client = ScriptedMapClient([{"topics": []}, {"topics": []}, {"topics": [VALID_TOPIC]}])
    chunk_repo = FakeChunkRepo(audio_chunk)
    event_repo = FakeEventRepo()
    ai_repo = FakeAIRequestRepo()
    service = _service(client, runtime, chunk_repo, event_repo, ai_repo)

    with pytest.raises(GeminiError) as excinfo:
        await service.analyze_chunk(job_id=uuid.uuid4(), chunk=audio_chunk)

    assert len(client.prompts) == 2
    assert "REPAIR NOTICE" in client.prompts[1]
    assert excinfo.value.code == ErrorCode.AI_REQUEST_INVALID
    assert "no topics" in str(excinfo.value.details.get("message", "")).lower()
    assert "completed" not in chunk_repo.marked
