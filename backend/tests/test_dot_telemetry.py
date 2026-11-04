"""Telemetry verification test suite (Phase 3 & Gate B)."""
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import DotExecution
from app.services.dot_errors import DotProviderError
from app.services.dot_service import run_dot
from main import app


@pytest.mark.asyncio
async def test_successful_dispatch_writes_telemetry_row():
    """Verify one successful execution writes one row to dot_executions."""
    await init_db()
    req_id = f"tele_succ_{uuid.uuid4().hex[:8]}"
    sess_id = f"tele_sess_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Lead Specialist", "Found 5 leads")

        result = await run_dot(
            name="lead",
            prompt="Scan leads",
            session_id=sess_id,
            request_id=req_id,
        )
        assert result.response == "Found 5 leads"

    async with AsyncSessionLocal() as db:
        query = select(DotExecution).where(DotExecution.request_id == req_id)
        res = await db.execute(query)
        record = res.scalar_one_or_none()

        assert record is not None
        assert record.request_id == req_id
        assert record.session_id == sess_id
        assert record.dot_name == "lead"
        assert record.status == "completed"
        assert record.error_code is None
        assert record.latency_ms >= 0.0


@pytest.mark.asyncio
async def test_failed_dispatch_writes_telemetry_row_with_status_failed_and_error_code():
    """Verify one failed execution writes one row with status=failed and error_code."""
    await init_db()
    req_id = f"tele_fail_{uuid.uuid4().hex[:8]}"
    sess_id = f"tele_sess_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service.execute_dot", side_effect=RuntimeError("GPU Ollama unreachable")):
        with pytest.raises(DotProviderError):
            await run_dot(
                name="lead",
                prompt="Trigger failure",
                session_id=sess_id,
                request_id=req_id,
            )

    async with AsyncSessionLocal() as db:
        query = select(DotExecution).where(DotExecution.request_id == req_id)
        res = await db.execute(query)
        record = res.scalar_one_or_none()

        assert record is not None
        assert record.request_id == req_id
        assert record.dot_name == "lead"
        assert record.status == "failed"
        assert record.error_code == "PROVIDER_ERROR"
        assert record.latency_ms >= 0.0


@pytest.mark.asyncio
async def test_telemetry_write_failure_does_not_fail_dispatch():
    """Verify a failure in the telemetry persistence layer does not cause dispatch to fail."""
    await init_db()
    req_id = f"tele_db_fail_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service._record_telemetry", side_effect=RuntimeError("SQLite disk I/O lock")):
        with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = ("Lead Specialist", "Dispatch succeeds despite tele error")

            # Must NOT raise exception
            result = await run_dot(
                name="lead",
                prompt="Proceed cleanly",
                request_id=req_id,
            )
            assert result.response == "Dispatch succeeds despite tele error"


@pytest.mark.asyncio
async def test_aggregates_endpoint_returns_correct_values_against_seeded_rows(monkeypatch):
    """Verify GET /api/observability/dots returns count, error_rate, p50_ms, and p95_ms against seeded rows."""
    await init_db()
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "API_SECRET_KEY", "telemetry-test-secret")

    seeded_dot = f"web_design_{uuid.uuid4().hex[:6]}"
    seeded_latencies = [100.0, 200.0, 300.0, 400.0, 500.0]  # median p50 = 300.0

    async with AsyncSessionLocal() as db:
        for i, lat in enumerate(seeded_latencies):
            is_fail = (i == 0)  # 1 failure out of 5 -> error_rate = 0.20
            record = DotExecution(
                request_id=f"seed_req_{seeded_dot}_{i}",
                session_id="seed_session",
                dot_name=seeded_dot,
                provider="ollama",
                model="qwen3:4b",
                status="failed" if is_fail else "completed",
                error_code="PROVIDER_ERROR" if is_fail else None,
                latency_ms=lat,
            )
            db.add(record)
        await db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Unauthenticated request -> 401
        unauth = await client.get("/api/observability/dots")
        assert unauth.status_code == 401

        # 2. Authenticated request -> 200
        resp = await client.get(
            "/api/observability/dots?window=24h",
            headers={"X-Api-Key": "telemetry-test-secret"},
        )
        assert resp.status_code == 200
        data = resp.json()

        assert "dots" in data
        assert seeded_dot in data["dots"]
        dot_stat = data["dots"][seeded_dot]

        assert dot_stat["count"] == 5
        assert dot_stat["failed_count"] == 1
        assert dot_stat["error_rate"] == 0.2
        assert dot_stat["p50_ms"] == 300.0
        assert dot_stat["p95_ms"] == 480.0
