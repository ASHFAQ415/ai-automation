"""Assumption Checker — interrogates premises, dependencies, and implicit constraints."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AssumptionReport:
    """Findings from critical inspection of problem assumptions."""
    assumptions: list[str] = field(default_factory=list)
    risky_assumptions: list[str] = field(default_factory=list)
    verified_premises: list[str] = field(default_factory=list)
    validity_score: float = 1.0  # 0.0 to 1.0


class AssumptionChecker:
    """Analyzes requirements to surface unstated, fragile, or risky assumptions."""

    # Common fragility patterns in software & AI specifications
    FRAGILE_PATTERNS = [
        (re.compile(r"\b(always|never|100%|instant|real-?time)\b", re.IGNORECASE), "Assumes zero-latency or absolute determinism"),
        (re.compile(r"\b(unlimited|any\s+size|no\s+limits)\b", re.IGNORECASE), "Assumes unconstrained resources or memory"),
        (re.compile(r"\b(auto-?deploy|direct\s+production)\b", re.IGNORECASE), "Assumes permission to bypass staging approval gates"),
        (re.compile(r"\b(all\s+languages|universal)\b", re.IGNORECASE), "Assumes universal compatibility across diverse environments"),
        (re.compile(r"\b(free|zero\s+cost)\b", re.IGNORECASE), "Assumes persistent zero external provider expenses"),
    ]

    @classmethod
    def check_assumptions(cls, text: str, context: dict[str, Any] | None = None) -> AssumptionReport:
        context = context or {}
        assumptions: list[str] = []
        risky: list[str] = []
        verified: list[str] = []

        # 1. Structural baseline premises
        assumptions.append("Assumes host environment provides standard Python 3.11 runtime")
        assumptions.append("Assumes local SQLite with WAL mode is available for durable state")
        verified.append("SQLite WAL and Python environment verified by platform conftest")

        # 2. Check for fragile assumption keywords
        for pattern, risk_desc in cls.FRAGILE_PATTERNS:
            if pattern.search(text):
                risky.append(f"{risk_desc} based on phrase '{pattern.pattern}'")
                assumptions.append(f"Premise flagged: {risk_desc}")

        # 3. Network and external provider assumptions
        if "groq" in text.lower() or "external" in text.lower() or "api" in text.lower():
            assumptions.append("Assumes external cloud network connectivity is active")
            if not context.get("has_internet", True):
                risky.append("Network required but environment may be air-gapped")

        # 4. Database write permissions
        if "write" in text.lower() or "delete" in text.lower() or "modify" in text.lower():
            assumptions.append("Assumes caller possesses necessary capability authorization")

        validity = 1.0 - (len(risky) * 0.15)
        validity = max(0.1, min(1.0, validity))

        return AssumptionReport(
            assumptions=assumptions,
            risky_assumptions=risky,
            verified_premises=verified,
            validity_score=round(validity, 2),
        )

