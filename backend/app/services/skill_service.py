"""Skills Memory Engine: Parameterized Workflow Learning & Execution.

Implements Phase 3:
- Parameterized workflow templates with safe non-eval variable interpolation
- Step-by-step deterministic replay through BlockRegistry without LLM hallucination
- Side-effect inheritance (skill inherits maximum severity of its constituent blocks)
- Intent matching for direct workflow execution
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blocks import BlockRegistry, BlockStatus, SideEffect
from app.database import AsyncSessionLocal
from app.models import AgentSkill

logger = logging.getLogger("skill_service")

# Regex matching template placeholders like {{days}} or {{steps[0].lead_count}}
TEMPLATE_PATTERN = re.compile(r"\{\{([a-zA-Z0-9_.\[\]]+)\}\}")


def resolve_template_value(template: Any, context: dict[str, Any]) -> Any:
    """Recursively resolve template variables in strings, lists, or dicts without eval."""
    if isinstance(template, str):
        # Exact single placeholder match: preserve original data type (e.g. int, float)
        exact_match = re.fullmatch(r"\{\{([a-zA-Z0-9_.\[\]]+)\}\}", template.strip())
        if exact_match:
            path = exact_match.group(1)
            val = _lookup_path(path, context)
            return val if val is not None else template

        # Embedded string interpolation
        def _repl(m: re.Match[str]) -> str:
            path = m.group(1)
            val = _lookup_path(path, context)
            return str(val) if val is not None else m.group(0)

        return TEMPLATE_PATTERN.sub(_repl, template)

    elif isinstance(template, dict):
        return {k: resolve_template_value(v, context) for k, v in template.items()}
    elif isinstance(template, list):
        return [resolve_template_value(elem, context) for elem in template]
    return template


def _lookup_path(path: str, context: dict[str, Any]) -> Any:
    """Safe lookup for nested dict keys and list indexes: e.g. steps[0].output.lead_count."""
    # Convert steps[0] into steps.0 for uniform dot-split
    normalized = re.sub(r"\[(\d+)\]", r".\1", path)
    tokens = normalized.split(".")

    cur: Any = context
    for tok in tokens:
        if isinstance(cur, dict):
            if tok in cur:
                cur = cur[tok]
            else:
                return None
        elif isinstance(cur, (list, tuple)):
            try:
                idx = int(tok)
                if 0 <= idx < len(cur):
                    cur = cur[idx]
                else:
                    return None
            except ValueError:
                return None
        else:
            return None
    return cur


def compute_max_side_effect(steps: list[dict[str, Any]]) -> SideEffect:
    """Calculate inherited safety classification across all blocks in a workflow."""
    levels = {SideEffect.READ: 1, SideEffect.WRITE: 2, SideEffect.IRREVERSIBLE: 3}
    highest = SideEffect.READ

    for step in steps:
        block_id = step.get("block", "")
        block = BlockRegistry.get(block_id)
        if block:
            eff = getattr(block, "side_effect", SideEffect.READ)
            if levels.get(eff, 1) > levels.get(highest, 1):
                highest = eff

    return highest


class SkillService:
    """Manages skill persistence, discovery, and deterministic execution."""

    @staticmethod
    async def save_skill(
        name: str,
        title: str,
        description: str,
        steps: list[dict[str, Any]],
        params_schema: Optional[dict[str, Any]] = None,
        trigger_pattern: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> AgentSkill:
        """Register or update a parameterized skill in database."""
        # 1. Validate every block exists in BlockRegistry
        for idx, step in enumerate(steps):
            b_id = step.get("block")
            if not b_id or not BlockRegistry.get(b_id):
                raise ValueError(f"Step {idx}: Block '{b_id}' is not registered in BlockRegistry")

        max_effect = compute_max_side_effect(steps)
        params_json = json.dumps(params_schema or {})
        steps_json = json.dumps(steps)

        async def _save(session: AsyncSession) -> AgentSkill:
            res = await session.execute(select(AgentSkill).where(AgentSkill.name == name))
            skill = res.scalar_one_or_none()
            if skill:
                skill.title = title
                skill.description = description
                skill.trigger_pattern = trigger_pattern
                skill.params_schema = params_json
                skill.steps_json = steps_json
                skill.max_side_effect = max_effect.value
            else:
                skill = AgentSkill(
                    name=name,
                    title=title,
                    description=description,
                    trigger_pattern=trigger_pattern,
                    params_schema=params_json,
                    steps_json=steps_json,
                    max_side_effect=max_effect.value,
                )
                session.add(skill)
            await session.commit()
            await session.refresh(skill)
            return skill

        if db:
            return await _save(db)
        else:
            async with AsyncSessionLocal() as session:
                return await _save(session)

    @staticmethod
    async def get_skill(name: str, db: Optional[AsyncSession] = None) -> Optional[AgentSkill]:
        """Fetch a skill by unique name."""
        async def _get(session: AsyncSession) -> Optional[AgentSkill]:
            res = await session.execute(select(AgentSkill).where(AgentSkill.name == name))
            return res.scalar_one_or_none()

        if db:
            return await _get(db)
        else:
            async with AsyncSessionLocal() as session:
                return await _get(session)

    @staticmethod
    async def find_matching_skill(utterance: str, db: Optional[AsyncSession] = None) -> Optional[AgentSkill]:
        """Match utterance against trigger patterns of registered skills."""
        async def _find(session: AsyncSession) -> Optional[AgentSkill]:
            res = await session.execute(select(AgentSkill))
            skills = res.scalars().all()
            clean = utterance.strip().lower()

            for s in skills:
                # 1. Exact name match
                if s.name.lower() in clean:
                    return s
                # 2. Regex trigger pattern match
                if s.trigger_pattern:
                    try:
                        if re.search(s.trigger_pattern, clean, re.IGNORECASE):
                            return s
                    except Exception:
                        pass
            return None

        if db:
            return await _find(db)
        else:
            async with AsyncSessionLocal() as session:
                return await _find(session)

    @staticmethod
    async def execute_skill(
        skill: AgentSkill,
        inputs: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Execute all steps of a skill deterministically with parameter interpolation."""
        steps: list[dict[str, Any]] = json.loads(skill.steps_json)
        params: dict[str, Any] = inputs or {}

        # Default params from schema if not provided
        schema: dict[str, Any] = json.loads(skill.params_schema or "{}")
        for p_name, p_meta in schema.items():
            if p_name not in params and "default" in p_meta:
                params[p_name] = p_meta["default"]

        context: dict[str, Any] = {
            "params": params,
            "steps": [],
        }

        # Step-by-step execution
        for step_idx, step_def in enumerate(steps):
            block_id = step_def["block"]
            raw_input_template = step_def.get("input", {})

            # Interpolate parameters and previous step outputs
            resolved_input = resolve_template_value(raw_input_template, context)

            logger.info("Executing Skill '%s' Step %d: Block '%s'", skill.name, step_idx, block_id)
            res = await BlockRegistry.execute(block_id, resolved_input, step=step_idx)

            step_record = {
                "step": step_idx,
                "block": block_id,
                "status": res.status.value,
                "output": res.output,
                "error": res.error,
            }
            context["steps"].append(step_record)

            if res.status != BlockStatus.COMPLETED:
                return {
                    "success": False,
                    "skill_name": skill.name,
                    "failed_step": step_idx,
                    "error": res.error or f"Block '{block_id}' failed",
                    "execution_log": context["steps"],
                }

        return {
            "success": True,
            "skill_name": skill.name,
            "steps_completed": len(steps),
            "final_output": context["steps"][-1]["output"] if context["steps"] else {},
            "execution_log": context["steps"],
        }


# Global singleton skill service
skill_service = SkillService()
