"""Task 8: HMAC hash-chaining and external head-hash anchor verification."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from contracts.audit_chain import (
    GENESIS_HASH,
    HashChainedAudit,
    default_audit_anchor_path,
    default_audit_key_path,
    get_or_create_audit_key,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_default_key_and_anchor_paths_are_outside_repo() -> None:
    key_path = default_audit_key_path().resolve()
    anchor_path = default_audit_anchor_path().resolve()
    repo = REPO_ROOT.resolve()
    assert repo not in key_path.parents
    assert repo not in anchor_path.parents


def test_hmac_audit_detects_row_edit_and_full_chain_rewrite(tmp_path: Path) -> None:
    db = tmp_path / "audit.sqlite"
    key = get_or_create_audit_key(tmp_path / "audit_hmac.key")
    anchor = tmp_path / "audit.anchor"

    audit = HashChainedAudit(db_path=db, table_name="cu_audit", hmac_key=key, anchor_path=anchor)
    audit.append("g1", "EV1", "local", {"k": 1})
    audit.append("g1", "EV2", "local", {"k": 2})

    assert audit.verify_chain()[0] is True
    assert anchor.exists()

    # 1) Edit a row directly -> verify_chain MUST fail
    with sqlite3.connect(str(db)) as conn:
        conn.execute("UPDATE cu_audit SET event = 'TAMPERED' WHERE id = 1")
        conn.commit()
    ok, msg = audit.verify_chain()
    assert ok is False
    assert "Tampered" in msg

    # 2) Rebuild ENTIRE chain with valid HMAC key, leaving old external anchor intact -> MUST fail
    with sqlite3.connect(str(db)) as conn:
        rows = conn.execute("SELECT id, ts, goal_id, event, model_used, detail_json FROM cu_audit ORDER BY id ASC").fetchall()
        prev = GENESIS_HASH
        for rid, ts, gid, ev, mu, dj in rows:
            eh = audit._compute_hash(prev, ts, gid, ev, mu, dj)
            conn.execute("UPDATE cu_audit SET prev_hash = ?, entry_hash = ? WHERE id = ?", (prev, eh, rid))
            prev = eh
        conn.commit()
    ok2, msg2 = audit.verify_chain()
    assert ok2 is False
    assert "anchor" in msg2.lower()


def test_existing_plain_sha256_rows_are_never_silently_rewritten(tmp_path: Path) -> None:
    db = tmp_path / "legacy.sqlite"
    legacy = HashChainedAudit(db_path=db, table_name="cu_audit")
    old_hash = legacy.append("g0", "LEGACY_EV", "local", {"a": 1})

    key = get_or_create_audit_key(tmp_path / "hmac.key")
    anchor = tmp_path / "hmac.anchor"
    anchored = HashChainedAudit(db_path=db, table_name="cu_audit", hmac_key=key, anchor_path=anchor)

    # Opening & verifying with HMAC key must NOT silently rewrite existing row
    ok, _msg = anchored.verify_chain()
    assert ok is False
    with sqlite3.connect(str(db)) as conn:
        stored = conn.execute("SELECT entry_hash FROM cu_audit WHERE id = 1").fetchone()[0]
    assert stored == old_hash


def test_recomputing_without_hmac_key_fails(tmp_path: Path) -> None:
    db = tmp_path / "forged.sqlite"
    key = get_or_create_audit_key(tmp_path / "hmac.key")
    anchor = tmp_path / "hmac.anchor"
    audit = HashChainedAudit(db_path=db, table_name="cu_audit", hmac_key=key, anchor_path=anchor)
    audit.append("g1", "EV1", "local", {"x": 1})

    # Attacker without key recomputes plain SHA-256 hash and updates anchor
    with sqlite3.connect(str(db)) as conn:
        rid, ts, gid, ev, mu, dj = conn.execute(
            "SELECT id, ts, goal_id, event, model_used, detail_json FROM cu_audit WHERE id = 1"
        ).fetchone()
        payload = json.dumps([GENESIS_HASH, ts, gid, ev, mu, dj], separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        plain = hashlib.sha256(payload).hexdigest()
        conn.execute("UPDATE cu_audit SET entry_hash = ? WHERE id = ?", (plain, rid))
        conn.commit()
    anchor.write_text(plain, encoding="utf-8")

    ok, msg = audit.verify_chain()
    assert ok is False
    assert "Tampered" in msg
