"""Agent task schemas — typed contracts for all delegated tasks."""
from __future__ import annotations

import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RiskClass(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class TaskStatus(str, Enum):
    created = "created"
    ready = "ready"
    running = "running"
    waiting_approval = "waiting_approval"
    waiting_input = "waiting_input"
    retry_scheduled = "retry_scheduled"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    timed_out = "timed_out"


class TaskRequest(BaseModel):
    """Typed contract for a single delegated agent task."""

    task_id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:12]}")
    root_task_id: str | None = None
    parent_task_id: str | None = None
    project_id: str
    agent_id: str  # must map to a registered Dot ID
    objective: str
    input_artifacts: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    allowed_capabilities: list[str] = Field(default_factory=list)
    risk_class: RiskClass = RiskClass.medium
    max_steps: int = Field(default=12, ge=1, le=100)
    deadline_seconds: int = Field(default=900, ge=10)
    token_budget: int = Field(default=12000, ge=100)
    idempotency_key: str = Field(default_factory=lambda: uuid.uuid4().hex)
    restricted_data: bool = False


class AcceptanceCriterionResult(BaseModel):
    criterion: str
    passed: bool
    evidence: str | None = None


class TaskResult(BaseModel):
    """Typed result returned after a task attempt completes."""

    task_id: str
    execution_id: str
    status: TaskStatus
    outcome: dict[str, Any] = Field(default_factory=dict)
    artifact_refs: list[str] = Field(default_factory=list)
    acceptance_results: list[AcceptanceCriterionResult] = Field(default_factory=list)
    unresolved: list[str] = Field(default_factory=list)
    error: str | None = None
    retryable: bool = False
    model_used: str | None = None
    tokens_used: int = 0

