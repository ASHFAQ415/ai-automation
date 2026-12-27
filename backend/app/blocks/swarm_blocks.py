"""AutoGPT-inspired typed Swarm Orchestration Blocks for F.A.L.T.U.

Empowers IntelligenceDot and other coordinator dots to shortlist and
sequentially execute specialist dots one-by-one with isolated context boundaries.
"""
from __future__ import annotations

import logging
from typing import Any, ClassVar, Type

from pydantic import BaseModel, ConfigDict, Field

from app.blocks._base import Block, BlockCategory, BlockInput, BlockOutput, SideEffect, register_block
from app.services.intelligence.swarm_orchestrator import swarm_orchestrator

logger = logging.getLogger("blocks.swarm")


# ---------------------------------------------------------------------------
# 1. Shortlist Swarm Dots Block
# ---------------------------------------------------------------------------

class ShortlistSwarmDotsInput(BlockInput):
    """Input for decomposing a goal into an ordered sequence of specialist dots."""
    task: str = Field(..., min_length=3, description="The user task, deliverable, or goal to decompose")
    max_dots: int = Field(default=5, ge=1, le=8, description="Maximum number of specialist dots to shortlist")


class ShortlistSwarmDotsOutput(BlockOutput):
    """Output containing the planned multi-dot sequential pipeline."""
    task_goal: str
    rationale: str
    total_steps: int
    steps: list[dict[str, Any]]


@register_block
class ShortlistSwarmDotsBlock(Block):
    """Block to decompose any task into a tailored, minimal pipeline of specialist dots."""

    id: ClassVar[str] = "shortlist_swarm_dots"
    name: ClassVar[str] = "Shortlist Swarm Dots"
    description: ClassVar[str] = (
        "Decompose a complex task into an ordered sequence of specialist dots with distinct subtasks "
        "and expected deliverables, protecting compact LLMs from context overflow."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CONTROL
    input_schema: ClassVar[Type[BaseModel]] = ShortlistSwarmDotsInput
    output_schema: ClassVar[Type[BaseModel]] = ShortlistSwarmDotsOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 15.0

    async def run(self, input_data: ShortlistSwarmDotsInput) -> ShortlistSwarmDotsOutput:
        pipeline = swarm_orchestrator.shortlist_dots(task=input_data.task, max_dots=input_data.max_dots)
        steps_dicts = [
            {
                "step": s.step_number,
                "dot_name": s.dot_name,
                "dot_title": s.dot_title,
                "purpose": s.subtask_purpose,
                "expected_artifact": s.expected_artifact,
            }
            for s in pipeline.steps
        ]
        return ShortlistSwarmDotsOutput(
            task_goal=pipeline.user_goal,
            rationale=pipeline.rationale,
            total_steps=pipeline.total_steps,
            steps=steps_dicts,
        )

    def test_input(self) -> ShortlistSwarmDotsInput:
        return ShortlistSwarmDotsInput(task="Build a login page with auth and database", max_dots=4)


# ---------------------------------------------------------------------------
# 2. Orchestrate Dot Pipeline Block
# ---------------------------------------------------------------------------

class OrchestrateDotPipelineInput(BlockInput):
    """Input to execute a complete sequential pipeline across specialist dots."""
    task: str = Field(..., min_length=3, description="The high-level goal to execute end-to-end")
    max_dots: int = Field(default=5, ge=1, le=8, description="Maximum number of specialist dots to execute")


class OrchestrateDotPipelineOutput(BlockOutput):
    """Result of running the sequential multi-dot pipeline."""
    success: bool
    task_goal: str
    completed_steps: int
    total_duration_s: float
    briefing: str
    step_logs: list[str]


@register_block
class OrchestrateDotPipelineBlock(Block):
    """Block to execute a shortlisted sequence of specialist dots one-by-one."""

    id: ClassVar[str] = "orchestrate_dot_pipeline"
    name: ClassVar[str] = "Orchestrate Dot Pipeline"
    description: ClassVar[str] = (
        "Executes a task across shortlisted specialist dots sequentially (one-by-one), "
        "condensing intermediate outputs between steps so local/small LLMs never hallucinate."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CONTROL
    input_schema: ClassVar[Type[BaseModel]] = OrchestrateDotPipelineInput
    output_schema: ClassVar[Type[BaseModel]] = OrchestrateDotPipelineOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 180.0

    async def run(self, input_data: OrchestrateDotPipelineInput) -> OrchestrateDotPipelineOutput:
        result = await swarm_orchestrator.execute_sequential_swarm(
            task=input_data.task,
        )
        return OrchestrateDotPipelineOutput(
            success=result.success,
            task_goal=result.user_goal,
            completed_steps=result.completed_steps,
            total_duration_s=result.total_duration_s,
            briefing=result.final_output,
            step_logs=result.step_logs,
        )

    def test_input(self) -> OrchestrateDotPipelineInput:
        return OrchestrateDotPipelineInput(task="Audit backend code security", max_dots=3)

