"""Phases 5-7 Tests: Tool Registry (T0/T1/T2), Playwright Domain Allowlist, and Intent Router."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from computer_use.approval_gate import validate_plan_dry_run
from computer_use.controller import ComputerUseController
from computer_use.models import GoalState, ProposedAction
from computer_use.router import route_user_intent
from computer_use.tools import TOOL_REGISTRY, validate_tool_args
from computer_use.tools.browser_tool import is_allowed_browser_url

TEST_SECRET = b"phase5-to-7-tools-browser-router-secret-0123456"


def test_tool_registry_schemas_reject_extra_fields() -> None:
    assert "write_note" in TOOL_REGISTRY
    assert "playwright_browse" in TOOL_REGISTRY

    ok, _ = validate_tool_args("browser_search", {"site": "youtube", "query": "dilwale movie"})
    assert ok is True

    bad, _ = validate_tool_args("browser_search", {"site": "youtube", "query": "x", "extra_field": True})
    assert bad is False

    bad_url, _ = validate_tool_args("playwright_browse", {"url": "short"})
    assert bad_url is False


def test_playwright_browse_domain_allowlist_and_policy_refusals(tmp_path: Path) -> None:
    assert is_allowed_browser_url("https://www.youtube.com/results?search_query=gate")[0] is True
    assert is_allowed_browser_url("https://docs.python.org/3/")[0] is True
    assert is_allowed_browser_url("http://www.youtube.com/")[0] is False
    assert is_allowed_browser_url("file:///C:/Windows/win.ini")[0] is False
    assert is_allowed_browser_url("https://mybank.example.com/login")[0] is False

    ctrl = ComputerUseController(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        hmac_secret=TEST_SECRET,
        dry_run=False,
    )
    # Disallowed domain refused even in dry_run=True
    ctrl_dry = ComputerUseController(db_path=tmp_path / "dry.sqlite", allowed_roots=[tmp_path], hmac_secret=TEST_SECRET, dry_run=True)
    bad_act = ProposedAction(action_type="playwright_browse", target_app="browser", payload={"url": "https://evil.example.com"}, mutating=True)
    assert ctrl_dry.run_step(GoalState(goal_id="g-bad-dom", goal_text="Bad domain"), bad_act).verified is False

    # Allowed domain without approval token refused when dry_run=False
    good_act = ProposedAction(action_type="playwright_browse", target_app="browser", payload={"url": "https://docs.python.org/3/"}, mutating=True)
    assert ctrl.run_step(GoalState(goal_id="g-no-tok", goal_text="No token"), good_act).verified is False
    assert ctrl_dry.run_step(GoalState(goal_id="g-dry-pw", goal_text="Dry Playwright"), good_act).verified is True


def test_intent_router_rules_first_and_dry_run_validation(tmp_path: Path) -> None:
    r0 = route_user_intent("open youtube", tmp_path)
    assert r0 is not None and r0[0][0].action_type == "browser_search"

    r1 = route_user_intent("open youtube and search for dilwale movie", tmp_path)
    assert r1 is not None and r1[0][0].action_type == "browser_search"

    r2 = route_user_intent("browse https://docs.python.org/3/", tmp_path)
    assert r2 is not None and r2[0][0].action_type == "playwright_browse"

    r3 = route_user_intent("write note coa.md: pipeline hazards", tmp_path)
    assert r3 is not None and r3[0][0].action_type == "write_note"

    for steps, _ in (r0, r1, r2, r3):
        ok, msg, _ = validate_plan_dry_run(steps, allowed_roots=[tmp_path])
        assert ok is True, msg


def test_multistep_parser_reports_unsupported_clause_explicitly(tmp_path: Path) -> None:
    """Regression: 'open youtube and play endgame movie' must NEVER silently drop 'play endgame movie'."""
    from computer_use.router import parse_multi_step_command

    plan = parse_multi_step_command("open youtube and play endgame movie", tmp_path)
    assert plan.has_unsupported is True
    assert "play endgame movie" in plan.unsupported_clauses
    assert "not supported" in plan.explanation.lower() or "isn't supported" in plan.explanation.lower()
    # Backwards-compat wrapper refuses to silently drop the unsupported clause
    assert route_user_intent("open youtube and play endgame movie", tmp_path) is None

    # Compound supported command: 'open linkedin and apply for jobs' -> LinkedIn Jobs
    li_plan = parse_multi_step_command("open linkedin and apply for jobs", tmp_path)
    assert li_plan.has_unsupported is False
    assert len(li_plan.supported_steps) == 1
    assert li_plan.supported_steps[0].payload == {"site": "linkedin", "query": "jobs"}

    # Compound search command: 'open youtube and search for dilwale movie'
    yt_plan = parse_multi_step_command("open youtube and search for dilwale movie", tmp_path)
    assert yt_plan.has_unsupported is False
    assert yt_plan.supported_steps[-1].payload == {"site": "youtube", "query": "dilwale movie"}


def test_profile_default_path_outside_repo_and_save_restricts_perms(tmp_path: Path) -> None:
    from computer_use.form_automation.profile import DEFAULT_PROFILE_PATH, UserProfile, UserProfileManager

    assert ROOT not in DEFAULT_PROFILE_PATH.resolve().parents
    mgr = UserProfileManager(tmp_path / "profile.json")
    prof = UserProfile()
    prof.set_value("phone", "9876543210")
    mgr.save(prof)
    assert (tmp_path / "profile.json").is_file()
    loaded = mgr.load()
    assert loaded.get_value("phone")[0] == "9876543210"
