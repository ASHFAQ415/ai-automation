"""Cryptographic single-use, action-bound HMAC-SHA256 approval tokens.

SECURITY INVARIANT:
  - `issue_approval_token` is ONLY for the human approval channel.
  - `controller.py`, `policy.py`, and `executor.py` MUST NEVER import `issue_approval_token`.
  - Secret lives outside the repo (`~/.gemini/secrets/cu_approval.key`), never in state.sqlite.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path

from computer_use.models import ProposedAction

DEFAULT_SECRET_PATH = Path.home() / ".gemini" / "secrets" / "cu_approval.key"


def get_or_create_secret(secret_path: Path = DEFAULT_SECRET_PATH) -> bytes:
    """Load or generate a 32-byte HMAC secret stored outside the repository."""
    if secret_path.exists():
        raw = secret_path.read_bytes().strip()
        if len(raw) >= 32:
            return raw
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32).encode("ascii")
    secret_path.write_bytes(key)
    return key


def canonical_resolve_path(raw_path: str | None) -> str:
    """Normalize and resolve path; reject NTFS ADS (:stream) and UNC (\\\\) paths."""
    if raw_path is None:
        return ""
    # Reject NTFS alternate data streams (allow drive letter C:\ only at index 1)
    check_str = raw_path[2:] if len(raw_path) >= 2 and raw_path[1] == ":" else raw_path
    if ":" in check_str:
        raise ValueError(f"NTFS alternate data stream rejected: {raw_path}")
    if raw_path.startswith("\\\\") or raw_path.startswith("//"):
        raise ValueError(f"UNC network path rejected: {raw_path}")
    resolved = os.path.realpath(raw_path)
    return os.path.normcase(resolved)


def compute_action_digest(action: ProposedAction, resolved_path: str | None = None) -> str:
    """Canonical JSON digest (sorted keys, fixed separators) binding exact action + task/step."""
    rpath = resolved_path if resolved_path is not None else canonical_resolve_path(action.target_path)
    canonical = json.dumps(
        {
            "action_type": action.action_type,
            "target_app": action.target_app.lower(),
            "target_path": rpath,
            "payload": action.payload,
            "task_id": action.task_id,
            "step_id": action.step_id,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def issue_approval_token(
    action: ProposedAction,
    secret: bytes | None = None,
    ttl_seconds: int = 120,
    secret_path: Path = DEFAULT_SECRET_PATH,
) -> str:
    """Mint a single-use HMAC-SHA256 token bound to the exact action digest. Human-channel only."""
    key = secret if secret is not None else get_or_create_secret(secret_path)
    nonce = secrets.token_hex(16)
    exp = int(time.time()) + ttl_seconds
    digest = compute_action_digest(action)
    msg = f"{nonce}.{exp}.{digest}".encode("ascii")
    sig = hmac.new(key, msg, hashlib.sha256).hexdigest()
    return f"{nonce}.{exp}.{sig}"


def _ensure_nonce_table(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS cu_used_nonces (nonce TEXT PRIMARY KEY, used_at INTEGER)")


def verify_token_only(
    token: str | None,
    action: ProposedAction,
    secret: bytes,
    db_path: Path,
    resolved_path: str | None = None,
) -> tuple[bool, str, str, str]:
    """Verify signature, expiry, action digest, and unused nonce WITHOUT consuming it.

    Returns (ok, reason, nonce, digest).
    """
    if not token or not isinstance(token, str):
        return False, "Missing approval_token.", "", ""
    parts = token.split(".")
    if len(parts) != 3:
        return False, "Malformed approval_token format.", "", ""
    nonce, exp_s, sig = parts
    try:
        exp = int(exp_s)
    except ValueError:
        return False, "Invalid approval_token expiry.", nonce, ""

    if int(time.time()) > exp:
        return False, "Approval token expired.", nonce, ""

    digest = compute_action_digest(action, resolved_path=resolved_path)
    expected_msg = f"{nonce}.{exp}.{digest}".encode("ascii")
    expected_sig = hmac.new(secret, expected_msg, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return False, "Invalid approval_token signature or action mismatch.", nonce, digest

    _ensure_nonce_table(db_path)
    with sqlite3.connect(str(db_path)) as conn:
        row = conn.execute("SELECT 1 FROM cu_used_nonces WHERE nonce = ?", (nonce,)).fetchone()
    if row is not None:
        return False, "Approval token replay rejected (nonce already consumed).", nonce, digest

    return True, "Token verified.", nonce, digest


def consume_nonce(nonce: str, db_path: Path) -> None:
    """Atomically mark a verified nonce as consumed (called ONLY after all policy checks pass)."""
    _ensure_nonce_table(db_path)
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO cu_used_nonces (nonce, used_at) VALUES (?, ?)", (nonce, int(time.time())))
        conn.commit()
