"""Delivery Desk 4-Dot Pilot Workflow Definition.

Coordinates:
1. researcher: Gathers requirements, identifies customer problem & ICP pain.
2. architect: Formulates system architecture, data models, and API interfaces.
3. build: Generates code, scripts, and deployment files.
4. qa: Validates deliverable against acceptance tests and anti-slop criteria.
"""
from __future__ import annotations

from app.services.agent_tasks.schemas import RiskClass
from app.services.orchestrator.schemas import OrchestratorStep

DELIVERY_DESK_STEPS: list[OrchestratorStep] = [
    OrchestratorStep(
        step_id="research",
        agent_id="researcher",
        objective="Analyze inbound customer requirement and formulate comprehensive requirements brief.",
        depends_on=[],
        risk_class=RiskClass.low,
        allowed_capabilities=["repository.read", "artifact.write"],
    ),
    OrchestratorStep(
        step_id="architect",
        agent_id="architect",
        objective="Design system architecture, Pydantic schemas, and REST endpoint contracts based on research.",
        depends_on=["research"],
        risk_class=RiskClass.medium,
        allowed_capabilities=["repository.read", "artifact.write"],
    ),
    OrchestratorStep(
        step_id="build",
        agent_id="build",
        objective="Generate runnable FastAPI backend, glassmorphic UI, requirements.txt, and local run script.",
        depends_on=["architect"],
        risk_class=RiskClass.high,
        allowed_capabilities=["repository.read", "repository.write", "filesystem.write"],
    ),
    OrchestratorStep(
        step_id="qa",
        agent_id="qa",
        objective="Perform automated validation, syntax checking, and acceptance criteria verification.",
        depends_on=["build"],
        risk_class=RiskClass.medium,
        allowed_capabilities=["repository.read", "process.execute", "artifact.write"],
    ),
]

