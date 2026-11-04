"""Signed, single-use approval tokens for write-capable dot executions.

Token:     v1.<payload_b64url>.<signature_b64url>
Payload:   JSON with sorted keys and no spaces:
           {scope, dot, session, prompt_sha256, iat, exp, jti}
Signature: HMAC-SHA256 over b"v1." + payload_b64url, keyed by APPROVAL_SIGNING_KEY.

A token is consumed when it verifies. Replays are rejected through the
approval_consumed table in the application database. Verification fails closed:
every failure raises ApprovalDenied with a short reason code.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from typing import Optional

from app.config import settings

VERSION = "v1"
MAX_TTL_SECONDS = 900
MIN_KEY_LENGTH = 32
_REQUIRED_FIELDS = {"scope", "dot", "session", "prompt_sha256", "iat", "exp", "jti"}


class ApprovalDenied(Exception):
    """Raised when a token cannot be accepted. `reason` is a short code."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _now() -> float:
    return time.time()


def _signing_key() -> bytes:
    key = getattr(settings, "APPROVAL_SIGNING_KEY", "") or ""
    if len(key) < MIN_KEY_LENGTH:
        raise ApprovalDenied("signing_key_unconfigured")
    return key.encode("utf-8")


def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload_b64: str) -> str:
    message = f"{VERSION}.{payload_b64}".encode("ascii")
    return _b64e(hmac.new(_signing_key(), message, hashlib.sha256).digest())


def _prompt_hash(prompt: Optional[str]) -> Optional[str]:
    return None if prompt is None else hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _db_file() -> str:
    path = getattr(settings, "DATABASE_PATH", None)
    if path:
        return str(path)
    url = str(getattr(settings, "DATABASE_URL", ""))
    if "///" in url:
        return url.split("///", 1)[1]
    raise ApprovalDenied("database_unconfigured")


def _consume(jti: str, scope: str, dot_name: Optional[str]) -> None:
    conn = sqlite3.connect(_db_file(), timeout=10)
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS approval_consumed ("
            "jti TEXT PRIMARY KEY, scope TEXT NOT NULL, dot_name TEXT, consumed_at REAL NOT NULL)"
        )
        try:
            with conn:
                conn.execute(
                    "INSERT INTO approval_consumed (jti, scope, dot_name, consumed_at) VALUES (?, ?, ?, ?)",
                    (jti, scope, dot_name, _now()),
                )
        except sqlite3.IntegrityError as exc:
            raise ApprovalDenied("replayed") from exc
    finally:
        conn.close()


def mint_token(scope: str, *, dot_name: Optional[str] = None, session_id: Optional[str] = None,
               prompt: Optional[str] = None, ttl_seconds: int = MAX_TTL_SECONDS) -> str:
    """Create a signed token bound to scope, dot, session, and the exact prompt text."""
    _signing_key()  # fail early if the key is missing or too short
    ttl = max(1, min(int(ttl_seconds), MAX_TTL_SECONDS))
    now = int(_now())
    payload = {
        "scope": scope,
        "dot": dot_name,
        "session": session_id,
        "prompt_sha256": _prompt_hash(prompt),
        "iat": now,
        "exp": now + ttl,
        "jti": secrets.token_urlsafe(16),
    }
    payload_b64 = _b64e(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return f"{VERSION}.{payload_b64}.{_sign(payload_b64)}"


def verify_and_consume(token, *, scope: str, dot_name: Optional[str] = None,
                       session_id: Optional[str] = None, prompt: Optional[str] = None) -> bool:
    """Accept a token exactly once, for exactly this scope, dot, session, and prompt.

    Binding checks run before consumption, so a mismatched request does not
    spend the token. Returns True, or raises ApprovalDenied(reason).
    """
    if not isinstance(token, str) or not token:
        raise ApprovalDenied("missing")
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != VERSION:
        raise ApprovalDenied("bad_format")
    _, payload_b64, signature = parts
    if not hmac.compare_digest(signature, _sign(payload_b64)):
        raise ApprovalDenied("bad_signature")
    try:
        payload = json.loads(_b64d(payload_b64))
    except (ValueError, TypeError) as exc:
        raise ApprovalDenied("bad_payload") from exc
    if not isinstance(payload, dict) or not _REQUIRED_FIELDS.issubset(payload):
        raise ApprovalDenied("bad_payload")
    if (not isinstance(payload["iat"], int) or not isinstance(payload["exp"], int)
            or not isinstance(payload["jti"], str)):
        raise ApprovalDenied("bad_payload")
    if payload["exp"] <= _now():
        raise ApprovalDenied("expired")
    if payload["exp"] - payload["iat"] > MAX_TTL_SECONDS:
        raise ApprovalDenied("ttl_too_long")
    if payload["scope"] != scope:
        raise ApprovalDenied("scope_mismatch")
    if payload["dot"] != dot_name:
        raise ApprovalDenied("dot_mismatch")
    if payload["session"] != session_id:
        raise ApprovalDenied("session_mismatch")
    if payload["prompt_sha256"] != _prompt_hash(prompt):
        raise ApprovalDenied("prompt_mismatch")
    _consume(payload["jti"], scope, dot_name)
    return True
