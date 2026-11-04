"""Retry and timeout verification test suite (Phase 4 & Gate C).

Validates:
1. Timeout handling: Exceeding deadline marks record as timed_out and raises DotTimeoutError.
2. Transient retry success: 503 on attempt 1, success on attempt 2 -> completes and writes 1 retry.
3. Transient retry exhaustion: 503 on attempts 1 and 2 -> fails after 2 attempts and raises DotProviderError.
4. Non-transient failure: Validation errors fail immediately on attempt 1 without retry.
"""
import asyncio
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select

from app.database import AsyncSessionLocal, init_db
from app.models import DotExecution
from app.services.dot_errors import (
    DotProviderError,
    DotTimeoutError,
    DotValidationError,
)
from app.services.dot_service import run_dot


@pytest.mark.asyncio
async def test_dot_timeout_marks_state_and_raises():
    """Verify exceeding timeout raises DotTimeoutError and persists status='timed_out'."""
    await init_db()
    req_id = f"retry_to_{uuid.uuid4().hex[:8]}"

    async def _slow_dot(*args, **kwargs):
        await asyncio.sleep(0.5)
        return ("Slow Dot", "Should not reach here")

    with patch("app.services.dot_service.execute_dot", side_effect=_slow_dot):
        with pytest.raises(DotTimeoutError) as exc_info:
            await run_dot(
                name="lead",
                prompt="Take a long time",
                request_id=req_id,
                timeout_seconds=0.05,
            )

        assert "exceeded timeout" in str(exc_info.value).lower()
        assert exc_info.value.error_code == "TIMEOUT"

    async with AsyncSessionLocal() as db:
        query = select(DotExecution).where(DotExecution.request_id == req_id)
        record = (await db.execute(query)).scalar_one_or_none()
        assert record is not None
        assert record.status == "timed_out"
        assert record.error_code == "TIMEOUT"


@pytest.mark.asyncio
async def test_dot_transient_error_retries_and_succeeds():
    """Verify 503 transient error on attempt 1 triggers retry and succeeds on attempt 2."""
    await init_db()
    req_id = f"retry_succ_{uuid.uuid4().hex[:8]}"

    call_count = 0

    async def _failing_first(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise RuntimeError("503 Service Unavailable: upstream LLM overloaded")
        return ("Lead Specialist", "Success after retry")

    with patch("app.services.dot_service.execute_dot", side_effect=_failing_first):
        result = await run_dot(
            name="lead",
            prompt="Retry test prompt",
            request_id=req_id,
        )

        assert call_count == 2
        assert result.response == "Success after retry"

    async with AsyncSessionLocal() as db:
        query = select(DotExecution).where(DotExecution.request_id == req_id)
        record = (await db.execute(query)).scalar_one_or_none()
        assert record is not None
        assert record.status == "completed"
        assert record.error_code is None


@pytest.mark.asyncio
async def test_dot_transient_error_exhaustion_fails_after_two_attempts():
    """Verify consecutive transient errors exhaust retries after exactly 2 attempts."""
    await init_db()
    req_id = f"retry_fail_{uuid.uuid4().hex[:8]}"

    call_count = 0

    async def _always_fails(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        raise RuntimeError("503 Service Unavailable: persistent outage")

    with patch("app.services.dot_service.execute_dot", side_effect=_always_fails):
        with pytest.raises(DotProviderError) as exc_info:
            await run_dot(
                name="lead",
                prompt="Exhaustion test prompt",
                request_id=req_id,
            )

        assert call_count == 2
        assert exc_info.value.error_code == "PROVIDER_ERROR"

    async with AsyncSessionLocal() as db:
        query = select(DotExecution).where(DotExecution.request_id == req_id)
        record = (await db.execute(query)).scalar_one_or_none()
        assert record is not None
        assert record.status == "failed"
        assert record.error_code == "PROVIDER_ERROR"


@pytest.mark.asyncio
async def test_dot_validation_error_fails_immediately_without_retry():
    """Verify validation errors fail with zero retries on attempt 1."""
    req_id = f"retry_val_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        with pytest.raises(DotValidationError) as exc_info:
            await run_dot(
                name="lead",
                prompt="   ",  # Empty/whitespace prompt fails validation
                request_id=req_id,
            )

        assert exc_info.value.error_code == "VALIDATION_ERROR"
        # execute_dot must not be invoked at all
        assert mock_exec.call_count == 0

