"""Step 1 — BUG A regression tests (unknown clauses must NEVER be silently dropped).

Also probes BUG B (duplicate step emission on a single command).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from computer_use.router import parse_multi_step_command, route_user_intent


@pytest.mark.parametrize(
    "command,expected_unsupported_fragment",
    [
        ("search walk-in drives in Hyderabad and send the list to Telegram", "send the list to telegram"),
        ("open google and summarize the results", "summarize the results"),
        ("open linkedin and message every recruiter", "message every recruiter"),
        ("search flipkart for laptop and email me the top 5", "email me the top 5"),
        ("open youtube and play endgame movie", "play endgame movie"),
    ],
)
def test_bug_a_unknown_or_unsupported_clause_is_never_dropped(
    tmp_path: Path, command: str, expected_unsupported_fragment: str
) -> None:
    plan = parse_multi_step_command(command, workspace_root=tmp_path)
    assert plan.has_unsupported is True, f"BUG A: silently dropped clause in {command!r}: {plan}"
    assert any(
        expected_unsupported_fragment in u.lower() for u in plan.unsupported_clauses
    ), f"Expected {expected_unsupported_fragment!r} in unsupported_clauses={plan.unsupported_clauses}"
    # Backwards-compatible router must NOT return a partial plan as if it were complete
    assert route_user_intent(command, workspace_root=tmp_path) is None
    # Status helper must report PARTIAL (when some clauses ran) or UNSUPPORTED (when none did), never SUCCEEDED
    assert plan.final_status in ("PARTIAL", "UNSUPPORTED")
    if plan.supported_steps:
        assert plan.final_status == "PARTIAL"
        assert "Did:" in plan.explanation
        assert "Can't do yet:" in plan.explanation


def test_fully_supported_command_reports_succeeded(tmp_path: Path) -> None:
    plan = parse_multi_step_command("search google for python asyncio", workspace_root=tmp_path)
    assert plan.has_unsupported is False
    assert plan.unsupported_clauses == []
    assert len(plan.supported_steps) == 1
    assert plan.final_status == "SUCCEEDED"
    routed = route_user_intent("search google for python asyncio", workspace_root=tmp_path)
    assert routed is not None
    assert len(routed[0]) == 1


def test_bug_b_probe_single_command_emits_no_duplicate_steps(tmp_path: Path) -> None:
    """Repro probe: a single command must not emit duplicate identical actions."""
    plan = parse_multi_step_command("search google for walk-in drives in Hyderabad", workspace_root=tmp_path)
    keys = [
        (a.action_type, a.target_app, tuple(sorted(a.payload.items())))
        for a in plan.supported_steps
    ]
    assert len(keys) == len(set(keys)), f"BUG B reproduced: duplicate steps emitted: {keys}"
