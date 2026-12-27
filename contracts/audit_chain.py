"""Shared tamper-evident SHA-256 hash-chained SQLite audit log (used across zones)."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

GENESIS_HASH = "GENESIS"
BACKEND_GENESIS_HASH = "0" * 64


def default_audit_key_path() -> Path:
    """External HMAC key path kept outside the repository."""
    return Path.home() / ".gemini" / "secrets" / "cu_audit_hmac.key"


def default_audit_anchor_path() -> Path:
    """External head-hash anchor file kept outside the repository."""
    return Path.home() / ".gemini" / "audit" / "cu_audit.anchor"


def get_or_create_audit_key(key_path: Path | None = None) -> bytes:
    """Load or generate a 32-byte HMAC key stored outside the repository."""
    path = key_path or default_audit_key_path()
    if path.exists():
        raw = path.read_bytes().strip()
        if len(raw) >= 16:
            return raw
    path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32).encode("ascii")
    path.write_bytes(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


def compute_chained_sha256(parts: list[str]) -> str:
    """Shared SHA-256 hash-chain helper for both computer_use and backend audit logs."""
    joined = "|".join(parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


class HashChainedAudit:
    """Append-only, BEGIN IMMEDIATE serialized, HMAC/SHA-256 hash-chained audit table."""

    def __init__(
        self,
        db_path: Path,
        table_name: str = "cu_audit",
        hmac_key: bytes | None = None,
        anchor_path: Path | None = None,
    ) -> None:
        self.db_path = db_path
        self.table_name = table_name
        self._hmac_key = hmac_key
        self._anchor_path = anchor_path
        self._init_table()

    def _init_table(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {self.table_name} ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, goal_id TEXT, "
                "event TEXT, model_used TEXT, detail_json TEXT, "
                "prev_hash TEXT, entry_hash TEXT)"
            )

    def _compute_hash(self, prev_hash: str, ts: str, goal_id: str, event: str, model_used: str, detail_json: str) -> str:
        payload = json.dumps(
            [prev_hash, ts, goal_id, event, model_used, detail_json],
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")
        if self._hmac_key:
            return hmac.new(self._hmac_key, payload, hashlib.sha256).hexdigest()
        return hashlib.sha256(payload).hexdigest()

    def append(self, goal_id: str, event: str, model_used: str, detail: dict) -> str:
        """Atomically read head hash and append next chained entry under BEGIN IMMEDIATE."""
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        detail_json = json.dumps(detail, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                f"SELECT entry_hash FROM {self.table_name} ORDER BY id DESC LIMIT 1"
            ).fetchone()
            prev_hash = row[0] if row and row[0] else GENESIS_HASH
            entry_hash = self._compute_hash(prev_hash, ts, goal_id, event, model_used, detail_json)
            conn.execute(
                f"INSERT INTO {self.table_name} (ts, goal_id, event, model_used, detail_json, prev_hash, entry_hash) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ts, goal_id, event, model_used, detail_json, prev_hash, entry_hash),
            )
            conn.commit()
            if self._anchor_path is not None:
                self._anchor_path.parent.mkdir(parents=True, exist_ok=True)
                self._anchor_path.write_text(entry_hash, encoding="utf-8")
            return entry_hash

    def verify_chain(self) -> tuple[bool, str]:
        """Recompute and verify every link in the hash chain; detects edits, deletions, or rewrites."""
        with sqlite3.connect(str(self.db_path)) as conn:
            rows = conn.execute(
                f"SELECT id, ts, goal_id, event, model_used, detail_json, prev_hash, entry_hash "
                f"FROM {self.table_name} ORDER BY id ASC"
            ).fetchall()
        expected_prev = GENESIS_HASH
        for row_id, ts, goal_id, event, model_used, detail_json, prev_hash, entry_hash in rows:
            if prev_hash != expected_prev:
                return False, f"Broken prev_hash link at row {row_id}"
            expected_entry = self._compute_hash(prev_hash, ts, goal_id, event, model_used, detail_json)
            if not hmac.compare_digest(entry_hash, expected_entry):
                return False, f"Tampered entry_hash at row {row_id}"
            expected_prev = entry_hash
        if rows and self._anchor_path is not None:
            if not self._anchor_path.exists():
                return False, "Missing external head-hash anchor."
            anchored = self._anchor_path.read_text(encoding="utf-8").strip()
            if not hmac.compare_digest(expected_prev, anchored):
                return False, "Head-hash mismatch against external anchor (possible full-chain rewrite)."
        return True, f"Verified {len(rows)} audit row(s)."
