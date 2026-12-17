"""Phase 3 & Phase 4 Tests: Approval Gate, Plan Card Digest Binding, Job Runner Worker & Kill < 1s."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from computer_use.approval_gate import mint_plan_tokens, validate_plan_dry_run
from computer_use.auth import get_or_create_secret
from computer_use.job_runner import run_approved_job, spawn_job_worker
from computer_use.jobs import JobState, JobStore
from computer_use.models import ProposedAction, RiskTier
from computer_use.stop_signal import StopSignal

TEST_SECRET = b"phase3-phase4-gate-runner-secret-0123456789"


def test_validate_plan_rejects_whole_plan_if_any_step_is_t3(tmp_path: Path) -> None:
    steps = [
        ProposedAction(action_type="verify_path", target_app="workspace", target_path=str(tmp_path)),
        ProposedAction(action_type="verify_path", target_app="terminal", target_path=str(tmp_path)),
    ]
    ok, reason, _ = validate_plan_dry_run(steps, allowed_roots=[tmp_path])
    assert ok is False
    assert "step 1" in reason.lower()


def test_mint_plan_tokens_blocks_unauthorized_caller_and_detects_step_tamper(tmp_path: Path) -> None:
    note = tmp_path / "plan_note.txt"
    steps = [
        ProposedAction(action_type="verify_path", target_app="workspace", target_path=str(tmp_path)),
        ProposedAction(
            action_type="write_note",
            target_app="workspace",
            target_path=str(note),
            payload={"content": "approved_text"},
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
        ),
    ]
    with pytest.raises(PermissionError):
        mint_plan_tokens(steps, secret=TEST_SECRET, caller_tag="planner_agent")

    plan_digest, tokens = mint_plan_tokens(steps, secret=TEST_SECRET, caller_tag="chibi_ui_slot")
    assert tokens[0] == ""
    assert tokens[1] != ""

    # Tamper step 1's payload after approval -> runner must pause/refuse
    tampered_steps = [
        steps[0],
        steps[1].model_copy(update={"payload": {"content": "TAMPERED"}}),
    ]
    state, results = run_approved_job(
        job_id="job-tamper",
        goal_text="Tampered plan",
        plan_digest=plan_digest,
        steps=tampered_steps,
        tokens=tokens,
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        hmac_secret=TEST_SECRET,
    )
    assert state == JobState.PAUSED
    assert results[1].verified is False
    assert not note.exists()


def test_job_runner_kill_under_1s_and_separate_worker_process(tmp_path: Path) -> None:
    # 1) Kill via StopSignal flag file halts before execution < 1s
    flag = tmp_path / "STOP.flag"
    StopSignal(flag_file=flag).request_stop()
    t0 = time.perf_counter()
    state_stop, _ = run_approved_job(
        job_id="job-kill",
        goal_text="Should cancel immediately",
        plan_digest="d",
        steps=[ProposedAction(action_type="verify_path", target_app="workspace", target_path=str(tmp_path))],
        tokens=[""],
        db_path=tmp_path / "kill.sqlite",
        allowed_roots=[tmp_path],
        hmac_secret=TEST_SECRET,
        stop_flag_file=flag,
    )
    assert (time.perf_counter() - t0) < 1.0
    assert state_stop == JobState.CANCELLED

    # 2) Real isolated subprocess worker completes a multi-step plan and emits JSONL events
    note = tmp_path / "worker_out.txt"
    secret_file = tmp_path / "worker.key"
    secret = get_or_create_secret(secret_file)
    steps = [
        ProposedAction(action_type="verify_path", target_app="workspace", target_path=str(tmp_path)),
        ProposedAction(
            action_type="write_note",
            target_app="workspace",
            target_path=str(note),
            payload={"content": "worker_ok"},
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
        ),
    ]
    plan_digest, tokens = mint_plan_tokens(steps, secret=secret, caller_tag="human_eval")
    db_path = tmp_path / "worker.sqlite"
    spec_path = tmp_path / "job_spec.json"
    spec_path.write_text(
        json.dumps(
            {
                "job_id": "job-worker-1",
                "goal_text": "Worker process multi-step",
                "plan_digest": plan_digest,
                "steps": [s.model_dump(mode="json") for s in steps],
                "tokens": tokens,
                "db_path": str(db_path),
                "allowed_roots": [str(tmp_path)],
                "secret_path": str(secret_file),
                "dry_run": False,
            }
        ),
        encoding="utf-8",
    )
    proc = spawn_job_worker(spec_path)
    stdout, stderr = proc.communicate(timeout=15)
    assert proc.returncode == 0, f"Worker failed: {stderr}"
    events = [json.loads(line) for line in stdout.strip().splitlines() if line.strip()]
    assert events[-1]["type"] == "job_done"
    assert events[-1]["state"] == JobState.SUCCEEDED.value
    assert note.read_text(encoding="utf-8") == "worker_ok"
    assert JobStore(db_path).get_job("job-worker-1")["state"] == JobState.SUCCEEDED.value
