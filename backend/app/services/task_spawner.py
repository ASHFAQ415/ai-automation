"""Safe asyncio task spawner with strong references.

Prevents premature garbage collection of background tasks.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Coroutine

logger = logging.getLogger("task_spawner")

_background_tasks: set[asyncio.Task[Any]] = set()


def spawn_background_task(coro: Coroutine[Any, Any, Any], name: str | None = None) -> asyncio.Task[Any]:
    """Safely spawn a background task keeping a strong reference until completion."""
    task = asyncio.create_task(coro, name=name)
    _background_tasks.add(task)

    def _on_done(t: asyncio.Task[Any]) -> None:
        _background_tasks.discard(t)
        if not t.cancelled():
            exc = t.exception()
            if exc:
                logger.error("Background task '%s' failed with error: %s", t.get_name(), exc, exc_info=exc)

    task.add_done_callback(_on_done)
    return task


def active_task_count() -> int:
    """Return count of actively tracked background tasks."""
    return len(_background_tasks)
