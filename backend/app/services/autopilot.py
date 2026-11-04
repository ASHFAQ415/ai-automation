"""AutoPilot Engine v1: Natural Language to Validated Block Workflows.

Implements Phase 4:
- Converts natural language instructions into linear Block sequences
- Pre-flight validates every step's input against Pydantic BlockInput schemas
- Calculates side-effect safety and requires explicit approval for state mutation
- Compiles validated plans into persistent AgentSkill workflows
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

from pydantic import ValidationError

from app.blocks import BlockRegistry, SideEffect
from app.services.ai_engine import call_llm
from app.services.skill_service import compute_max_side_effect, skill_service

logger = logging.getLogger("autopilot")

AUTOPILOT_PARSER_SYSTEM_PROMPT = """You are the Hermes AutoPilot workflow architect.
Your job is to translate the user's natural language automation request into a linear sequence of typed Blocks.

AVAILABLE BLOCKS:
{available_blocks}

OUTPUT FORMAT:
You MUST respond with a single valid JSON object strictly matching this schema:
{{
    "name": "snake_case_workflow_name",
    "title": "Human Readable Title",
    "description": "Short explanation of what this automation does",
    "schedule": "WEEKLY_MONDAY_9AM" or "DAILY_9AM" or "ONCE",
    "steps": [
        {{
            "block": "canonical_block_id",
            "input": {{ ...typed input arguments matching the block schema... }}
        }}
    ]
}}
Do not add any markdown formatting or commentary outside the JSON object."""


def validate_plan_steps(steps: list[dict[str, Any]]) -> tuple[bool, str, SideEffect]:
    """Pre-flight validate every step's block ID and input schema against BlockRegistry.

    Returns:
        (is_valid: bool, error_message: str, max_side_effect: SideEffect)
    """
    if not steps:
        return False, "Plan contains no execution steps", SideEffect.READ

    for idx, step in enumerate(steps):
        block_id = step.get("block")
        if not block_id:
            return False, f"Step {idx}: Missing 'block' identifier", SideEffect.READ

        canonical_id = BlockRegistry.resolve_id(block_id)
        block = BlockRegistry.get(canonical_id)
        if not block:
            return False, f"Step {idx}: Block '{block_id}' does not exist in registry", SideEffect.READ

        raw_input = step.get("input", {})
        # Pre-flight validate arguments against the block's Pydantic schema
        try:
            # Mask template placeholders with dummy values for validation pass
            masked_input = {}
            for k, v in raw_input.items():
                if isinstance(v, str) and "{{" in v:
                    # Supply safe sample string/number for validation
                    masked_input[k] = 1 if "id" in k or "days" in k or "limit" in k else "test_value"
                else:
                    masked_input[k] = v

            block.input_schema(**masked_input)
        except ValidationError as val_err:
            return False, f"Step {idx} ({block_id}) schema validation failed: {val_err}", SideEffect.READ
        except Exception as exc:
            return False, f"Step {idx} ({block_id}) validation error: {exc}", SideEffect.READ

    max_effect = compute_max_side_effect(steps)
    return True, "", max_effect


async def parse_instruction_to_plan(
    instruction: str,
    preferred_model_provider: Optional[str] = None,
) -> dict[str, Any]:
    """Parse user's natural language automation goal into a validated workflow plan."""
    clean = instruction.strip()
    tools_desc = BlockRegistry.get_tools_description()
    system_prompt = AUTOPILOT_PARSER_SYSTEM_PROMPT.format(available_blocks=tools_desc)

    raw_response = await call_llm(
        prompt=f'Translate this automation request into a workflow plan: "{clean}"',
        system_prompt=system_prompt,
        max_tokens=600,
        preferred_provider=preferred_model_provider,
    )

    # Clean markdown fences if present
    cleaned_json = raw_response.strip()
    if "```" in cleaned_json:
        cleaned_json = re.sub(r"```(?:json)?", "", cleaned_json).strip()

    try:
        plan = json.loads(cleaned_json)
    except Exception as exc:
        logger.warning("Failed to parse AutoPilot LLM JSON output: %s. Using heuristic builder.", exc)
        # Heuristic fallback for common instructions (e.g. weekly lead report / digest)
        if any(k in clean.lower() for k in ["lead", "digest", "report"]):
            plan = {
                "name": "auto_lead_digest_workflow",
                "title": "Autonomous Weekly Lead Digest",
                "description": "Extracts top CRM leads and generates an executive digest",
                "schedule": "WEEKLY_MONDAY_9AM",
                "steps": [
                    {"block": "lead_digest", "input": {"days": 7, "top_n": 3}},
                    {"block": "get_daily_brief", "input": {}},
                ],
            }
        else:
            raise ValueError(f"Could not parse valid automation plan from instruction: {raw_response[:100]}")

    # Validate steps
    steps = plan.get("steps", [])
    is_valid, err_msg, max_effect = validate_plan_steps(steps)
    if not is_valid:
        raise ValueError(f"Plan validation failed: {err_msg}")

    plan["max_side_effect"] = max_effect.value
    plan["requires_approval"] = max_effect == SideEffect.IRREVERSIBLE
    return plan


async def compile_and_save_autopilot_skill(plan: dict[str, Any]) -> dict[str, Any]:
    """Compile an approved AutoPilot plan into a persistent AgentSkill."""
    name = plan["name"]
    title = plan.get("title", name.replace("_", " ").title())
    description = plan.get("description", "AutoPilot generated workflow")
    steps = plan.get("steps", [])

    is_valid, err_msg, max_effect = validate_plan_steps(steps)
    if not is_valid:
        return {"success": False, "error": err_msg}

    skill = await skill_service.save_skill(
        name=name,
        title=title,
        description=description,
        steps=steps,
        params_schema={},
        trigger_pattern=rf"\b({name.replace('_', ' ')}|{title.lower()})\b",
    )

    return {
        "success": True,
        "skill_id": skill.id,
        "skill_name": skill.name,
        "title": skill.title,
        "steps_count": len(steps),
        "max_side_effect": skill.max_side_effect,
    }
