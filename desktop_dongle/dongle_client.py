"""FALTU Desktop Dongle — Backend REST client.

Sends messages to /api/dots/dispatch (IntelligenceDot by default) and
returns the text response.  Fully async using httpx.AsyncClient.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Callable, Awaitable

import httpx

try:
    from dongle_config import CONFIG
except ImportError:
    from desktop_dongle.dongle_config import CONFIG

logger = logging.getLogger("dongle.client")


class DongleClient:
    """Thin async REST client wrapping FALTU's /api/dots/dispatch endpoint."""

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    # ── lifecycle ─────────────────────────────────────────────────────────────

    async def start(self) -> None:
        self._client = httpx.AsyncClient(
            base_url=CONFIG.backend_url,
            headers={
                "X-Api-Key": CONFIG.api_key,
                "Content-Type": "application/json",
            },
            timeout=CONFIG.request_timeout,
        )

    async def stop(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    # ── health check ──────────────────────────────────────────────────────────

    async def health(self) -> bool:
        """Return True if the backend is reachable."""
        try:
            if not self._client:
                await self.start()
            r = await self._client.get("/health", timeout=4.0)
            return r.status_code < 500
        except Exception:
            return False

    # ── dispatch ──────────────────────────────────────────────────────────────

    async def send(
        self,
        message: str,
        *,
        dot_name: str | None = None,
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
    ) -> str:
        """Send *message* to the backend and return the response text.

        Args:
            message:    User's input string.
            dot_name:   Override which dot to use (default: CONFIG.primary_dot).
            on_thinking: Optional async callback called with status strings
                         while waiting (e.g. "🤔 Thinking…").
        """
        if not self._client:
            await self.start()

        target = dot_name or CONFIG.primary_dot
        payload = {
            "dot_name": target,
            "user_message": message,
            "session_id": CONFIG.session_id,
            "dry_run": False,
        }

        if on_thinking:
            await on_thinking("🤔 Thinking…")

        try:
            r = await self._client.post("/api/dots/dispatch", json=payload)
            r.raise_for_status()
            data = r.json()
            return data.get("response", "(no response)")
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                detail = exc.response.json().get("detail", "")
            except Exception:
                pass
            msg = f"[HTTP {exc.response.status_code}] {detail or exc.response.text[:200]}"
            logger.error(msg)
            if exc.response.status_code == 503:
                return (
                    "⚠️ DOTS_EXECUTION_ENABLED is off on the backend.\n"
                    "Add `DOTS_EXECUTION_ENABLED=true` to hermes/.env and restart."
                )
            return f"❌ Backend error: {msg}"
        except httpx.ConnectError:
            return (
                "❌ Cannot reach FALTU backend at "
                f"{CONFIG.backend_url}.\n"
                "Start it with `run_local.bat` and try again."
            )
        except Exception as exc:
            logger.exception("Unexpected error in DongleClient.send")
            return f"❌ Unexpected error: {exc}"

    # ── swarm shortcut ────────────────────────────────────────────────────────

    async def swarm(self, message: str, *, on_thinking: Callable | None = None) -> str:
        """Route via IntelligenceDot which will shortlist + orchestrate dots."""
        full_msg = f"/swarm {message}"
        return await self.send(full_msg, dot_name="intelligence", on_thinking=on_thinking)

