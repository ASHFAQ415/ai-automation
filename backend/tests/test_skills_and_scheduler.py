"""Phase 3 & Phase 3.5 Verification: Skills Memory & Automation Scheduler.

Validates:
- Parameterized non-eval template interpolation
- Side-effect inheritance across multi-step skills
- Deterministic workflow replay
- Scheduler execution idempotency and restart survival
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from app.blocks import SideEffect
from app.database import AsyncSessionLocal, init_db
from app.models import Lead
from app.services.scheduler import execute_weekly_lead_report, is_slot_already_executed
from app.services.skill_service import (
    compute_max_side_effect,
    resolve_template_value,
    skill_service,
)


def test_template_resolver_non_eval():
    """Verify safe template placeholder resolution without eval."""
    context = {
        "params": {"days": 14, "top_n": 5, "client_name": "Ashfaq Enterprises"},
        "steps": [
            {"step": 0, "output": {"count": 3, "total_value": 150000}},
            {"step": 1, "output": {"invoice_id": "INV-2026-00042"}},
        ],
    }

    # 1. Exact numeric replacement preserves type
    assert resolve_template_value("{{params.days}}", context) == 14
    assert resolve_template_value("{{steps[0].output.count}}", context) == 3

    # 2. Embedded string replacement
    template_str = "Report for {{params.client_name}}: {{steps[0].output.count}} leads found."
    resolved_str = resolve_template_value(template_str, context)
    assert resolved_str == "Report for Ashfaq Enterprises: 3 leads found."

    # 3. Recursive dict resolution
    template_dict = {
        "days": "{{params.days}}",
        "description": "Invoice for {{params.client_name}}",
        "nested": {"count": "{{steps[0].output.count}}"},
    }
    resolved_dict = resolve_template_value(template_dict, context)
    assert resolved_dict["days"] == 14
    assert resolved_dict["description"] == "Invoice for Ashfaq Enterprises"
    assert resolved_dict["nested"]["count"] == 3


def test_side_effect_inheritance():
    """Verify workflow inherits highest severity from constituent blocks."""
    # 1. All READ blocks
    read_steps = [
        {"block": "query_leads", "input": {"limit": 5}},
        {"block": "get_telemetry", "input": {"period_days": 7}},
    ]
    assert compute_max_side_effect(read_steps) == SideEffect.READ

    # 2. Includes WRITE block
    write_steps = [
        {"block": "query_leads", "input": {"limit": 5}},
        {"block": "create_lead", "input": {"name": "Test", "requirement": "Test"}},
    ]
    assert compute_max_side_effect(write_steps) == SideEffect.WRITE

    # 3. Includes IRREVERSIBLE block
    dangerous_steps = [
        {"block": "query_leads", "input": {"limit": 5}},
        {"block": "trigger_build", "input": {"lead_id": 1}},
    ]
    assert compute_max_side_effect(dangerous_steps) == SideEffect.IRREVERSIBLE


@pytest.mark.asyncio
async def test_skill_persistence_and_deterministic_execution():
    """Verify defining, persisting, and executing a multi-step parameterized skill."""
    await init_db()

    # Seed test lead
    async with AsyncSessionLocal() as db:
        lead = Lead(
            name="Skill Replay Lead",
            company="Global Replay Corp",
            requirement="Full accounting automation",
            budget="100,000",
            score=95,
            temperature="HOT",
            status="NEW",
        )
        db.add(lead)
        await db.commit()
        await db.refresh(lead)

    # Define parameterized skill: Step 1 (digest) -> Step 2 (daily brief)
    skill_def = await skill_service.save_skill(
        name="test_executive_pipeline_report",
        title="Executive Pipeline Report",
        description="Generates lead digest and daily operational metrics",
        params_schema={"days": {"type": "int", "default": 7}, "top_n": {"type": "int", "default": 3}},
        trigger_pattern=r"\b(pipeline report|executive digest)\b",
        steps=[
            {"block": "lead_digest", "input": {"days": "{{params.days}}", "top_n": "{{params.top_n}}"}},
            {"block": "get_daily_brief", "input": {}},
        ],
    )

    assert skill_def.name == "test_executive_pipeline_report"
    assert skill_def.max_side_effect == "read"

    # Match skill by utterance
    matched = await skill_service.find_matching_skill("Please run the executive digest for me")
    assert matched is not None
    assert matched.name == "test_executive_pipeline_report"

    # Execute skill deterministically
    exec_result = await skill_service.execute_skill(matched, inputs={"days": 14, "top_n": 2})
    assert exec_result["success"] is True
    assert exec_result["steps_completed"] == 2
    assert "Daily Operations Brief" in exec_result["final_output"]["summary"]


@pytest.mark.asyncio
async def test_scheduler_weekly_report_idempotency_and_catchup():
    """Verify scheduler executes slot once and rejects duplicate triggers on restart."""
    await init_db()

    import uuid
    test_slot = f"test_weekly_report_{uuid.uuid4().hex[:8]}"

    # 1. First execution on fresh slot succeeds
    with patch("app.services.telegram_bot.send_tg_message", new=AsyncMock(return_value=True)):
        res1 = await execute_weekly_lead_report(force=False, custom_slot=test_slot)
        assert res1["status"] == "completed"
        assert res1["slot"] == test_slot

        # Slot key must be recorded in DB
        assert await is_slot_already_executed(test_slot) is True

        # 2. Second execution on same slot detects duplicate and skips
        res2 = await execute_weekly_lead_report(force=False, custom_slot=test_slot)
        assert res2["status"] == "already_executed"
        assert res2["slot"] == test_slot
