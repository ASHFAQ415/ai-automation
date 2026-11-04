import json
import sqlite3
import time

import pytest

from app.config import settings
from app.services import approval_tokens as at

KEY = "k" * 48
BASE = dict(scope="dot_write", dot_name="build", session_id="s1", prompt="do x")


@pytest.fixture(autouse=True)
def signing_key(monkeypatch):
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", KEY, raising=False)


def mint(**overrides):
    args = {**BASE, **overrides}
    scope = args.pop("scope")
    return at.mint_token(scope, **args)


def verify(token, **overrides):
    return at.verify_and_consume(token, **{**BASE, **overrides})


def reason(exc_info):
    return exc_info.value.reason


def test_valid_token_accepted_once():
    tok = mint()
    assert verify(tok) is True
    with pytest.raises(at.ApprovalDenied) as e:
        verify(tok)
    assert reason(e) == "replayed"


def test_consumption_survives_a_new_connection():
    tok = mint()
    verify(tok)
    conn = sqlite3.connect(str(settings.DATABASE_PATH))
    try:
        count = conn.execute("SELECT COUNT(*) FROM approval_consumed").fetchone()[0]
    finally:
        conn.close()
    assert count >= 1
    with pytest.raises(at.ApprovalDenied):
        verify(tok)


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("dot_name", "other", "dot_mismatch"),
        ("session_id", "s2", "session_mismatch"),
        ("prompt", "changed", "prompt_mismatch"),
        ("scope", "sandbox_promote", "scope_mismatch"),
    ],
)
def test_binding_mismatch_rejected_and_does_not_consume(field, value, expected):
    tok = mint()
    with pytest.raises(at.ApprovalDenied) as e:
        verify(tok, **{field: value})
    assert reason(e) == expected
    assert verify(tok) is True  # the mismatch did not spend the token


def test_tampered_payload_rejected():
    tok = mint()
    _, payload_b64, sig = tok.split(".")
    payload = json.loads(at._b64d(payload_b64))
    payload["dot"] = "tester"
    forged = at._b64e(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    with pytest.raises(at.ApprovalDenied) as e:
        verify(f"v1.{forged}.{sig}")
    assert reason(e) == "bad_signature"


def test_truncated_signature_rejected():
    tok = mint()
    with pytest.raises(at.ApprovalDenied):
        verify(tok[:-4])


@pytest.mark.parametrize("bad", ["", "v0.abc.def", "v1.onlytwo", "not-a-token", "v1..", "v1.x.y"])
def test_malformed_tokens_rejected(bad):
    with pytest.raises(at.ApprovalDenied):
        verify(bad)


def test_unsigned_string_rejected():
    with pytest.raises(at.ApprovalDenied) as e:
        verify("probe-unsigned-token")
    assert reason(e) == "bad_format"


def test_token_signed_with_another_key_rejected(monkeypatch):
    tok = mint()
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", "z" * 48, raising=False)
    with pytest.raises(at.ApprovalDenied) as e:
        verify(tok)
    assert reason(e) == "bad_signature"


def test_expired_token_rejected(monkeypatch):
    tok = mint()
    monkeypatch.setattr(at, "_now", lambda: time.time() + 10_000)
    with pytest.raises(at.ApprovalDenied) as e:
        verify(tok)
    assert reason(e) == "expired"


def test_overlong_ttl_rejected_even_with_valid_signature():
    now = int(time.time())
    payload = {
        "scope": "dot_write", "dot": "build", "session": "s1",
        "prompt_sha256": at._prompt_hash("do x"),
        "iat": now, "exp": now + 5000, "jti": "j-long",
    }
    pb = at._b64e(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    with pytest.raises(at.ApprovalDenied) as e:
        verify(f"v1.{pb}.{at._sign(pb)}")
    assert reason(e) == "ttl_too_long"


@pytest.mark.parametrize("key", ["", "short", "x" * 31])
def test_unconfigured_key_rejects_everything(monkeypatch, key):
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", key, raising=False)
    with pytest.raises(at.ApprovalDenied) as e:
        mint()
    assert reason(e) == "signing_key_unconfigured"
    with pytest.raises(at.ApprovalDenied):
        verify("v1.a.b")
