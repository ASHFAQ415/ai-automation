"""FALTU Desktop Dongle — Main Entrypoint.

Starts the floating Mini Robot companion widget on desktop screen edge.
Handles background backend polling gracefully without error popups.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import threading
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from dongle_config import CONFIG
from dongle_client import DongleClient
from dongle_tray import DongleTray
from desktop_anime_girl import DesktopAnimeGirlUI as MiniRobotUI, enforce_single_instance
from news_service import format_daily_briefing

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("dongle.robot")

_client: DongleClient | None = None
_ui: MiniRobotUI | None = None
_tray: DongleTray | None = None
_loop: asyncio.AbstractEventLoop | None = None

async def _handle_message(text: str) -> str:
    global _client
    if text.lower() in ("/news", "news", "updates", "briefing"):
        return format_daily_briefing()

    if _client is None:
        return "❌ Backend client not ready."
    
    # Try reaching the backend
    try:
        if text.lower().startswith("/swarm "):
            task = text[7:].strip()
            return await _client.swarm(task)
        return await _client.send(text)
    except Exception as exc:
        return f"⚡ Backend offline or starting up ({exc}). You can still ask for daily news via 'news'."

async def _background_health_poller() -> None:
    """Quietly poll backend health in background and update the status dot without popping errors."""
    global _client, _ui
    _client = DongleClient()
    await _client.start()
    while True:
        try:
            ok = await _client.health()
            if _ui:
                _ui.set_status("Online" if ok else "Local mode", ok=ok)
        except Exception:
            if _ui:
                _ui.set_status("Local mode", ok=False)
        await asyncio.sleep(10)

def _run_loop(loop: asyncio.AbstractEventLoop) -> None:
    asyncio.set_event_loop(loop)
    loop.run_forever()

def _register_hotkey() -> None:
    try:
        import keyboard
        keyboard.add_hotkey(CONFIG.hotkey, lambda: _ui.toggle_flyout() if _ui else None)
        logger.info("Global hotkey registered: %s", CONFIG.hotkey)
    except Exception as exc:
        logger.warning("Could not register hotkey: %s", exc)

def main() -> None:
    enforce_single_instance()
    global _ui, _tray, _loop

    # 1. Async event loop
    _loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(target=_run_loop, args=(_loop,), daemon=True, name="faltu-async")
    loop_thread.start()

    # 2. Start quiet background poller
    asyncio.run_coroutine_threadsafe(_background_health_poller(), _loop)

    # 3. Create Mini Robot UI
    _ui = MiniRobotUI(
        on_message=_handle_message,
        loop=_loop,
    )

    # 4. System tray
    _tray = DongleTray(
        on_show=lambda: _ui.toggle_flyout(),
        on_quit=_quit,
    )
    _tray.start()

    # 5. Global hotkey
    _register_hotkey()

    logger.info("FALTU Mini Robot active on desktop right edge.")

    # 6. Main GUI loop
    _ui.run()

    # 7. Teardown
    if _client:
        asyncio.run_coroutine_threadsafe(_client.stop(), _loop)
    _loop.call_soon_threadsafe(_loop.stop)

def _quit() -> None:
    global _ui
    if _ui:
        _ui.root.after(0, _ui.root.destroy)

if __name__ == "__main__":
    main()
