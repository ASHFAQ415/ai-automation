"""In-process working memory for current task and session execution."""
from __future__ import annotations

from typing import Any


class WorkingMemory:
    """Ephemeral, in-memory context store for a single task or workflow execution."""

    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.get(key, default)

    def has(self, key: str) -> bool:
        return key in self._store

    def pop(self, key: str, default: Any = None) -> Any:
        return self._store.pop(key, default)

    def clear(self) -> None:
        self._store.clear()

    def all(self) -> dict[str, Any]:
        return dict(self._store)

