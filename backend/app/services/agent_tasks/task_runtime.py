"""Task runtime — thin wrapper around run_dot() with state, evidence, and idempotency."""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.agent_tasks.models import AgentArtifact, AgentTask, AgentTaskAttempt, AgentTaskEvent
from app.services.agent_tasks.schemas import TaskRequest, TaskResult, TaskStatus
from app.services.agent_tasks.state_machine import transition

logger = logging.getLogger("agent_tasks.runtime")


async def _emit_event(task_id: str, event_type: str, payload: dict | None, db: AsyncSession) -> None:
    db.add(AgentTaskEvent(task_id=task_id, event_type=event_type, payload=payload))
    await db.flush()


async def _set_status(task: AgentTask, next_state: str, db: AsyncSession) -> None:
    """Validate and persist a state transition."""
    new_state = transition(task.status, next_state)
    task.status = new_state
    await _emit_event(task.id, "status_changed", {"from": task.status, "to": next_state}, db)
    await db.flush()


async def execute_task(request: TaskRequest, db: AsyncSession) -> TaskResult:
    """
    Create and execute a single agent task via run_dot().

    - Checks idempotency: returns existing task if idempotency_key already exists.
    - Validates state transitions transactionally.
    - Records an AgentTaskAttempt for every execution.
    - Returns a TaskResult with status, outcome, and evidence.
    """
    # Deferred import to avoid circular imports
    from app.services.dot_service import run_dot

    # ── Idempotency check ────────────────────────────────────────────────────
    existing = await db.execute(
        select(AgentTask).where(AgentTask.idempotency_key == request.idempotency_key)
    )
    existing_task = existing.scalar_one_or_none()
    if existing_task is not None:
        logger.info("Task %s already exists (idempotency_key match) — returning existing.", existing_task.id)
        return TaskResult(
            task_id=existing_task.id,
            execution_id="idempotent",
            status=TaskStatus(existing_task.status),
            outcome={"note": "Returned existing task (idempotency key matched)"},
        )

    # ── Create task record ───────────────────────────────────────────────────
    task = AgentTask(
        id=request.task_id,
        root_task_id=request.root_task_id,
        parent_task_id=request.parent_task_id,
        project_id=request.project_id,
        agent_id=request.agent_id,
        objective=request.objective,
        status="created",
        risk_class=request.risk_class.value,
        deadline_seconds=request.deadline_seconds,
        token_budget=request.token_budget,
        idempotency_key=request.idempotency_key,
        restricted_data=request.restricted_data,
    )
    db.add(task)
    await db.flush()

    execution_id = f"exec_{uuid.uuid4().hex[:12]}"
    start_ms = int(time.monotonic() * 1000)

    try:
        # Transition: created → ready → running
        task.status = "created"
        await _set_status(task, "ready", db)
        await _set_status(task, "running", db)

        # ── Call run_dot() — the single-Dot execution boundary ───────────────
        raw_result: dict[str, Any] = await run_dot(
            dot_id=request.agent_id,
            session_id=request.task_id,
            prompt=request.objective,
        )

        duration_ms = int(time.monotonic() * 1000) - start_ms

        # Record attempt
        attempt = AgentTaskAttempt(
            task_id=task.id,
            attempt_number=1,
            dot_execution_id=execution_id,
            provider=raw_result.get("provider"),
            model=raw_result.get("model"),
            duration_ms=duration_ms,
            result_ref=raw_result.get("result_ref"),
        )
        db.add(attempt)

        await _set_status(task, "completed", db)
        await db.commit()

        return TaskResult(
            task_id=task.id,
            execution_id=execution_id,
            status=TaskStatus.completed,
            outcome=raw_result,
            model_used=raw_result.get("model"),
            tokens_used=raw_result.get("tokens_used", 0),
        )

    except Exception as exc:
        duration_ms = int(time.monotonic() * 1000) - start_ms
        logger.error("Task %s failed: %s", task.id, exc, exc_info=True)

        attempt = AgentTaskAttempt(
            task_id=task.id,
            attempt_number=1,
            dot_execution_id=execution_id,
            duration_ms=duration_ms,
            error=str(exc),
        )
        db.add(attempt)

        try:
            await _set_status(task, "failed", db)
        except ValueError:
            pass  # Already in a terminal state

        await db.commit()

        return TaskResult(
            task_id=task.id,
            execution_id=execution_id,
            status=TaskStatus.failed,
            error=str(exc),
            retryable=_is_retryable(exc),
        )


def _is_retryable(exc: Exception) -> bool:
    """Return True for transient errors that may succeed on retry."""
    exc_name = type(exc).__name__
    retryable_names = {"DotTimeoutError", "DotProviderError", "TimeoutError"}
    return exc_name in retryable_names

