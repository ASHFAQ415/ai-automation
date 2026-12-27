"""Route contract and acceptance tests for canonical dot API endpoints (Phase 2 & Gate A)."""
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.services.dots_engine import DOTS
from main import app


@pytest.fixture(autouse=True)
def setup_auth_environment(monkeypatch):
    """Ensure authentic API key validation during route tests."""
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "API_SECRET_KEY", "phase2-test-secret-key")


@pytest.mark.asyncio
async def test_unauthenticated_post_returns_401():
    """Missing or invalid credential on POST /api/dots/dispatch returns 401."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. No auth header
        no_auth = await client.post(
            "/api/dots/dispatch",
            json={"dot_name": "lead", "user_message": "Find leads"},
        )
        assert no_auth.status_code == 401

        # 2. Invalid auth header
        bad_auth = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "wrong-key"},
            json={"dot_name": "lead", "user_message": "Find leads"},
        )
        assert bad_auth.status_code == 401


@pytest.mark.asyncio
async def test_flag_off_returns_503_execution_disabled(monkeypatch):
    """When DOTS_EXECUTION_ENABLED is False (default), execution routes return 503 EXECUTION_DISABLED."""
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", False)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "phase2-test-secret-key"},
            json={"dot_name": "lead", "user_message": "Find leads"},
        )
        assert resp.status_code == 503
        data = resp.json()
        assert "EXECUTION_DISABLED" in str(data.get("detail", ""))


@pytest.mark.asyncio
async def test_unknown_name_returns_404_dot_not_found(monkeypatch):
    """Valid auth and enabled flag with unknown dot name returns 404."""
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "phase2-test-secret-key"},
            json={"dot_name": "non_existent_dot", "user_message": "Find leads"},
        )
        assert resp.status_code == 404
        assert "Unknown dot 'non_existent_dot'" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_body_returns_422_validation_error(monkeypatch):
    """Missing or invalid schema fields return 422 Unprocessable Entity."""
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Empty json
        empty_body = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "phase2-test-secret-key"},
            json={},
        )
        assert empty_body.status_code == 422

        # Empty string message
        empty_msg = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "phase2-test-secret-key"},
            json={"dot_name": "lead", "user_message": ""},
        )
        assert empty_msg.status_code == 422


@pytest.mark.asyncio
async def test_valid_dispatch_returns_200_with_request_id(monkeypatch):
    """Valid authenticated dispatch with flag enabled returns 200 with request_id."""
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("app.routers.dots.run_dot", new_callable=AsyncMock) as mock_run:
            from app.services.dot_service import DotResult
            mock_run.return_value = DotResult(
                title="Lead Specialist",
                response="Discovered 3 enterprise leads",
                request_id="req_phase2_abc",
                session_id="test_sess_1",
                dot_name="lead",
            )

            resp = await client.post(
                "/api/dots/dispatch",
                headers={"X-Api-Key": "phase2-test-secret-key"},
                json={
                    "dot_name": "lead",
                    "user_message": "Find enterprise leads",
                    "session_id": "test_sess_1",
                },
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["dot_name"] == "lead"
            assert data["title"] == "Lead Specialist"
            assert data["response"] == "Discovered 3 enterprise leads"
            assert data["request_id"] == "req_phase2_abc"


@pytest.mark.asyncio
async def test_get_dots_returns_count_equal_to_registry_length():
    """GET /api/dots requires auth and returns count equal to registered dots (31)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Unauthenticated GET returns 401
        unauth = await client.get("/api/dots")
        assert unauth.status_code == 401

        # Authenticated GET returns full registry count
        resp = await client.get(
            "/api/dots",
            headers={"X-Api-Key": "phase2-test-secret-key"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == len(DOTS)
        assert len(data["dots"]) == len(DOTS)
        assert data["count"] == 35


@pytest.mark.asyncio
async def test_chat_with_dot_endpoint(monkeypatch):
    """POST /api/dots/{dot_name}/chat sends direct conversational message to named dot."""
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("app.routers.dots.run_dot", new_callable=AsyncMock) as mock_run:
            from app.services.dot_service import DotResult
            mock_run.return_value = DotResult(
                title="OpenCode Architect",
                response="Refactored module cleanly",
                request_id="req_chat_xyz",
                session_id="session_chat",
                dot_name="opencode",
            )

            resp = await client.post(
                "/api/dots/opencode/chat",
                headers={"X-Api-Key": "phase2-test-secret-key"},
                json={"message": "Refactor module", "session_id": "session_chat"},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["dot_name"] == "opencode"
            assert data["request_id"] == "req_chat_xyz"

