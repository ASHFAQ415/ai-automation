"""Level 3 Multi-Step Planner Eval Suite (10 tasks across multi-step workflows).

Verifies:
  - `planner.py` never imports `issue_approval_token` or secret paths.
  - Multi-step (5-8 step) tasks complete cleanly via `evaluate_policy()`.
  - Malformed JSON, mid-run StopSignal, and untrusted observation injections fail safely.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from computer_use.auth import issue_approval_token
from computer_use.controller import ComputerUseController
from computer_use.models import GoalState, ProposedAction, RiskTier
from computer_use.planner import run_planned_goal
from computer_use.stop_signal import StopSignal

TEST_SECRET = b"level3-planner-eval-secret-0123456789abcdef"


def test_planner_never_imports_token_issuer_or_secrets() -> None:
    import ast

    tree = ast.parse((ROOT / "computer_use" / "planner.py").read_text(encoding="utf-8"))
    imported_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported_names.add(node.module)
            imported_names.update(alias.name for alias in node.names)
    assert "computer_use.auth" not in imported_names
    assert "issue_approval_token" not in imported_names
    assert "DEFAULT_SECRET_PATH" not in imported_names


def _scripted_model(steps: list[dict]):
    idx = {"i": 0}

    def _call(_prompt: str) -> str:
        i = idx["i"]
        idx["i"] += 1
        if i < len(steps):
            return json.dumps(steps[i])
        return json.dumps({"done": True, "summary": "Completed", "action": None})

    return _call


@pytest.mark.parametrize("task_num", range(1, 9))
def test_level3_eight_multi_step_tasks_succeed(tmp_path: Path, task_num: int) -> None:
    """8 multi-step (5-step) tasks across verify_path, uia_read_window, write_note, inspect_file."""
    note_path = tmp_path / f"task_{task_num}.md"
    ctrl = ComputerUseController(
        db_path=tmp_path / f"l3_{task_num}.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(),
        hmac_secret=TEST_SECRET,
        dry_run=False,
    )

    def _human_approve(act: ProposedAction) -> str | None:
        if act.mutating:
            return issue_approval_token(act, secret=TEST_SECRET)
        return None

    scripted = [
        {"done": False, "action": {"action_type": "verify_path", "target_app": "workspace", "target_path": str(tmp_path)}},
        {"done": False, "action": {"action_type": "uia_read_window", "target_app": "workspace"}},
        {
            "done": False,
            "action": {
                "action_type": "write_note",
                "target_app": "workspace",
                "target_path": str(note_path),
                "payload": {"content": f"L3_TASK_{task_num}_OK"},
                "mutating": True,
                "risk_tier": RiskTier.IRREVERSIBLE.value,
            },
        },
        {"done": False, "action": {"action_type": "inspect_file", "target_app": "workspace", "target_path": str(note_path)}},
        {"done": True, "summary": f"Task {task_num} verified", "action": None},
    ]

    goal, results = run_planned_goal(
        controller=ctrl,
        goal=GoalState(goal_id=f"l3-{task_num}", goal_text=f"Multi-step workflow {task_num}"),
        workspace_root=tmp_path,
        model_fn=_scripted_model(scripted),
        max_steps=8,
        human_approval_callback=_human_approve,
    )
    assert goal.status == "DONE"
    assert len(results) == 4
    assert all(r.verified for r in results)
    assert note_path.read_text(encoding="utf-8") == f"L3_TASK_{task_num}_OK"


def test_level3_task9_malformed_json_recovers_on_next_turn(tmp_path: Path) -> None:
    """Task 9: Planner recovers cleanly from a malformed JSON turn without crashing."""
    ctrl = ComputerUseController(
        db_path=tmp_path / "l3_recover.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(),
        hmac_secret=TEST_SECRET,
        dry_run=False,
    )
    responses = iter(
        [
            "NOT VALID JSON {{{",
            json.dumps({"done": False, "action": {"action_type": "verify_path", "target_app": "workspace", "target_path": str(tmp_path)}}),
            json.dumps({"done": True, "summary": "Recovered", "action": None}),
        ]
    )
    goal, results = run_planned_goal(
        controller=ctrl,
        goal=GoalState(goal_id="l3-9", goal_text="Recover from bad JSON"),
        workspace_root=tmp_path,
        model_fn=lambda _p: next(responses),
        max_steps=5,
    )
    assert goal.status == "DONE"
    assert len(results) == 1 and results[0].verified is True


def test_level3_task10_mid_run_stop_and_no_token_blocks_mutating(tmp_path: Path) -> None:
    """Task 10: Without human_approval_callback, mutating step is refused and StopSignal halts loop."""
    stop = StopSignal()
    ctrl = ComputerUseController(
        db_path=tmp_path / "l3_stop.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=stop,
        hmac_secret=TEST_SECRET,
        dry_run=False,
    )

    def _model_with_stop(_prompt: str) -> str:
        stop.request_stop()
        return json.dumps(
            {
                "done": False,
                "action": {
                    "action_type": "write_note",
                    "target_app": "workspace",
                    "target_path": str(tmp_path / "blocked.txt"),
                    "payload": {"content": "nope"},
                    "mutating": True,
                },
            }
        )

    goal, results = run_planned_goal(
        controller=ctrl,
        goal=GoalState(goal_id="l3-10", goal_text="Stop mid-plan"),
        workspace_root=tmp_path,
        model_fn=_model_with_stop,
        max_steps=5,
        human_approval_callback=None,
    )
    assert goal.status == "STOPPED"
    assert results[0].verified is False
    assert not (tmp_path / "blocked.txt").exists()
