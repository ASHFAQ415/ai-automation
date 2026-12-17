"""Pinned Pydantic v2 schemas for the 5-layer computer_use pipeline."""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RiskTier(str, Enum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    IRREVERSIBLE = "irreversible"
    FINANCIAL = "financial"
    EXTERNAL_MESSAGE = "external_message"
    PRIVILEGED = "privileged"


RISK_RANK: dict[RiskTier, int] = {
    RiskTier.READ_ONLY: 0,
    RiskTier.REVERSIBLE: 1,
    RiskTier.IRREVERSIBLE: 2,
    RiskTier.FINANCIAL: 3,
    RiskTier.EXTERNAL_MESSAGE: 4,
    RiskTier.PRIVILEGED: 5,
}

REQUIRES_APPROVAL_TIERS = frozenset({
    RiskTier.IRREVERSIBLE,
    RiskTier.FINANCIAL,
    RiskTier.EXTERNAL_MESSAGE,
    RiskTier.PRIVILEGED,
})


def max_risk_tier(a: RiskTier, b: RiskTier) -> RiskTier:
    return a if RISK_RANK[a] >= RISK_RANK[b] else b


class PerceptionSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timestamp: str
    active_app: str
    window_title: str
    workspace_dir: str
    visible_windows: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)


class ProposedAction(BaseModel):
    """Strict schema: extra='forbid' prevents smuggling dry_run or policy flags in action JSON."""
    model_config = ConfigDict(extra="forbid")
    action_type: str
    target_app: str
    target_path: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    mutating: bool = False
    risk_tier: RiskTier = RiskTier.READ_ONLY
    model_used: str = "deterministic"
    task_id: str = "default"
    step_id: str = "0"


class PolicyDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allowed: bool
    reason: str
    error_code: str | None = None
    dry_run: bool = True
    computed_risk: RiskTier = RiskTier.READ_ONLY
    token_nonce: str = ""
    action_digest: str = ""


class ExecutionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dispatched: bool
    dry_run: bool
    detail: str
    output: dict[str, Any] = Field(default_factory=dict)


class VerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verified: bool
    reason: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class GoalState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal_id: str
    goal_text: str
    status: str = "PENDING"
    steps_completed: int = 0
    failures: int = 0
    repeat_failures: int = 0
    unsaved_work: bool = False
    last_error: str | None = None
    last_checkpoint: str | None = None
