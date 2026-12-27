"""Tests for Stage 7 — Intelligent Model Router & Fallback Policy.

Covers:
- Pinning critical/restricted tasks to local execution
- Error raising when local provider is unavailable for restricted tasks
- Graceful cascade from Ollama -> Groq -> Heuristics
- Logging of routing decisions
"""
from __future__ import annotations

import logging
import pytest

from app.services.agent_tasks.schemas import RiskClass, TaskRequest
from app.services.model_router import ModelRouter, NoLocalProviderError


def test_critical_task_routes_local_only():
    """Critical-risk tasks must be routed to Ollama local GPU exclusively."""
    router = ModelRouter(ollama_checker=lambda: True, groq_checker=lambda: True)
    task = TaskRequest(
        project_id="proj_crit",
        agent_id="build",
        objective="Modify auth credentials",
        risk_class=RiskClass.critical,
    )
    decision = router.route(task)
    assert decision.provider == "ollama"
    assert decision.local_only is True
    assert decision.cost_estimate_usd == 0.0


def test_restricted_data_routes_local_only():
    """Tasks with restricted_data=True must route locally regardless of risk class."""
    router = ModelRouter(ollama_checker=lambda: True, groq_checker=lambda: True)
    task = TaskRequest(
        project_id="proj_priv",
        agent_id="researcher",
        objective="Parse private NDA docs",
        risk_class=RiskClass.low,
        restricted_data=True,
    )
    decision = router.route(task)
    assert decision.provider == "ollama"
    assert decision.local_only is True


def test_critical_task_no_local_raises():
    """If local Ollama is down for a critical/restricted task, routing must abort."""
    router = ModelRouter(ollama_checker=lambda: False, groq_checker=lambda: True)
    task = TaskRequest(
        project_id="proj_crit",
        agent_id="build",
        objective="Sensitive operation",
        risk_class=RiskClass.critical,
    )
    with pytest.raises(NoLocalProviderError, match="requires local execution"):
        router.route(task)


def test_fallback_chain_ollama_down_uses_groq():
    """When Ollama is offline for standard tasks, router cascades to Groq Cloud."""
    router = ModelRouter(ollama_checker=lambda: False, groq_checker=lambda: True)
    task = TaskRequest(
        project_id="proj_normal",
        agent_id="architect",
        objective="Design basic schema",
        risk_class=RiskClass.medium,
    )
    decision = router.route(task)
    assert decision.provider == "groq"
    assert decision.model == "qwen/qwen3.8-27b"
    assert decision.cost_estimate_usd > 0


def test_fallback_chain_all_down_uses_heuristics():
    """When all external and local LLMs are down, fallback to deterministic heuristics."""
    router = ModelRouter(ollama_checker=lambda: False, groq_checker=lambda: False)
    task = TaskRequest(
        project_id="proj_offline",
        agent_id="researcher",
        objective="Summarize lead",
        risk_class=RiskClass.low,
    )
    decision = router.route(task)
    assert decision.provider == "heuristics"
    assert decision.model == "heuristic-v1"


def test_routing_decision_is_logged(caplog):
    """Every routing decision must emit structured log output."""
    router = ModelRouter(ollama_checker=lambda: True, groq_checker=lambda: True)
    task = TaskRequest(
        project_id="proj_log",
        agent_id="researcher",
        objective="Check logging",
    )
    with caplog.at_level(logging.INFO):
        router.route(task)

    assert any("Routed" in record.message for record in caplog.records)

