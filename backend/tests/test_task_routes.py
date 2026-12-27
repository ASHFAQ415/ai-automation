"""Tests for Stage 9 — Task Runtime HTTP API Routes & Timeline.

Covers:
- Authentication requirement for all /api/tasks endpoints (401 on missing/bad key)
- 404 behavior on non-existent task IDs
- Pending approvals listing
- Operational metrics endpoint
- Chronological task event timeline and artifacts retrieval
"""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.services.agent_tasks.models import AgentArtifact, AgentTask, AgentTaskEvent
from main import app

TEST_API_KEY = "test-task-routes-secret-key"


@pytest.fixture(autouse=True)
def setup_auth(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "API_SECRET_KEY", TEST_API_KEY)


@pytest.mark.asyncio
async def test_task_events_route_requires_auth():
    """Unauthenticated requests must receive 401."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/tasks/task_123/events")
        assert res.status_code == 401

        res_bad = await client.get(
            "/api/tasks/task_123/events",
            headers={"X-Api-Key": "invalid-secret"},
        )
        assert res_bad.status_code == 401


@pytest.mark.asyncio
async def test_task_events_404_for_unknown_task():
    """Requesting events for an unknown task ID returns 404."""
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(
            "/api/tasks/nonexistent_task_id/events",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res.status_code == 404
        assert "not found" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_task_artifacts_404_for_unknown_task():
    """Requesting artifacts for an unknown task ID returns 404."""
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(
            "/api/tasks/nonexistent_task_id/artifacts",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res.status_code == 404


@pytest.mark.asyncio
async def test_metrics_endpoint_returns_expected_keys():
    """Metrics endpoint returns required operational indicators."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(
            "/api/tasks/metrics",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res.status_code == 200
        data = res.json()
        assert "success_rate" in data
        assert "first_pass_rate" in data
        assert "p50_ms" in data
        assert "p95_ms" in data
        assert "cost_per_task" in data


@pytest.mark.asyncio
async def test_pending_approvals_and_task_timeline():
    """Create tasks with events and artifacts and verify querying via API."""
    await init_db()

    # Seed test task in waiting_approval status with events and artifacts
    async with AsyncSessionLocal() as session:
        t = AgentTask(
            id="task_approval_test",
            project_id="proj_route_1",
            agent_id="build",
            objective="Deploy new version to production",
            status="waiting_approval",
            risk_class="high",
            idempotency_key="unique_key_approval_1",
        )
        session.add(t)
        await session.flush()

        e1 = AgentTaskEvent(
            task_id="task_approval_test",
            event_type="status_changed",
            payload={"from": "running", "to": "waiting_approval"},
        )
        session.add(e1)

        a1 = AgentArtifact(
            id="art_1",
            task_id="task_approval_test",
            artifact_type="release_manifest",
            file_ref="projects/release.zip",
            checksum_sha256="abc123sha",
        )
        session.add(a1)
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Check pending approvals
        res_pending = await client.get(
            "/api/tasks/pending-approval",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res_pending.status_code == 200
        pending_list = res_pending.json()
        assert any(item["task_id"] == "task_approval_test" for item in pending_list)

        # Check events
        res_events = await client.get(
            "/api/tasks/task_approval_test/events",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res_events.status_code == 200
        events_list = res_events.json()
        assert len(events_list) >= 1
        assert events_list[0]["event_type"] == "status_changed"

        # Check artifacts
        res_artifacts = await client.get(
            "/api/tasks/task_approval_test/artifacts",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res_artifacts.status_code == 200
        artifacts_list = res_artifacts.json()
        assert len(artifacts_list) == 1
        assert artifacts_list[0]["artifact_type"] == "release_manifest"
        assert artifacts_list[0]["checksum_sha256"] == "abc123sha"

