"""Meta-Reasoning Engine — evaluates, challenges, and refines reasoning before commitment."""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from typing import Any

from app.services.intelligence.assumption_checker import AssumptionChecker, AssumptionReport

logger = logging.getLogger("meta_reasoner")


@dataclass
class MetaAnalysis:
    """Rigorous meta-cognitive assessment of problem definition and solution strategy."""
    is_valid_problem: bool
    clarified_problem: str
    assumptions_report: AssumptionReport
    missing_evidence: list[str] = field(default_factory=list)
    recommended_mode: str = "direct"  # "direct", "decompose", "multi_agent_consensus", "tool_synthesis"
    compute_cost_justified: bool = True
    suggested_verification_strategy: list[str] = field(default_factory=list)
    confidence_rating: float = 1.0  # 0.0 to 1.0

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


class MetaReasoner:
    """Interrogates problems with the 6 core meta-cognitive questions."""

    @classmethod
    def evaluate(cls, problem: str, context: dict[str, Any] | None = None) -> MetaAnalysis:
        context = context or {}
        cleaned = (problem or "").strip()

        # Question 1: Are we solving the correct problem?
        is_valid = len(cleaned) >= 5
        clarified = cleaned if is_valid else "Ambiguous or empty problem statement"

        # Question 2: What assumptions are we making?
        assump_report = AssumptionChecker.check_assumptions(cleaned, context)

        # Question 3: What critical evidence is missing?
        missing_evidence: list[str] = []
        if len(cleaned.split()) < 4:
            missing_evidence.append("Problem description lacks domain context and operational details")
        if "fastapi" in cleaned.lower() and "endpoint" not in cleaned.lower() and "route" not in cleaned.lower():
            missing_evidence.append("Specific HTTP verb and route path not defined in requirement")
        if "database" in cleaned.lower() and "model" not in cleaned.lower() and "table" not in cleaned.lower():
            missing_evidence.append("Target entity fields or schema structure not specified")

        # Question 4: What is the optimal reasoning mode and is extra compute justified?
        word_count = len(cleaned.split())
        if word_count > 40 or "complex" in cleaned.lower() or "architecture" in cleaned.lower():
            recommended_mode = "multi_agent_consensus"
            cost_justified = True
        elif word_count > 15 or "build" in cleaned.lower() or "pipeline" in cleaned.lower():
            recommended_mode = "decompose"
            cost_justified = True
        else:
            recommended_mode = "direct"
            cost_justified = False  # Keep computation cheap for straightforward tasks

        # Question 5: How will we independently verify results?
        verification_plan = [
            "Check syntax & AST valid compilation",
            "Validate capability boundary via capability_policy.gateway",
            "Perform regression check against established baseline",
        ]
        if "api" in cleaned.lower() or "route" in cleaned.lower() or "endpoint" in cleaned.lower():
            verification_plan.append("Verify HTTP status codes with TestClient/AsyncClient probe")
        if "sql" in cleaned.lower() or "data" in cleaned.lower():
            verification_plan.append("Verify foreign keys and transaction rollback safety")

        # Question 6: Overall confidence calibration
        confidence = assump_report.validity_score
        if missing_evidence:
            confidence -= 0.15 * len(missing_evidence)
        if not is_valid:
            confidence = 0.1
        confidence = max(0.1, min(1.0, round(confidence, 2)))

        return MetaAnalysis(
            is_valid_problem=is_valid,
            clarified_problem=clarified,
            assumptions_report=assump_report,
            missing_evidence=missing_evidence,
            recommended_mode=recommended_mode,
            compute_cost_justified=cost_justified,
            suggested_verification_strategy=verification_plan,
            confidence_rating=confidence,
        )
