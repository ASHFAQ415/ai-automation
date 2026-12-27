"""Phase 4: Local editable memory store for preferences, past tasks, and outcomes.

Secrets are NEVER stored. Any key or value matching secret patterns raises
`SecretRejectedError` before touching SQLite.
"""
from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

MemoryKind = Literal["preference", "task_outcome"]

_SECRET_KEY_RE = re.compile(
    r"(?i)(?:^|[_\-\s.])(password|passwd|secret|token|api[_\-]?key|otp|cvv|pin|card[_\-]?number)(?:$|[_\-\s.])"
)
_SECRET_VALUE_RE = re.compile(
    r"(?:"
    r"sk-[A-Za-z0-9_\-]{16,}|"
    r"gsk_[A-Za-z0-9_\-]{16,}|"
    r"ghp_[A-Za-z0-9_\-]{16,}|"
    r"AIza[0-9A-Za-z_\-]{20,}|"
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*|"
    r"-----BEGIN\s+[A-Z ]*PRIVATE\s+KEY-----"
    r")"
)


class SecretRejectedError(ValueError):
    """Raised when attempting to store a secret key or value in local memory."""


class MemoryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: MemoryKind
    key: str
    value: str
    source: str = ""
    created_at: str
    updated_at: str


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _reject_secrets(key: str, value: str) -> None:
    if _SECRET_KEY_RE.search(key or ""):
        raise SecretRejectedError(f"Refusing to store secret-like memory key '{key}'.")
    if _SECRET_VALUE_RE.search(value or ""):
        raise SecretRejectedError("Refusing to store secret-like value in local memory.")


class LocalMemoryStore:
    """SQLite-backed local memory with full view, edit, and delete control."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _row_to_entry(self, row: tuple) -> MemoryEntry:
        return MemoryEntry(
            id=row[0],
            kind=row[1],
            key=row[2],
            value=row[3],
            source=row[4],
            created_at=row[5],
            updated_at=row[6],
        )

    def _insert(self, kind: MemoryKind, key: str, value: str, source: str) -> MemoryEntry:
        clean_key = (key or "").strip()
        clean_val = str(value)
        _reject_secrets(clean_key, clean_val)
        now = _utc_now()
        entry_id = uuid.uuid4().hex
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO memory_entries (id, kind, key, value, source, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (entry_id, kind, clean_key, clean_val, source, now, now),
            )
        return MemoryEntry(
            id=entry_id,
            kind=kind,
            key=clean_key,
            value=clean_val,
            source=source,
            created_at=now,
            updated_at=now,
        )

    def set_preference(self, key: str, value: str, *, source: str = "user") -> MemoryEntry:
        return self._insert("preference", key, value, source)

    def record_task_outcome(
        self,
        *,
        task_id: str,
        source: str,
        status: str,
        summary: str,
    ) -> MemoryEntry:
        return self._insert("task_outcome", task_id, f"[{status}] {summary}", source)

    def list_entries(self, *, kind: MemoryKind | None = None) -> list[MemoryEntry]:
        with sqlite3.connect(self.db_path) as conn:
            if kind is None:
                rows = conn.execute(
                    "SELECT id, kind, key, value, source, created_at, updated_at "
                    "FROM memory_entries ORDER BY updated_at DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, kind, key, value, source, created_at, updated_at "
                    "FROM memory_entries WHERE kind = ? ORDER BY updated_at DESC",
                    (kind,),
                ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def get_entry(self, entry_id: str) -> MemoryEntry | None:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, kind, key, value, source, created_at, updated_at "
                "FROM memory_entries WHERE id = ?",
                (entry_id,),
            ).fetchone()
        return self._row_to_entry(row) if row else None

    def update_entry(self, entry_id: str, value: str) -> MemoryEntry:
        existing = self.get_entry(entry_id)
        if existing is None:
            raise KeyError(f"Memory entry '{entry_id}' not found.")
        clean_val = str(value)
        _reject_secrets(existing.key, clean_val)
        now = _utc_now()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE memory_entries SET value = ?, updated_at = ? WHERE id = ?",
                (clean_val, now, entry_id),
            )
        return existing.model_copy(update={"value": clean_val, "updated_at": now})

    def delete_entry(self, entry_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("DELETE FROM memory_entries WHERE id = ?", (entry_id,))
            return cur.rowcount > 0
