"""Step 3d — live_model pytest suite (~20 unseen phrasings against local Ollama qwen3:4b).

Excluded from hermetic CI runs. Run manually with:
    backend\\.venv\\Scripts\\python.exe -m pytest computer_use/evals/test_live_model_general.py -m live_model -v -s
"""
from __future__ import annotations

import pytest

from computer_use.plan_executor import validate_plan
from computer_use.planner import plan_general_command

UNSEEN_PHRASINGS = [
    ("find walk-in drives in Hyderabad and send me the list on Telegram", False),
    ("open flipkart, find the cheapest 8GB RAM laptop, save the top 5 to a file", False),
    ("search the latest GATE 2027 notification and message me a summary", False),
    ("read the current page headings and copy them to clipboard", False),
    ("list all links on this page and save them to links.txt", False),
    ("extract visible text from this article and summarize it for me on telegram", False),
    ("ask the researcher dot about FastAPI lifespan events", False),
    ("ask the career dot for remote Python jobs", False),
    ("ask the ops dot for a status summary", False),
    ("send the results to WhatsApp", True),
    ("search Python tutorials and email it to me", True),
    ("open google and search for Hyderabad metro timings", False),
    ("take the text on this page, turn it into bullet points, save to notes.txt", False),
    ("grab the links on this page and send them to Telegram", False),
    ("summarize this tab and put the summary on my clipboard", False),
    ("look up NVIDIA RTX 3050 specs on google and save a short summary to rtx.txt", False),
    ("find AI internship news and message me a concise list on Telegram", False),
    ("read the active tab and email the bullet summary", True),
    ("search wikipedia for Turing machine and copy the summary", False),
    ("open youtube and search for lo-fi beats and send the results to WhatsApp", True),
]


@pytest.mark.live_model
@pytest.mark.parametrize("command,expect_unsupported", UNSEEN_PHRASINGS)
def test_live_model_generates_valid_plan(command: str, expect_unsupported: bool) -> None:
    plan = plan_general_command(command)
    ok, msg, _ordered = validate_plan(plan)
    assert ok is True, f"Invalid plan for {command!r}: {msg} | plan={plan}"
    if expect_unsupported:
        # Either explicitly listed in unsupported_clauses or routed to an unsupported send_message channel
        has_unsup_ch = any(
            s.tool == "send_message" and str(s.args.get("channel", "")).lower() in ("whatsapp", "email")
            for s in plan.steps
        )
        assert plan.unsupported_clauses or has_unsup_ch, f"Expected unsupported notice for {command!r}: {plan}"
