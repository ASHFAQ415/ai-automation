"""FALTU Superintelligence Evaluation (FSE) metrics and scoring definitions."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class FSEDimension(str, Enum):
    """The seven foundational measurement dimensions of the FSE framework."""
    REASONING = "reasoning"
    KNOWLEDGE = "knowledge"
    LEARNING = "learning"
    ENGINEERING = "engineering"
    AUTONOMY = "autonomy"
    COLLECTIVE_INTEL = "collective_intelligence"
    RELIABILITY = "reliability"


@dataclass
class FSETask:
    """An individual evaluation task with targeted dimension and grading rubric."""
    task_id: str
    dimension: FSEDimension
    prompt: str
    expected_contains: list[str] = field(default_factory=list)
    rubric_weight: float = 1.0


@dataclass
class FSEDimensionScore:
    """Aggregated score for a specific dimension."""
    dimension: str
    total_tasks: int
    passed_tasks: int
    score_percentage: float
    average_confidence: float


@dataclass
class FSEScorecard:
    """Comprehensive Superintelligence evaluation report."""
    total_tasks: int
    overall_superintelligence_index: float  # 0.0 to 100.0
    dimension_scores: dict[str, FSEDimensionScore] = field(default_factory=dict)
    reliability_calibrated: bool = True
    evaluation_passed: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

