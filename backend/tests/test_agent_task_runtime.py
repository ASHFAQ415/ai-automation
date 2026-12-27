"""Tests for Stage 2 — Typed Task Runtime.

Covers:
- Schema validation and defaults
- State machine valid and invalid transitions
- Terminal state detection
- Idempotency key uniqueness
- execute_task DB record creation (via mock run_dot)
"""
from __future__ import annotations

import pytest

from app.services.agent_tasks.schemas import RiskClass, TaskRequest, TaskResult, TaskStatus
from app.services.agent_tasks.state_machine import (
    VALID_TRANSITIONS,
    is_terminal,
    transition,
)


# ── Schema tests ─────────────────────────────────────────────────────────────

def test_task_request_generates_task_id():
    r = TaskRequest(project_id="p1", agent_id="research", objective="Analyse the market")
    assert r.task_id.startswith("task_")
    assert len(r.task_id) > 5


def test_task_request_generates_idempotency_key():
    r = TaskRequest(project_id="p1", agent_id="research", objective="x")
    assert len(r.idempotency_key) == 32  # uuid4().hex


def test_idempotency_key_unique_across_requests():
    r1 = TaskRequest(project_id="p", agent_id="a", objective="x")
    r2 = TaskRequest(project_id="p", agent_id="a", objective="x")
    assert r1.idempotency_key != r2.idempotency_key


def test_task_id_unique_across_requests():
    r1 = TaskRequest(project_id="p", agent_id="a", objective="x")
    r2 = TaskRequest(project_id="p", agent_id="a", objective="x")
    assert r1.task_id != r2.task_id


def test_risk_class_defaults_to_medium():
    r = TaskRequest(project_id="p", agent_id="a", objective="x")
    assert r.risk_class == RiskClass.medium


def test_risk_class_critical_accepted():
    r = TaskRequest(project_id="p", agent_id="a", objective="x", risk_class=RiskClass.critical)
    assert r.risk_class == RiskClass.critical


def test_max_steps_must_be_positive():
    with pytest.raises(Exception):
        TaskRequest(project_id="p", agent_id="a", objective="x", max_steps=0)


def test_deadline_seconds_minimum():
    with pytest.raises(Exception):
        TaskRequest(project_id="p", agent_id="a", objective="x", deadline_seconds=5)


def test_task_result_defaults():
    r = TaskResult(task_id="t1", execution_id="e1", status=TaskStatus.completed, outcome={})
    assert r.artifact_refs == []
    assert r.acceptance_results == []
    assert r.error is None
    assert r.tokens_used == 0


# ── State machine tests ───────────────────────────────────────────────────────

def test_created_to_ready_valid():
    assert transition("created", "ready") == "ready"


def test_ready_to_running_valid():
    assert transition("ready", "running") == "running"


def test_running_to_completed_valid():
    assert transition("running", "completed") == "completed"


def test_running_to_failed_valid():
    assert transition("running", "failed") == "failed"


def test_running_to_waiting_approval_valid():
    assert transition("running", "waiting_approval") == "waiting_approval"


def test_waiting_approval_to_running_valid():
    assert transition("waiting_approval", "running") == "running"


def test_waiting_approval_to_cancelled_valid():
    assert transition("waiting_approval", "cancelled") == "cancelled"


def test_retry_scheduled_to_running_valid():
    assert transition("retry_scheduled", "running") == "running"


def test_retry_scheduled_to_failed_valid():
    assert transition("retry_scheduled", "failed") == "failed"


def test_invalid_transition_created_to_running():
    with pytest.raises(ValueError, match="Invalid task state transition"):
        transition("created", "running")


def test_invalid_transition_completed_to_running():
    with pytest.raises(ValueError, match="terminal"):
        transition("completed", "running")


def test_invalid_transition_failed_to_retry():
    with pytest.raises(ValueError, match="Invalid task state transition"):
        transition("failed", "retry_scheduled")


def test_invalid_transition_unknown_state():
    with pytest.raises(ValueError):
        transition("nonexistent_state", "running")


def test_all_valid_transitions_pass():
    """Every documented valid transition must not raise."""
    for src, targets in VALID_TRANSITIONS.items():
        for tgt in targets:
            result = transition(src, tgt)
            assert result == tgt, f"transition({src!r}, {tgt!r}) returned {result!r}"


def test_terminal_states_detected():
    for state in ("completed", "failed", "cancelled", "timed_out"):
        assert is_terminal(state) is True


def test_non_terminal_states_not_terminal():
    for state in ("created", "ready", "running", "waiting_approval", "retry_scheduled"):
        assert is_terminal(state) is False


# ── Agent ID must be a registered Dot ────────────────────────────────────────

def test_agent_id_in_dot_registry_for_seed_tasks():
    """The 4 Dots used in the multi-agent pilot must be registered."""
    from app.services.dots_engine import DOTS

    pilot_dots = ["researcher", "architect", "build", "qa"]
    missing = [d for d in pilot_dots if d not in DOTS]
    assert not missing, f"Pilot Dot IDs missing from registry: {missing}"


def test_dot_registry_has_at_least_31_dots():
    from app.services.dots_engine import DOTS
    assert len(DOTS) >= 31, f"Expected >= 31 Dots, found {len(DOTS)}"


# ── Execution and persistence tests ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_execute_task_success_and_persistence(monkeypatch):
    from unittest.mock import AsyncMock
    from app.database import AsyncSessionLocal, init_db
    from app.services.agent_tasks import execute_task
    from app.services.agent_tasks.models import AgentTask, AgentTaskAttempt, AgentTaskEvent

    await init_db()

    mock_run = AsyncMock(return_value={
        "status": "completed",
        "provider": "mock",
        "model": "qwen3:4b",
        "output": "Analysis complete",
        "tokens_used": 150,
    })
    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run)

    req = TaskRequest(
        project_id="test_proj_1",
        agent_id="researcher",
        objective="Analyze target audience",
    )

    async with AsyncSessionLocal() as session:
        result = await execute_task(req, session)

    assert result.status == TaskStatus.completed
    assert result.task_id == req.task_id
    assert result.tokens_used == 150
    assert result.model_used == "qwen3:4b"

    # Verify database persistence
    async with AsyncSessionLocal() as session:
        task_row = await session.get(AgentTask, req.task_id)
        assert task_row is not None
        assert task_row.status == "completed"
        assert task_row.project_id == "test_proj_1"

        # Verify idempotency when running same request again
        dup_result = await execute_task(req, session)
        assert dup_result.task_id == req.task_id
        assert dup_result.execution_id == "idempotent"


@pytest.mark.asyncio
async def test_execute_task_failure_handling(monkeypatch):
    from unittest.mock import AsyncMock
    from app.database import AsyncSessionLocal, init_db
    from app.services.agent_tasks import execute_task
    from app.services.agent_tasks.models import AgentTask
    from app.services.dot_errors import DotTimeoutError

    await init_db()

    mock_run = AsyncMock(side_effect=DotTimeoutError("Execution exceeded 120s limit"))
    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run)

    req = TaskRequest(
        project_id="test_proj_2",
        agent_id="researcher",
        objective="Heavy task that times out",
    )

    async with AsyncSessionLocal() as session:
        result = await execute_task(req, session)

    assert result.status == TaskStatus.failed
    assert "Execution exceeded 120s limit" in (result.error or "")
    assert result.retryable is True

    async with AsyncSessionLocal() as session:
        task_row = await session.get(AgentTask, req.task_id)
        assert task_row is not None
        assert task_row.status == "failed"


