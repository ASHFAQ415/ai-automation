"""Real Level 1 (20/20 start/stop + tree dump) & Level 2 Candidate (10x real Notepad GUI) eval runner.

Appends observed metrics directly to logs/dev/EVAL_LOG.md.
"""
from __future__ import annotations

import datetime as dt
import os
import platform
import secrets
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from computer_use.auth import get_or_create_secret, issue_approval_token
from computer_use.controller import ComputerUseController
from computer_use.models import GoalState, ProposedAction, RiskTier
from computer_use.stop_signal import StopSignal


def _git_commit() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT), capture_output=True, text=True, timeout=5)
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def run_level1_eval(scratch: Path) -> tuple[int, int, float, float]:
    """20/20 start/stop cycles + uia_read_window tree dump + RegisterHotKey check."""
    stop = StopSignal()
    hk_ok = stop.register_hotkey()
    stop.unregister_hotkey()

    ctrl = ComputerUseController(db_path=scratch / "l1_state.sqlite", allowed_roots=[scratch], stop_signal=StopSignal(), dry_run=False)
    passed = 0
    latencies: list[float] = []
    for i in range(20):
        t0 = time.perf_counter()
        g = GoalState(goal_id=f"l1-{i}", goal_text="L1 observe")
        r = ctrl.run_step(g, ProposedAction(action_type="uia_read_window", target_app="workspace", risk_tier=RiskTier.READ_ONLY))
        latencies.append(time.perf_counter() - t0)
        if r.verified:
            passed += 1
    med = statistics.median(latencies)
    p95 = sorted(latencies)[int(0.95 * (len(latencies) - 1))]
    print(f"LEVEL_1_EVAL: {passed}/20 passed | median={med*1000:.1f}ms | p95={p95*1000:.1f}ms | RegisterHotKey={hk_ok}")
    return passed, 20, med, p95


def run_level2_notepad_eval(scratch: Path) -> tuple[int, int, float, float, list[str]]:
    """10 consecutive real notepad.exe GUI runs via ComputerUseController + HMAC tokens."""
    secret = get_or_create_secret(secret_path=scratch / "cu_approval.key")
    ctrl = ComputerUseController(
        db_path=scratch / "l2_state.sqlite",
        allowed_roots=[scratch],
        stop_signal=StopSignal(),
        hmac_secret=secret,
        dry_run=False,
    )
    passed = 0
    latencies: list[float] = []
    failures: list[str] = []

    for i in range(10):
        unique_text = f"FALTU_L2_RUN_{i}_{secrets.token_hex(6)}"
        target = scratch / f"l2_notepad_{i}.txt"
        act = ProposedAction(
            action_type="notepad_gui_write",
            target_app="notepad",
            target_path=str(target),
            payload={"content": unique_text},
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
            task_id="l2-notepad-suite",
            step_id=str(i),
        )
        tok = issue_approval_token(act, secret=secret, ttl_seconds=60)
        t0 = time.perf_counter()
        res = ctrl.run_step(GoalState(goal_id=f"l2-{i}", goal_text=f"Real Notepad run {i}"), act, approval_token=tok)
        dt_s = time.perf_counter() - t0
        latencies.append(dt_s)
        if res.verified:
            passed += 1
        else:
            failures.append(f"run_{i}: {res.reason}")

    ok_chain, chain_msg = ctrl.audit.verify_chain()
    assert ok_chain, f"Audit hash chain failed: {chain_msg}"

    med = statistics.median(latencies)
    p95 = sorted(latencies)[int(0.95 * (len(latencies) - 1))]
    print(f"LEVEL_2_NOTEPAD_EVAL: {passed}/10 passed | median={med:.3f}s | p95={p95:.3f}s | audit={chain_msg}")
    return passed, 10, med, p95, failures


def append_eval_log(l1: tuple[int, int, float, float], l2: tuple[int, int, float, float, list[str]]) -> None:
    log_file = ROOT / "logs" / "dev" / "EVAL_LOG.md"
    today = dt.date.today().isoformat()
    win_ver = f"Windows {platform.release()} ({platform.version()})"
    commit = _git_commit()

    l1_p, l1_n, l1_med, l1_p95 = l1
    l2_p, l2_n, l2_med, l2_p95, l2_fails = l2
    fail_note = "; ".join(l2_fails) if l2_fails else "None"

    lines = [
        f"| {today} | `L1: uia_read_window (20 cycles)` | v0.3.0 | {l1_n} | {l1_p*100//l1_n}% ({l1_p}/{l1_n}) | med {l1_med*1000:.1f}ms / p95 {l1_p95*1000:.1f}ms | {win_ver}, commit `{commit}` |",
        f"| {today} | `L2: real notepad.exe GUI (10 runs)` | v0.3.0 | {l2_n} | {l2_p*100//l2_n}% ({l2_p}/{l2_n}) | med {l2_med:.3f}s / p95 {l2_p95:.3f}s | Failures: {fail_note}; {win_ver}, commit `{commit}` |",
    ]
    existing = log_file.read_text(encoding="utf-8").rstrip()
    log_file.write_text(existing + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="faltu_cu_eval_", ignore_cleanup_errors=True) as tmp:
        scratch_dir = Path(tmp)
        l1_res = run_level1_eval(scratch_dir)
        l2_res = run_level2_notepad_eval(scratch_dir)
        append_eval_log(l1_res, l2_res)
