"""Intelligent, policy-driven model routing and provider fallback engine."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from app.services.agent_tasks.schemas import RiskClass, TaskRequest

logger = logging.getLogger("model_router")


class NoLocalProviderError(RuntimeError):
    """Raised when a task with critical risk or restricted data cannot reach a local LLM."""
    pass


@dataclass
class RoutingDecision:
    provider: str
    model: str
    reason: str
    cost_estimate_usd: float
    local_only: bool


class ModelRouter:
    """
    Evaluates task requirements, privacy constraints, and provider health
    to select the optimal LLM execution tier.
    """

    def __init__(
        self,
        ollama_checker: Callable[[], bool] | None = None,
        groq_checker: Callable[[], bool] | None = None,
    ) -> None:
        self._check_ollama = ollama_checker or self._default_ollama_health
        self._check_groq = groq_checker or self._default_groq_health

    def _default_ollama_health(self) -> bool:
        # Defaults to True in normal running unless mocked or offline
        return True

    def _default_groq_health(self) -> bool:
        return True

    def route(self, task: TaskRequest, risk: RiskClass | None = None) -> RoutingDecision:
        effective_risk = risk or task.risk_class
        is_restricted = task.restricted_data or (effective_risk == RiskClass.critical)

        ollama_ok = self._check_ollama()
        groq_ok = self._check_groq()

        # Rule 1: High privacy / Critical risk MUST stay local
        if is_restricted:
            if not ollama_ok:
                logger.error("Critical/Restricted task %s failed routing: Local Ollama is offline", task.task_id)
                raise NoLocalProviderError(
                    f"Task '{task.task_id}' requires local execution (risk={effective_risk.value}), "
                    "but Ollama is offline."
                )
            decision = RoutingDecision(
                provider="ollama",
                model="qwen3:4b",
                reason="Restricted/Critical task pinned to local NVIDIA GPU",
                cost_estimate_usd=0.0,
                local_only=True,
            )
            logger.info("Routed %s: %s", task.task_id, decision)
            return decision

        # Rule 2: Tier 1 - Fast local Ollama
        if ollama_ok:
            decision = RoutingDecision(
                provider="ollama",
                model="qwen3:4b",
                reason="Primary local GPU tier available",
                cost_estimate_usd=0.0,
                local_only=False,
            )
            logger.info("Routed %s: %s", task.task_id, decision)
            return decision

        # Rule 3: Tier 2 - Cloud fallback (Groq Cloud Qwen)
        if groq_ok:
            decision = RoutingDecision(
                provider="groq",
                model="qwen/qwen3.8-27b",
                reason="Local GPU offline; falling back to Groq Cloud tier",
                cost_estimate_usd=0.0005,
                local_only=False,
            )
            logger.warning("Routed %s via cloud fallback: %s", task.task_id, decision)
            return decision

        # Rule 4: Tier 3 - Deterministic Heuristic engine
        decision = RoutingDecision(
            provider="heuristics",
            model="heuristic-v1",
            reason="All LLM tiers offline; using deterministic fallback",
            cost_estimate_usd=0.0,
            local_only=True,
        )
        logger.warning("Routed %s via heuristic fallback: %s", task.task_id, decision)
        return decision

