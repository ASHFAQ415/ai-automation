"""Schemas and models for hierarchical multi-agent orchestration."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field

from app.services.agent_tasks.schemas import RiskClass, TaskRequest, TaskResult


class OrchestrationError(Exception):
    """Raised when dependency resolution, cycle detection, or workflow validation fails."""
    pass


class OrchestratorStep(BaseModel):
    """Specification for a single step in an orchestrated workflow."""

    step_id: str
    agent_id: str  # registered Dot ID
    objective: str = ""
    depends_on: list[str] = Field(default_factory=list)
    optional: bool = False
    allowed_capabilities: list[str] = Field(default_factory=list)
    risk_class: RiskClass = RiskClass.medium

    def to_task_request(
        self,
        project_id: str,
        input_artifacts: list[str] | None = None,
        custom_objective: str | None = None,
        root_task_id: str | None = None,
    ) -> TaskRequest:
        """Convert this step definition into a concrete TaskRequest."""
        return TaskRequest(
            project_id=project_id,
            agent_id=self.agent_id,
            objective=custom_objective or self.objective or f"Execute {self.step_id} phase for project {project_id}",
            input_artifacts=input_artifacts or [],
            dependencies=list(self.depends_on),
            allowed_capabilities=list(self.allowed_capabilities),
            risk_class=self.risk_class,
            root_task_id=root_task_id,
        )


class OrchestratorResult(BaseModel):
    """Aggregate result of an orchestrated multi-agent workflow."""

    project_id: str
    success: bool
    failed_step: str | None = None
    results: dict[str, TaskResult] = Field(default_factory=dict)
    artifacts: dict[str, list[str]] = Field(default_factory=dict)

