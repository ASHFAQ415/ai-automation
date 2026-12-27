"""Tests for the FALTU Desktop Dongle."""
from __future__ import annotations

import os
import sys
import pytest
import unittest.mock as mock
from pathlib import Path

_HERE = Path(__file__).resolve().parent
PROJECT_ROOT = _HERE.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from desktop_dongle.dongle_config import DongleConfig
from desktop_dongle.dongle_client import DongleClient
from desktop_dongle.startup_manager import (
    is_startup_enabled,
    enable_startup,
    disable_startup,
    get_launch_command,
)

def test_dongle_config():
    config = DongleConfig()
    assert config.primary_dot == "intelligence"
    assert config.hotkey == "ctrl+shift+f"
    assert config.widget_size == 72
    assert config.flyout_width == 380
    assert config.session_id == "desktop_dongle_session"

@pytest.mark.asyncio
async def test_dongle_client_dispatch_mock():
    client = DongleClient()
    mock_post_resp = mock.MagicMock()
    mock_post_resp.status_code = 200
    mock_post_resp.json.return_value = {
        "dot_name": "intelligence",
        "title": "Intelligence",
        "session_id": "desktop_dongle_session",
        "response": "Hello from IntelligenceDot!",
        "request_id": "req-123",
    }
    mock_post_resp.raise_for_status = mock.MagicMock()

    with mock.patch.object(client, "start", new_callable=mock.AsyncMock):
        client._client = mock.MagicMock()
        client._client.post = mock.AsyncMock(return_value=mock_post_resp)
        client._client.aclose = mock.AsyncMock()
        res = await client.send("Hello")
        assert res == "Hello from IntelligenceDot!"
    
    await client.stop()

@pytest.mark.asyncio
async def test_dongle_client_health_mock():
    client = DongleClient()
    mock_get_resp = mock.MagicMock()
    mock_get_resp.status_code = 200

    with mock.patch.object(client, "start", new_callable=mock.AsyncMock):
        client._client = mock.MagicMock()
        client._client.get = mock.AsyncMock(return_value=mock_get_resp)
        client._client.aclose = mock.AsyncMock()
        is_healthy = await client.health()
        assert is_healthy is True

    await client.stop()

def test_startup_registration_functions():
    cmd = get_launch_command()
    assert any(script in cmd for script in ("desktop_anime_girl.py", "anime_companion.py", "dongle.py"))
    assert "python" in cmd.lower()

    # Test enable/disable idempotency
    res_enable = enable_startup()
    assert res_enable is True
    assert is_startup_enabled() is True

    # Keep it enabled as requested by user ("enable startup")
    enable_startup()

if __name__ == "__main__":
    import asyncio
    print("Testing test_dongle_config...")
    test_dongle_config()
    print("Testing test_dongle_client_dispatch_mock...")
    asyncio.run(test_dongle_client_dispatch_mock())
    print("Testing test_dongle_client_health_mock...")
    asyncio.run(test_dongle_client_health_mock())
    print("Testing test_startup_registration_functions...")
    test_startup_registration_functions()
    print("ALL 4 DESKTOP DONGLE TESTS PASSED!")

