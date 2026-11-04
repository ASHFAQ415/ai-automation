import pytest
from httpx import ASGITransport, AsyncClient

from app.blocks import BlockRegistry, SideEffect
from app.config import settings
from app.routers import faltu
from main import app


@pytest.mark.asyncio
async def test_faltu_command_uses_persistent_agent_with_read_only_tools(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", True)
    captured = {}

    async def fake_run_react_agent(**kwargs):
        captured.update(kwargs)
        return "There are no pending approvals."

    monkeypatch.setattr(faltu, "run_react_agent", fake_run_react_agent)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/faltu/command",
            json={"command": "Check pending approvals"},
        )

    assert response.status_code == 200
    assert response.json()["executive_briefing"] == "There are no pending approvals."
    assert response.json()["agent"] == "FALTU"
    assert captured["session_id"] == "dashboard"
    assert captured["allowed_blocks"]
    assert all(
        BlockRegistry.get(block_id).side_effect == SideEffect.READ
        for block_id in captured["allowed_blocks"]
    )


@pytest.mark.asyncio
async def test_faltu_command_rejects_blank_input(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", True)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/faltu/command", json={"command": "   "})

    assert response.status_code == 422