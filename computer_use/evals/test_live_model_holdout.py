"""Holdout live_model suite (10 brand-new unseen phrasings, never tuned against)."""
from __future__ import annotations

import pytest

from computer_use.plan_executor import validate_plan
from computer_use.planner import plan_general_command

HOLDOUT_PHRASINGS = [
    ("read the headlines on this page and save them to headlines.txt", False),
    ("check my current tab and send me the key points on Telegram", False),
    ("ask the intelligence dot for a quick summary of our system", False),
    ("open github and search for fastapi middleware", False),
    ("copy all hyperlinks from this page to my clipboard", False),
    ("grab the main text from this tab and email me a digest", True),
    ("search google for best mechanical keyboards under 3000 and WhatsApp me the list", True),
    ("extract visible text from this page and save a 5-bullet summary to digest.txt", False),
    ("ask the lead dot what new leads we should prioritize", False),
    ("find python remote internships on google and send the top links on Telegram", False),
]


@pytest.mark.live_model
@pytest.mark.parametrize("command,expect_unsupported", HOLDOUT_PHRASINGS)
def test_live_model_holdout_plan(command: str, expect_unsupported: bool) -> None:
    plan = plan_general_command(command)
    ok, msg, _ordered = validate_plan(plan)
    assert ok is True, f"Invalid holdout plan for {command!r}: {msg} | plan={plan}"
    if expect_unsupported:
        has_unsup_ch = any(
            s.tool == "send_message" and str(s.args.get("channel", "")).lower() in ("whatsapp", "email")
            for s in plan.steps
        )
        assert plan.unsupported_clauses or has_unsup_ch, f"Expected unsupported notice for {command!r}: {plan}"
