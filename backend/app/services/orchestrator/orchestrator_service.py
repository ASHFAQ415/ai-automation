"""Hierarchical Supervisor-Worker Orchestrator Service.

Coordinates multi-agent specialist workflows while keeping:
1. workflow_graph as the authoritative business workflow.
2. run_dot() (via execute_task) as the atomic execution boundary.
"""
from __future__ import annotations

import logging
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.agent_tasks.schemas import TaskStatus, TaskResult
from app.services.agent_tasks.task_runtime import execute_task
from app.services.orchestrator.schemas import (
    OrchestrationError,
    OrchestratorResult,
    OrchestratorStep,
)

logger = logging.getLogger("orchestrator_service")


def topological_sort(steps: list[OrchestratorStep]) -> list[OrchestratorStep]:
    """
    Sort steps in dependency order using Kahn's algorithm or DFS.
    Detects cycles and unknown dependencies.
    """
    step_map = {s.step_id: s for s in steps}
    in_degree = {s.step_id: 0 for s in steps}
    graph: dict[str, list[str]] = {s.step_id: [] for s in steps}

    for s in steps:
        for dep in s.depends_on:
            if dep not in step_map:
                raise OrchestrationError(f"Step '{s.step_id}' depends on unknown step '{dep}'")
            graph[dep].append(s.step_id)
            in_degree[s.step_id] += 1

    queue = [s_id for s_id, deg in in_degree.items() if deg == 0]
    sorted_steps: list[OrchestratorStep] = []

    while queue:
        curr = queue.pop(0)
        sorted_steps.append(step_map[curr])
        for neighbor in graph[curr]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if len(sorted_steps) < len(steps):
        unresolved = [s_id for s_id, deg in in_degree.items() if deg > 0]
        raise OrchestrationError(f"Dependency cycle detected among steps: {unresolved}")

    return sorted_steps


def _gather_artifacts(depends_on: list[str], completed: dict[str, TaskResult]) -> list[str]:
    """Extract artifact references from upstream completed tasks."""
    artifacts: list[str] = []
    for dep in depends_on:
        res = completed.get(dep)
        if res and res.artifact_refs:
            artifacts.extend(res.artifact_refs)
    return artifacts


class OrchestratorService:
    """
    Coordinates multi-step agent pipelines with typed contracts and evidence tracing.
    """

    async def run_pipeline(
        self,
        project_id: str,
        steps: list[OrchestratorStep],
        db: AsyncSession,
        custom_objectives: dict[str, str] | None = None,
    ) -> OrchestratorResult:
        """
        Execute an ordered pipeline of agent tasks.
        Halts on non-optional failure.
        """
        ordered = topological_sort(steps)
        completed: dict[str, TaskResult] = {}
        all_artifacts: dict[str, list[str]] = {}
        root_task_id = f"root_{project_id}"

        for step in ordered:
            # Verify upstream dependencies succeeded
            for dep in step.depends_on:
                dep_res = completed.get(dep)
                if not dep_res or dep_res.status != TaskStatus.completed:
                    msg = f"Dependency '{dep}' did not complete successfully for step '{step.step_id}'"
                    logger.error(msg)
                    return OrchestratorResult(
                        project_id=project_id,
                        success=False,
                        failed_step=step.step_id,
                        results=completed,
                        artifacts=all_artifacts,
                    )

            input_artifacts = _gather_artifacts(step.depends_on, completed)
            obj = (custom_objectives or {}).get(step.step_id) or step.objective

            task_req = step.to_task_request(
                project_id=project_id,
                input_artifacts=input_artifacts,
                custom_objective=obj,
                root_task_id=root_task_id,
            )

            logger.info("Executing pipeline step '%s' (agent: %s)", step.step_id, step.agent_id)
            result = await execute_task(task_req, db)
            completed[step.step_id] = result
            if result.artifact_refs:
                all_artifacts[step.step_id] = result.artifact_refs

            if result.status != TaskStatus.completed and not step.optional:
                logger.warning("Pipeline aborted at step '%s' with status: %s", step.step_id, result.status)
                return OrchestratorResult(
                    project_id=project_id,
                    success=False,
                    failed_step=step.step_id,
                    results=completed,
                    artifacts=all_artifacts,
                )

        return OrchestratorResult(
            project_id=project_id,
            success=True,
            results=completed,
            artifacts=all_artifacts,
        )

