"""Observability contract tests for /api/observability/dots.

Contract Mandates (Phase 8A / Task 1):
1. count matches total_executions at the top level
2. Returns count == total_executions == 0 on an empty database
3. Returns count == total_executions == 3 after two completed and one failed dispatch
4. Each entry in dots dictionary contains count, error_rate, p50_ms, p95_ms
"""
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import DotExecution
from app.services.dot_errors import DotProviderError
from app.services.dot_service import run_dot
from app.services.observability import metrics
from main import app


@pytest.mark.asyncio
async def test_observability_dots_contract_empty_and_dispatches():
    await init_db()

    # Clear table and in-memory metrics for clean baseline
    async with AsyncSessionLocal() as db:
        await db.execute(delete(DotExecution))
        await db.commit()
    metrics.reset()

    transport = ASGITransport(app=app)
    headers = {"X-Api-Key": settings.API_SECRET_KEY}

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Empty database: count == total_executions == 0
        resp = await client.get("/api/observability/dots", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 0
        assert data["total_executions"] == 0
        assert data["dots"] == {}

        # 2. Record 3 dispatches: 2 completed, 1 failed
        with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
            # Dispatch 1: completed
            mock_exec.return_value = ("Lead Dot", "Success 1")
            await run_dot(
                name="lead",
                prompt="test prompt 1",
                session_id=f"sess_{uuid.uuid4().hex[:8]}",
                request_id=f"req_{uuid.uuid4().hex[:8]}",
            )

            # Dispatch 2: completed
            mock_exec.return_value = ("Lead Dot", "Success 2")
            await run_dot(
                name="lead",
                prompt="test prompt 2",
                session_id=f"sess_{uuid.uuid4().hex[:8]}",
                request_id=f"req_{uuid.uuid4().hex[:8]}",
            )

            # Dispatch 3: failed
            mock_exec.side_effect = DotProviderError("Provider upstream down")
            with pytest.raises(DotProviderError):
                await run_dot(
                    name="lead",
                    prompt="test prompt 3",
                    session_id=f"sess_{uuid.uuid4().hex[:8]}",
                    request_id=f"req_{uuid.uuid4().hex[:8]}",
                )

        # 3. Verify observability endpoint reflects 3 executions
        resp = await client.get("/api/observability/dots", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 3
        assert data["total_executions"] == 3
        assert data["count"] == data["total_executions"]

        # 4. Each entry in dots has count, error_rate, p50_ms, p95_ms
        assert "lead" in data["dots"]
        lead_summary = data["dots"]["lead"]
        assert lead_summary["count"] == 3
        assert lead_summary["failed_count"] == 1
        assert lead_summary["error_rate"] == round(1 / 3, 4)
        assert "p50_ms" in lead_summary
        assert "p95_ms" in lead_summary
