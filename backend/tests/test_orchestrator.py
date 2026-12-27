"""Tests for Stage 3 — Multi-Agent Orchestrator Service.

Covers:
- Dependency resolution & topological sorting
- Cycle detection & unknown dependency handling
- Delivery Desk 4-Dot workflow execution
- Error handling & optional step semantics
"""
from __future__ import annotations

from unittest.mock import AsyncMock
import pytest

from app.database import AsyncSessionLocal, init_db
from app.services.agent_tasks.schemas import TaskResult, TaskStatus
from app.services.orchestrator.orchestrator_service import (
    OrchestratorService,
    topological_sort,
)
from app.services.orchestrator.pilot_workflow import DELIVERY_DESK_STEPS
from app.services.orchestrator.schemas import (
    OrchestrationError,
    OrchestratorStep,
)


def test_topological_sort_respects_dependencies():
    steps = [
        OrchestratorStep(step_id="qa", agent_id="qa", depends_on=["build"]),
        OrchestratorStep(step_id="build", agent_id="build", depends_on=["architect"]),
        OrchestratorStep(step_id="architect", agent_id="architect", depends_on=["research"]),
        OrchestratorStep(step_id="research", agent_id="researcher", depends_on=[]),
    ]
    ordered = topological_sort(steps)
    ids = [s.step_id for s in ordered]
    assert ids == ["research", "architect", "build", "qa"]


def test_cycle_detection_raises():
    steps = [
        OrchestratorStep(step_id="step_a", agent_id="researcher", depends_on=["step_b"]),
        OrchestratorStep(step_id="step_b", agent_id="architect", depends_on=["step_a"]),
    ]
    with pytest.raises(OrchestrationError, match="cycle"):
        topological_sort(steps)


def test_unknown_dependency_raises():
    steps = [
        OrchestratorStep(step_id="step_a", agent_id="researcher", depends_on=["ghost_step"]),
    ]
    with pytest.raises(OrchestrationError, match="unknown step"):
        topological_sort(steps)


@pytest.mark.asyncio
async def test_pilot_workflow_runs_all_steps(monkeypatch):
    """Verify that all 4 delivery desk steps execute in sequence with state passed forward."""
    await init_db()

    executed_dots = []

    async def mock_run_dot(dot_id, session_id, prompt):
        executed_dots.append(dot_id)
        return {
            "status": "completed",
            "provider": "mock",
            "model": "qwen3:4b",
            "output": f"Output for {dot_id}",
            "result_ref": f"ref_{dot_id}",
        }

    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run_dot)

    service = OrchestratorService()
    async with AsyncSessionLocal() as session:
        res = await service.run_pipeline("delivery_proj_42", DELIVERY_DESK_STEPS, session)

    assert res.success is True
    assert res.failed_step is None
    assert executed_dots == ["researcher", "architect", "build", "qa"]
    assert set(res.results.keys()) == {"research", "architect", "build", "qa"}
    for step_id, task_res in res.results.items():
        assert task_res.status == TaskStatus.completed


@pytest.mark.asyncio
async def test_failed_step_stops_pipeline(monkeypatch):
    """Verify that when a non-optional step fails, subsequent steps are skipped."""
    await init_db()

    async def mock_run_dot(dot_id, session_id, prompt):
        if dot_id == "architect":
            raise RuntimeError("Architecture constraint violation")
        return {
            "status": "completed",
            "provider": "mock",
            "model": "qwen3:4b",
            "output": f"Output for {dot_id}",
        }

    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run_dot)

    service = OrchestratorService()
    async with AsyncSessionLocal() as session:
        res = await service.run_pipeline("fail_proj_1", DELIVERY_DESK_STEPS, session)

    assert res.success is False
    assert res.failed_step == "architect"
    assert "research" in res.results
    assert res.results["research"].status == TaskStatus.completed
    assert res.results["architect"].status == TaskStatus.failed
    assert "build" not in res.results
    assert "qa" not in res.results


@pytest.mark.asyncio
async def test_optional_step_failure_continues_pipeline(monkeypatch):
    """Verify that an optional step failing does not abort the rest of the pipeline."""
    await init_db()

    custom_steps = [
        OrchestratorStep(step_id="step1", agent_id="researcher", depends_on=[]),
        OrchestratorStep(step_id="opt_step", agent_id="cleaner", depends_on=["step1"], optional=True),
        OrchestratorStep(step_id="step2", agent_id="qa", depends_on=["step1"]),
    ]

    async def mock_run_dot(dot_id, session_id, prompt):
        if dot_id == "cleaner":
            raise RuntimeError("Optional cleanup failed")
        return {"status": "completed", "output": f"Output for {dot_id}"}

    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run_dot)

    service = OrchestratorService()
    async with AsyncSessionLocal() as session:
        res = await service.run_pipeline("opt_proj_1", custom_steps, session)

    assert res.success is True
    assert set(res.results.keys()) == {"step1", "opt_step", "step2"}
    assert res.results["opt_step"].status == TaskStatus.failed
    assert res.results["step2"].status == TaskStatus.completed

