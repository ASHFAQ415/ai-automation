"""Cognitive Core — Primary deliberate reasoning engine for FALTU Superintelligence."""
from __future__ import annotations

import logging
import time
from typing import Any

from app.services.intelligence.meta_reasoner import MetaAnalysis, MetaReasoner
from app.services.intelligence.reasoning_traces import ReasoningTrace
from app.services.intelligence.verifier import IndependentVerifier, VerificationResult

logger = logging.getLogger("cognitive_core")


class CognitiveCore:
    """
    Coordinates multi-pass deliberation, meta-cognitive questioning,
    and verified solution generation.
    """

    def __init__(self) -> None:
        self.meta_reasoner = MetaReasoner()
        self.verifier = IndependentVerifier()

    def analyze(self, problem: str, context: dict[str, Any] | None = None) -> MetaAnalysis:
        """Run standalone meta-cognitive analysis on an objective or problem statement."""
        return self.meta_reasoner.evaluate(problem, context)

    def deliberate_and_plan(
        self,
        problem: str,
        context: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], ReasoningTrace]:
        """
        Execute full deliberate reasoning pipeline:
        1. Meta-Analysis (Problem clarification & assumption check)
        2. Strategic decomposition & Mode selection
        3. Solution formulation
        4. Independent verification
        5. Trace output emission
        """
        start_time = time.monotonic()
        trace = ReasoningTrace(problem=problem)

        # ── Step 1: Meta-Reasoning & Assumption Checking ──────────────────────
        meta_result: MetaAnalysis = self.meta_reasoner.evaluate(problem, context)
        trace.assumptions = list(meta_result.assumptions_report.assumptions)
        trace.critiques = list(meta_result.assumptions_report.risky_assumptions)

        trace.add_step(
            subsystem="meta_reasoner",
            title="Problem Interrogation & Premise Audit",
            thought=(
                f"Clarified problem: '{meta_result.clarified_problem}'. "
                f"Assumptions evaluated ({len(trace.assumptions)} detected). "
                f"Selected optimal mode: '{meta_result.recommended_mode}'."
            ),
            evidence=meta_result.assumptions_report.verified_premises,
            confidence=meta_result.confidence_rating,
        )

        # ── Step 2: Strategic Formulation based on Mode ───────────────────────
        mode = meta_result.recommended_mode
        plan_steps: list[dict[str, Any]] = []

        if mode == "decompose" or mode == "multi_agent_consensus":
            plan_steps = [
                {"order": 1, "action": "Research & Requirements Discovery", "agent": "researcher"},
                {"order": 2, "action": "System Architecture & Interface Locking", "agent": "architect"},
                {"order": 3, "action": "Component Synthesis & TDD Authoring", "agent": "build"},
                {"order": 4, "action": "QA Verification & Security Scan", "agent": "qa"},
            ]
            thought_desc = "Decomposed complex problem into 4-stage sequential specialist workflow."
        else:
            plan_steps = [
                {"order": 1, "action": "Direct Execution & Output Generation", "agent": "build"},
                {"order": 2, "action": "Quality & Syntax Verification", "agent": "qa"},
            ]
            thought_desc = "Formulated streamlined direct execution plan."

        trace.add_step(
            subsystem="cognitive_core",
            title="Strategic Plan Formulation",
            thought=thought_desc,
            evidence=[f"{s['action']} -> {s['agent']}" for s in plan_steps],
            confidence=0.9,
        )

        # ── Step 3: Synthesis & Proposed Solution ─────────────────────────────
        solution_summary = (
            f"Deliberated plan for '{meta_result.clarified_problem}' executed across {len(plan_steps)} stages "
            f"in '{mode}' mode."
        )
        trace.final_solution = solution_summary

        # ── Step 4: Independent Verification ──────────────────────────────────
        verification_ctx = dict(context or {})
        verification_ctx["mode"] = mode
        ver_result: VerificationResult = self.verifier.verify(solution_summary, verification_ctx)

        trace.verified = ver_result.verified
        trace.overall_confidence = round((meta_result.confidence_rating + ver_result.confidence_score) / 2.0, 2)
        trace.duration_ms = int((time.monotonic() - start_time) * 1000)

        trace.add_step(
            subsystem="verifier",
            title="Independent Verification & Challenge",
            thought=(
                f"Verification verdict: {'APPROVED' if ver_result.verified else 'CHALLENGED'}. "
                f"Passed {len(ver_result.passed_checks)} checks. Confidence: {ver_result.confidence_score}"
            ),
            evidence=ver_result.passed_checks,
            confidence=ver_result.confidence_score,
        )

        payload = {
            "status": "APPROVED" if ver_result.verified else "REJECTED_OR_ESCALATED",
            "clarified_problem": meta_result.clarified_problem,
            "mode": mode,
            "plan": plan_steps,
            "meta_analysis": meta_result.to_dict(),
            "verification": ver_result.to_dict(),
            "confidence": trace.overall_confidence,
            "trace_id": trace.trace_id,
        }

        return payload, trace

