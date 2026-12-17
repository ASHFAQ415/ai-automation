"""Phase 3 Human Approval Gate — Plan Card validation & per-step token minting.

SECURITY INVARIANT:
  - ONLY the human UI channel (Chibi approval slot / human test harness) may import this module.
  - `controller.py`, `policy.py`, `executor.py`, `planner.py`, and `job_runner.py` MUST NEVER import it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from computer_use.auth import canonical_resolve_path, compute_action_digest, issue_approval_token
from computer_use.models import PolicyDecision, ProposedAction, RiskTier
from computer_use.policy import evaluate_policy
from computer_use.stop_signal import StopSignal

ALLOWED_HUMAN_CALLERS = frozenset({"chibi_ui_slot", "human_eval"})


class PlanCardPayload(BaseModel):
    """Schema-pinned multi-step plan shown to the human before approval."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    goal_text: str
    plan_digest: str
    steps: list[ProposedAction] = Field(default_factory=list)
    thumbnail_path: str | None = None


def compute_plan_digest(steps: list[ProposedAction]) -> str:
    """Canonical SHA-256 digest over the entire ordered plan."""
    digests = [compute_action_digest(s, resolved_path=canonical_resolve_path(s.target_path)) for s in steps]
    raw = json.dumps(digests, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate_plan_dry_run(
    steps: list[ProposedAction],
    allowed_roots: list[Path],
    stop_signal: StopSignal | None = None,
) -> tuple[bool, str, list[PolicyDecision]]:
    """Dry-run every step through evaluate_policy; any T3/denied step rejects the whole plan."""
    if not steps:
        return False, "Plan has zero steps.", []
    stop = stop_signal or StopSignal()
    decisions: list[PolicyDecision] = []
    for idx, step in enumerate(steps):
        dec = evaluate_policy(
            step,
            allowed_roots=allowed_roots,
            stop_signal=stop,
            dry_run=True,
        )
        decisions.append(dec)
        if not dec.allowed:
            return False, f"Plan rejected at step {idx} ({step.action_type}): {dec.reason}", decisions
    return True, "All plan steps passed dry-run policy validation.", decisions


def mint_plan_tokens(
    steps: list[ProposedAction],
    secret: bytes,
    ttl_seconds: int = 600,
    caller_tag: str = "chibi_ui_slot",
) -> tuple[str, list[str]]:
    """Mint one single-use HMAC token per step, bound to each step's canonical digest."""
    if caller_tag not in ALLOWED_HUMAN_CALLERS:
        raise PermissionError(f"Unauthorized approval_gate caller '{caller_tag}'.")
    plan_digest = compute_plan_digest(steps)
    tokens: list[str] = []
    for step in steps:
        needs_tok = step.mutating or (step.risk_tier in (RiskTier.REVERSIBLE, RiskTier.IRREVERSIBLE))
        if needs_tok:
            tokens.append(issue_approval_token(step, secret=secret, ttl_seconds=ttl_seconds))
        else:
            tokens.append("")
    return plan_digest, tokens
