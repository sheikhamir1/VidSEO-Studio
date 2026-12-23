"""Cancellation must interrupt in-flight inference (including backoff sleeps)."""

from __future__ import annotations

import asyncio
import uuid

import pytest

from app.core.enums import AIRequestPhase
from app.core.errors import ErrorCode, GeminiError
from app.services.ai.client import StructuredResponse, UsageMetadata
from app.services.ai.inference import run_inference
from app.services.ai.rate_limiter import GeminiRateLimiter
from tests.fakes import FakeAIRequestRepo, FakeClock, FakeHistory


class FlakyClient:
    """Always raises a transient error, so the retry/backoff path runs."""

    provider_name = "flaky"

    async def generate_structured(self, **kwargs):
        raise ConnectionError("boom")

    async def upload_file(self, *a, **k):
        raise AssertionError("not used")

    async def wait_until_ready(self, f):
        return f

    async def delete_file(self, f):
        return None


class CancelAfterFirstCall:
    """Abort flips to True shortly after the first attempt starts."""

    def __init__(self) -> None:
        self.canceled = False
        self._task: asyncio.Task | None = None

    def start_watcher(self, delay: float = 0.05) -> None:
        async def _watcher():
            await asyncio.sleep(delay)
            self.canceled = True

        self._task = asyncio.create_task(_watcher())

    def __call__(self) -> bool:
        return self.canceled


def make_limiter() -> GeminiRateLimiter:
    return GeminiRateLimiter(
        history=FakeHistory(),
        clock=FakeClock(),
        min_interval_seconds=0.0,
        rpm_limit=1000,
        tpm_limit=1_000_000,
        rpd_limit=1000,
    )


async def test_cancel_during_backoff_aborts_inference():
    """A cancel during a long backoff must abort instead of retrying."""
    limiter = make_limiter()
    probe = CancelAfterFirstCall()
    probe.start_watcher(delay=0.05)

    with pytest.raises(GeminiError) as excinfo:
        await run_inference(
            call=lambda _: (_ for _ in ()).throw(ConnectionError("boom")),
            phase=AIRequestPhase.MAP.value,
            model="m",
            estimated_input_tokens=100,
            job_id=uuid.uuid4(),
            ai_repo=FakeAIRequestRepo(),
            limiter=limiter,
            max_retries=8,
            backoff_base_seconds=30.0,  # long backoff that must be interruptible
            should_abort=probe,
        )

    assert excinfo.value.code == ErrorCode.JOB_CANCELED
    if probe._task:
        probe._task.cancel()


async def test_cancel_before_first_attempt_aborts_immediately():
    limiter = make_limiter()
    probe = CancelAfterFirstCall()
    probe.canceled = True

    with pytest.raises(GeminiError) as excinfo:
        await run_inference(
            call=lambda _: StructuredResponse(
                payload={"ok": True}, usage=UsageMetadata(1, 1, 2), raw_text="", finish_reason="STOP"
            ),
            phase=AIRequestPhase.MAP.value,
            model="m",
            estimated_input_tokens=100,
            job_id=uuid.uuid4(),
            ai_repo=FakeAIRequestRepo(),
            limiter=limiter,
            max_retries=8,
            should_abort=probe,
        )

    assert excinfo.value.code == ErrorCode.JOB_CANCELED
