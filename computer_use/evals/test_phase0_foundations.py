"""Phase 0 Foundations Tests: HMAC audit + head anchor, ErrorCodes, FeatureFlags, Jobs DB, Fault Injection."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contracts.audit_chain import GENESIS_HASH, HashChainedAudit
from contracts.events import ErrorCode
from computer_use.flags import FeatureFlags
from computer_use.jobs import JobState, JobStore
from computer_use.stop_signal import StopSignal


def test_phase0_error_codes_and_default_off_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    for code in (
        "VISION_UNAVAILABLE",
        "CLIPBOARD_UNAVAILABLE",
        "PLAN_INVALID",
        "STEP_TIMEOUT",
        "OUTPUT_PATH_DENIED",
        "BUDGET_EXCEEDED",
    ):
        assert hasattr(ErrorCode, code)

    for env in (
        "CHIBI_SCREEN_EYES",
        "CHIBI_VISION_ENABLED",
        "CHIBI_JOB_RUNNER_ENABLED",
        "CHIBI_BROWSER_PROFILE_ENABLED",
        "CHIBI_IMAGE_TO_3D_ENABLED",
    ):
        monkeypatch.delenv(env, raising=False)

    assert FeatureFlags.screen_eyes_enabled() is False
    assert FeatureFlags.vision_enabled() is False
    assert FeatureFlags.job_runner_enabled() is False
    assert FeatureFlags.browser_profile_enabled() is False
    assert FeatureFlags.image_to_3d_enabled() is False


def test_hmac_audit_chain_and_external_anchor_detect_full_rewrite(tmp_path: Path) -> None:
    db = tmp_path / "state.sqlite"
    anchor = tmp_path / "secrets" / "head_anchor.sha256"
    audit = HashChainedAudit(db_path=db, hmac_key=b"audit-hmac-secret-key", anchor_path=anchor)

    h1 = audit.append("g1", "STEP_1", "deterministic", {"ok": True})
    h2 = audit.append("g2", "STEP_2", "deterministic", {"ok": True})
    assert anchor.read_text(encoding="utf-8").strip() == h2
    ok, _ = audit.verify_chain()
    assert ok is True

    # Attacker tries a full plain-SHA256 rewrite of the SQLite table without the HMAC key or anchor
    with sqlite3.connect(str(db)) as conn:
        rows = conn.execute("SELECT id, ts, goal_id, event, model_used, detail_json FROM cu_audit ORDER BY id ASC").fetchall()
        prev = GENESIS_HASH
        for row_id, ts, goal_id, event, model_used, detail_json in rows:
            payload = json.dumps([prev, ts, goal_id, event, model_used, detail_json], separators=(",", ":"), ensure_ascii=True).encode("utf-8")
            fake_h = hashlib.sha256(payload).hexdigest()
            conn.execute("UPDATE cu_audit SET prev_hash = ?, entry_hash = ? WHERE id = ?", (prev, fake_h, row_id))
            prev = fake_h
        conn.commit()

    ok_after, reason = audit.verify_chain()
    assert ok_after is False
    assert "Tampered" in reason or "anchor" in reason.lower()

    # Even if plain-mode audit is used, external anchor detects a full rewrite
    plain_db = tmp_path / "plain.sqlite"
    plain_anchor = tmp_path / "plain_anchor.sha256"
    plain_audit = HashChainedAudit(db_path=plain_db, anchor_path=plain_anchor)
    plain_audit.append("g1", "E1", "m", {"a": 1})
    with sqlite3.connect(str(plain_db)) as conn:
        row_id, ts, goal_id, event, model_used, _ = conn.execute(
            "SELECT id, ts, goal_id, event, model_used, detail_json FROM cu_audit WHERE id = 1"
        ).fetchone()
        new_detail = json.dumps({"a": 999}, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        new_h = plain_audit._compute_hash(GENESIS_HASH, ts, goal_id, event, model_used, new_detail)
        conn.execute("UPDATE cu_audit SET detail_json = ?, entry_hash = ? WHERE id = ?", (new_detail, new_h, row_id))
        conn.commit()
    ok_plain, reason_plain = plain_audit.verify_chain()
    assert ok_plain is False
    assert "anchor" in reason_plain.lower()


def test_job_store_crash_recovery_marks_running_as_interrupted(tmp_path: Path) -> None:
    db = tmp_path / "state.sqlite"
    store = JobStore(db)
    store.create_job("job-done", "dig-1", "Finished job", state=JobState.SUCCEEDED)
    store.create_job("job-run", "dig-2", "Crashed mid-run", state=JobState.RUNNING)
    store.upsert_step("job-run", "0", JobState.SUCCEEDED, 1, "step-dig-0", result_ref="ok")
    store.upsert_step("job-run", "1", JobState.RUNNING, 1, "step-dig-1")

    recovered = store.recover_interrupted_jobs()
    assert recovered == ["job-run"]
    assert store.get_job("job-run")["state"] == JobState.INTERRUPTED.value
    assert store.get_job("job-done")["state"] == JobState.SUCCEEDED.value


class FaultInjector:
    """Phase 0 fault-injection harness capable of delaying or killing any step."""

    def __init__(self, fail_on_step: str | None = None, trigger_stop_on_step: str | None = None) -> None:
        self.fail_on_step = fail_on_step
        self.trigger_stop_on_step = trigger_stop_on_step

    def before_step(self, step_id: str, stop_signal: StopSignal) -> None:
        if self.trigger_stop_on_step == step_id:
            stop_signal.request_stop()
        if self.fail_on_step == step_id:
            raise RuntimeError(f"Injected fault at step {step_id}")


def test_fault_injection_harness_kills_and_halts_step() -> None:
    stop = StopSignal()
    inj = FaultInjector(fail_on_step="1", trigger_stop_on_step="1")
    inj.before_step("0", stop)
    assert stop.is_stopped() is False
    with pytest.raises(RuntimeError, match="Injected fault at step 1"):
        inj.before_step("1", stop)
    assert stop.is_stopped() is True
