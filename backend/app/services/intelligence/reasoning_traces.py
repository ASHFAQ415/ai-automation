"""Structured, auditable reasoning traces for the FALTU Cognitive Core."""
from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ReasoningStep:
    """A discrete step in the deliberative reasoning process."""
    step_index: int
    subsystem: str  # e.g., "meta_reasoner", "cognitive_core", "verifier"
    title: str
    thought: str
    evidence: list[str] = field(default_factory=list)
    confidence: float = 1.0  # 0.0 to 1.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ReasoningTrace:
    """Complete auditable trace of multi-pass reasoning and verification."""
    trace_id: str = field(default_factory=lambda: f"trace_{uuid.uuid4().hex[:12]}")
    task_id: str | None = None
    problem: str = ""
    steps: list[ReasoningStep] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    critiques: list[str] = field(default_factory=list)
    final_solution: str | None = None
    overall_confidence: float = 0.0
    verified: bool = False
    duration_ms: int = 0

    def add_step(
        self,
        subsystem: str,
        title: str,
        thought: str,
        evidence: list[str] | None = None,
        confidence: float = 1.0,
    ) -> ReasoningStep:
        step = ReasoningStep(
            step_index=len(self.steps) + 1,
            subsystem=subsystem,
            title=title,
            thought=thought,
            evidence=evidence or [],
            confidence=max(0.0, min(1.0, float(confidence))),
        )
        self.steps.append(step)
        return step

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

