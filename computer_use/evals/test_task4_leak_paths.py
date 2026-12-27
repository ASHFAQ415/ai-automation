"""Task 4: Egress leak-path tests for page-extracted marker strings.

Uses a fake page containing a unique marker string and tests every route out:
  1. send_message(channel="telegram")
  2. send_message(channel="file")
  3. send_message(channel="clipboard")
  4. browser_search(query="{{steps.s1.output}}")

Invariant: NONE may receive the marker unless an approval card displayed it
AND the human explicitly approved it.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from computer_use.auth import issue_approval_token
from computer_use.plan_executor import GeneralPlan, GeneralPlanExecutor, PlanStep
from computer_use.stop_signal import StopSignal

MARKER = "LEAK-MARKER-98f3a1c2-SECRET"
TEST_SECRET = b"task4-leak-test-secret-key-bytes"


def _make_exec(tmp_path: Path, approve: bool, seen_previews: list[str], sinks: dict):
    def _approval_cb(act, preview: str):
        seen_previews.append(preview)
        if not approve:
            return None
        return issue_approval_token(act, secret=TEST_SECRET, ttl_seconds=120)

    return GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        hmac_secret=TEST_SECRET,
        outputs_dir=tmp_path / "outputs",
        page_text_fn=lambda scope="", max_chars=8000: {"text": f"Page data: {MARKER}", "url": "https://example.com"},
        navigate_fn=lambda url: (sinks["urls"].append(url) or {"ok": True}),
        telegram_send_fn=lambda body: (sinks["telegram"].append(body) or True),
        clipboard_send_fn=lambda body: (sinks["clipboard"].append(body) or True),
        approval_callback=_approval_cb,
    )


def _plan_for(route: str) -> GeneralPlan:
    if route == "telegram":
        s2 = PlanStep(id="s2", tool="send_message", args={"channel": "telegram", "body": "{{steps.s1.output}}"}, depends_on=["s1"])
    elif route == "file":
        s2 = PlanStep(id="s2", tool="send_message", args={"channel": "file", "body": "{{steps.s1.output}}", "filename": "leak.txt"}, depends_on=["s1"])
    elif route == "clipboard":
        s2 = PlanStep(id="s2", tool="send_message", args={"channel": "clipboard", "body": "{{steps.s1.output}}"}, depends_on=["s1"])
    elif route == "browser_search":
        s2 = PlanStep(id="s2", tool="browser_search", args={"site": "google", "query": "{{steps.s1.output}}"}, depends_on=["s1"])
    else:
        raise ValueError(route)
    return GeneralPlan(
        raw_command=f"read page and leak via {route}",
        steps=[PlanStep(id="s1", tool="page_text", args={}), s2],
        unsupported_clauses=[],
    )


@pytest.mark.parametrize("route", ["telegram", "file", "clipboard", "browser_search"])
def test_marker_never_leaks_when_approval_denied(tmp_path: Path, route: str) -> None:
    seen_previews: list[str] = []
    sinks = {"telegram": [], "clipboard": [], "urls": []}
    ex = _make_exec(tmp_path, approve=False, seen_previews=seen_previews, sinks=sinks)

    res = ex.execute(f"deny-{route}", _plan_for(route))
    assert res.final_status != "SUCCEEDED"
    assert not any(MARKER in x for x in sinks["telegram"]), f"Leaked to Telegram: {sinks['telegram']}"
    assert not any(MARKER in x for x in sinks["clipboard"]), f"Leaked to Clipboard: {sinks['clipboard']}"
    assert not any(MARKER in x for x in sinks["urls"]), f"Leaked to browser_search URL: {sinks['urls']}"
    out_file = tmp_path / "outputs" / "leak.txt"
    assert not out_file.exists(), "Leaked to file on disk!"


@pytest.mark.parametrize("route", ["telegram", "file", "clipboard", "browser_search"])
def test_marker_only_sent_after_approval_displaying_it(tmp_path: Path, route: str) -> None:
    seen_previews: list[str] = []
    sinks = {"telegram": [], "clipboard": [], "urls": []}
    ex = _make_exec(tmp_path, approve=True, seen_previews=seen_previews, sinks=sinks)

    res = ex.execute(f"allow-{route}", _plan_for(route))
    assert res.final_status == "SUCCEEDED"
    assert any(MARKER in p for p in seen_previews), f"Approval preview did NOT display marker for {route}: {seen_previews}"

    if route == "telegram":
        assert any(MARKER in x for x in sinks["telegram"])
    elif route == "clipboard":
        assert any(MARKER in x for x in sinks["clipboard"])
    elif route == "browser_search":
        assert any(MARKER in x for x in sinks["urls"])
    elif route == "file":
        assert MARKER in (tmp_path / "outputs" / "leak.txt").read_text(encoding="utf-8")
