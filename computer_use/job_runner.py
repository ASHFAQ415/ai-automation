"""Phase 4 Separate Job Runner Process — executes approved plans with progress & StopSignal."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

from computer_use.auth import canonical_resolve_path, compute_action_digest
from computer_use.controller import ComputerUseController
from computer_use.jobs import JobState, JobStore
from computer_use.models import GoalState, ProposedAction, VerificationResult
from computer_use.stop_signal import StopSignal


def run_approved_job(
    job_id: str,
    goal_text: str,
    plan_digest: str,
    steps: list[ProposedAction],
    tokens: list[str],
    db_path: Path,
    allowed_roots: list[Path],
    hmac_secret: bytes,
    stop_flag_file: Path | None = None,
    dry_run: bool = False,
    on_event: Callable[[dict], None] | None = None,
) -> tuple[JobState, list[VerificationResult]]:
    """Execute an approved multi-step plan with JobStore tracking and StopSignal polling."""
    emit = on_event or (lambda ev: None)
    stop = StopSignal(flag_file=stop_flag_file)
    store = JobStore(db_path)
    if store.get_job(job_id) is None:
        store.create_job(job_id, plan_digest, goal_text, state=JobState.QUEUED)

    if stop.is_stopped():
        store.set_job_state(job_id, JobState.CANCELLED, error_code="STOP_REQUESTED", error_detail="Stopped before job start.")
        emit({"type": "job_done", "job_id": job_id, "state": JobState.CANCELLED.value})
        return JobState.CANCELLED, []

    store.set_job_state(job_id, JobState.RUNNING)
    ctrl = ComputerUseController(
        db_path=db_path,
        allowed_roots=allowed_roots,
        stop_signal=stop,
        hmac_secret=hmac_secret,
        dry_run=dry_run,
    )

    results: list[VerificationResult] = []
    for idx, step in enumerate(steps):
        if stop.is_stopped():
            store.set_job_state(job_id, JobState.CANCELLED, error_code="STOP_REQUESTED", error_detail=f"Cancelled at step {idx}.")
            emit({"type": "job_done", "job_id": job_id, "state": JobState.CANCELLED.value})
            return JobState.CANCELLED, results

        step_digest = compute_action_digest(step, resolved_path=canonical_resolve_path(step.target_path))
        store.upsert_step(job_id, str(idx), JobState.RUNNING, 1, step_digest)
        emit({"type": "step_started", "job_id": job_id, "step_id": idx, "action_type": step.action_type})

        tok = tokens[idx] if idx < len(tokens) and tokens[idx] else None
        res = ctrl.run_step(GoalState(goal_id=f"{job_id}-s{idx}", goal_text=goal_text), step, approval_token=tok)
        results.append(res)

        if res.verified:
            store.upsert_step(job_id, str(idx), JobState.SUCCEEDED, 1, step_digest, result_ref=res.reason)
            emit({"type": "step_done", "job_id": job_id, "step_id": idx, "verified": True, "reason": res.reason})
        else:
            final_state = JobState.CANCELLED if stop.is_stopped() else JobState.PAUSED
            store.upsert_step(job_id, str(idx), final_state, 1, step_digest, error_detail=res.reason)
            store.set_job_state(job_id, final_state, error_detail=res.reason)
            emit({"type": "step_done", "job_id": job_id, "step_id": idx, "verified": False, "reason": res.reason})
            emit({"type": "job_done", "job_id": job_id, "state": final_state.value, "reason": res.reason})
            return final_state, results

    store.set_job_state(job_id, JobState.SUCCEEDED)
    emit({"type": "job_done", "job_id": job_id, "state": JobState.SUCCEEDED.value})
    return JobState.SUCCEEDED, results


def spawn_job_worker(spec_path: Path) -> subprocess.Popen:
    """Launch an isolated background worker process for a serialized job spec."""
    kwargs: dict = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return subprocess.Popen(
        [sys.executable, "-m", "computer_use.job_runner", str(spec_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        **kwargs,
    )


def _main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"type": "error", "reason": "Missing job spec path"}))
        return 2
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    steps = [ProposedAction.model_validate(s) for s in spec["steps"]]
    secret = Path(spec["secret_path"]).read_bytes().strip()
    state, _ = run_approved_job(
        job_id=spec["job_id"],
        goal_text=spec["goal_text"],
        plan_digest=spec["plan_digest"],
        steps=steps,
        tokens=spec["tokens"],
        db_path=Path(spec["db_path"]),
        allowed_roots=[Path(p) for p in spec["allowed_roots"]],
        hmac_secret=secret,
        stop_flag_file=Path(spec["stop_flag_file"]) if spec.get("stop_flag_file") else None,
        dry_run=bool(spec.get("dry_run", False)),
        on_event=lambda ev: print(json.dumps(ev), flush=True),
    )
    return 0 if state == JobState.SUCCEEDED else 1


if __name__ == "__main__":
    raise SystemExit(_main())
