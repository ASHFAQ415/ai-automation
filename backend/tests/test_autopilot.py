"""Phase 4 Verification: AutoPilot v1 (Natural Language to Validated Workflows).

Verifies:
- Linear Block plan parsing
- Strict pre-flight input schema validation
- Side-effect approval flagging
- Compilation into persistent AgentSkill and deterministic execution
"""
from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, patch

from app.blocks import SideEffect
from app.database import init_db
from app.services.autopilot import (
    compile_and_save_autopilot_skill,
    parse_instruction_to_plan,
    validate_plan_steps,
)
from app.services.skill_service import skill_service


def test_validate_plan_steps_valid_and_invalid():
    """Verify pre-flight validation catches schema errors and non-existent blocks."""
    # 1. Valid plan
    valid_steps = [
        {"block": "query_leads", "input": {"limit": 5, "status": "HOT"}},
        {"block": "get_daily_brief", "input": {}},
    ]
    is_valid, err, side_effect = validate_plan_steps(valid_steps)
    assert is_valid is True
    assert err == ""
    assert side_effect == SideEffect.READ

    # 2. Non-existent block
    invalid_block_steps = [
        {"block": "non_existent_fake_block", "input": {}},
    ]
    is_valid, err, _ = validate_plan_steps(invalid_block_steps)
    assert is_valid is False
    assert "does not exist in registry" in err

    # 3. Invalid schema arguments (hallucinated extra parameter forbidden by BlockInput)
    bad_schema_steps = [
        {"block": "query_leads", "input": {"limit": 5, "hallucinated_param_xyz": 123}},
    ]
    is_valid, err, _ = validate_plan_steps(bad_schema_steps)
    assert is_valid is False
    assert "validation failed" in err


def test_validate_plan_flags_irreversible_blocks():
    """Verify plans containing irreversible blocks are correctly tagged for user approval."""
    risky_steps = [
        {"block": "query_leads", "input": {"limit": 3}},
        {"block": "trigger_build", "input": {"lead_id": 10}},
    ]
    is_valid, err, side_effect = validate_plan_steps(risky_steps)
    assert is_valid is True
    assert side_effect == SideEffect.IRREVERSIBLE


@pytest.mark.asyncio
async def test_autopilot_parse_and_compile_workflow():
    """Verify natural language to compiled, persistent AgentSkill execution."""
    await init_db()

    mock_llm_json = json.dumps({
        "name": "weekly_lead_and_ops_digest",
        "title": "Weekly Lead and Operations Digest",
        "description": "Weekly automated CRM scan and ops briefing",
        "schedule": "WEEKLY_MONDAY_9AM",
        "steps": [
            {"block": "lead_digest", "input": {"days": 7, "top_n": 3}},
            {"block": "get_daily_brief", "input": {}},
        ],
    })

    with patch("app.services.autopilot.call_llm", new=AsyncMock(return_value=mock_llm_json)):
        plan = await parse_instruction_to_plan(
            instruction="Every Monday summarize new leads and give me a daily brief"
        )
        assert plan["name"] == "weekly_lead_and_ops_digest"
        assert len(plan["steps"]) == 2
        assert plan["requires_approval"] is False
        assert plan["max_side_effect"] == "read"

        # Compile to skill
        compile_res = await compile_and_save_autopilot_skill(plan)
        assert compile_res["success"] is True
        assert compile_res["skill_name"] == "weekly_lead_and_ops_digest"

        # Verify skill is saved in database and can be fetched
        saved_skill = await skill_service.get_skill("weekly_lead_and_ops_digest")
        assert saved_skill is not None
        assert saved_skill.title == "Weekly Lead and Operations Digest"

        # Execute compiled skill
        exec_res = await skill_service.execute_skill(saved_skill)
        assert exec_res["success"] is True
        assert exec_res["steps_completed"] == 2
