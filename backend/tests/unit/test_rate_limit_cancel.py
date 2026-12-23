"""Rate limiter pacing wait must be interruptible by cancellation.

Uses the real clock (not FakeClock) because the pacing wait must yield to the
event loop for the cancel to be observed; FakeClock.sleep does not yield.
"""

from __future__ import annotations

import asyncio

import pytest

from app.core.errors import ErrorCode, GeminiError
from app.services.ai.rate_limiter import GeminiRateLimiter
from tests.fakes import FakeHistory


async def test_acquire_pacing_wait_aborts():
    clock = __import__("app.core.timeutils", fromlist=["SystemClock"]).SystemClock()
    limiter = GeminiRateLimiter(
        history=FakeHistory(),
        clock=clock,
        min_interval_seconds=30.0,
        rpm_limit=1000,
        tpm_limit=1_000_000,
        rpd_limit=1000,
    )
    await limiter.acquire(estimated_tokens=1000)  # recent start
    limiter.release()

    state = {"canceled": False}

    async def _flip():
        await asyncio.sleep(0.5)
        state["canceled"] = True

    task = asyncio.create_task(_flip())
    try:
        with pytest.raises(GeminiError) as excinfo:
            await limiter.acquire(estimated_tokens=1000, should_abort=lambda: state["canceled"])
        assert excinfo.value.code == ErrorCode.JOB_CANCELED
    finally:
        task.cancel()
