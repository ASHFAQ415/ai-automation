"""Canonical single entry point for all F.A.L.T.U user requests.

Every ingress channel (Chibi chat, Chibi form command, Telegram /do, CLI --do,
and future voice) routes through `run_pipeline()`:

    understand / plan -> validate -> policy / StopSignal -> approve -> execute -> verify -> report

This module does NOT implement a second execution engine. It strictly wraps
`computer_use.planner`, `computer_use.plan_executor.validate_plan`,
`computer_use.stop_signal.StopSignal`, and `computer_use.plan_executor.GeneralPlanExecutor`.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from computer_use.plan_executor import (
    GeneralPlan,
    GeneralPlanExecutor,
    PlanExecutionResult,
    validate_plan,
)
from computer_use.stop_signal import StopSignal

IngressSource = Literal["chibi_chat", "chibi_form", "telegram", "cli", "voice"]


class PipelineRequest(BaseModel):
    """Normalized request entering the single F.A.L.T.U pipeline."""

    model_config = ConfigDict(extra="forbid")

    source: IngressSource
    text: str
    user_id: str = ""
    allowed_roots: list[Path]
    db_path: Path
    task_id: str = ""
    outputs_dir: Path | None = None


class PipelineResult(BaseModel):
    """Honest, structured outcome returned to any ingress channel."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    source: IngressSource
    status: Literal["SUCCEEDED", "PARTIAL", "UNSUPPORTED", "FAILED", "STOPPED"]
    summary: str
    did: list[str] = Field(default_factory=list)
    cant_do: list[str] = Field(default_factory=list)
    execution: PlanExecutionResult | None = None


def _deny_all(_act: Any, _preview: str) -> None:
    """Fail-closed default approval callback when a channel has no human prompt."""
    return None


def run_pipeline(
    req: PipelineRequest,
    *,
    stop_signal: StopSignal,
    approval_callback: Callable[[Any, str], str | None] | None = None,
    hmac_secret: bytes | None = None,
    planner_fn: Callable[[str], GeneralPlan] | None = None,
    navigate_fn: Callable[[str], dict[str, Any]] | None = None,
    page_text_fn: Callable[..., dict[str, Any]] | None = None,
    page_links_fn: Callable[..., dict[str, Any]] | None = None,
    llm_transform_fn: Callable[[str, str], str] | None = None,
    telegram_send_fn: Callable[[str], bool] | None = None,
    clipboard_send_fn: Callable[[str], bool] | None = None,
    audit_hmac_key: bytes | None = None,
    audit_anchor_path: Path | None = None,
    memory_store: Any | None = None,
) -> PipelineResult:
    """Execute one request through the single F.A.L.T.U pipeline."""
    task_id = req.task_id or f"{req.source}-{uuid.uuid4().hex[:12]}"
    text = (req.text or "").strip()

    # Stage 0: empty input guard.
    if not text:
        return PipelineResult(
            task_id=task_id,
            source=req.source,
            status="FAILED",
            summary="Command text is empty.",
        )

    # Stage 1: StopSignal check before planning or side effects.
    if stop_signal.is_stopped():
        return PipelineResult(
            task_id=task_id,
            source=req.source,
            status="STOPPED",
            summary="Stopped before planning (StopSignal active).",
        )

    # Stage 2: understand / plan.
    if planner_fn is None:
        from computer_use.planner import plan_general_command

        plan = plan_general_command(text)
    else:
        plan = planner_fn(text)

    # Stage 3: deterministic plan validation (schema, DAG, allowlist, scopes).
    ok_val, val_msg, _ordered = validate_plan(plan)
    if not ok_val:
        return PipelineResult(
            task_id=task_id,
            source=req.source,
            status="FAILED",
            summary=f"Plan rejected: {val_msg}",
            cant_do=list(plan.unsupported_clauses),
        )

    # Stage 4-6: policy check, approval (fail-closed if None), execute, verify.
    effective_approval = approval_callback if approval_callback is not None else _deny_all
    executor = GeneralPlanExecutor(
        db_path=req.db_path,
        allowed_roots=req.allowed_roots,
        stop_signal=stop_signal,
        outputs_dir=req.outputs_dir,
        hmac_secret=hmac_secret,
        navigate_fn=navigate_fn,
        page_text_fn=page_text_fn,
        page_links_fn=page_links_fn,
        llm_transform_fn=llm_transform_fn,
        telegram_send_fn=telegram_send_fn,
        clipboard_send_fn=clipboard_send_fn,
        approval_callback=effective_approval,
        audit_hmac_key=audit_hmac_key,
        audit_anchor_path=audit_anchor_path,
    )
    res = executor.execute(task_id=task_id, plan=plan)

    # Stage 7: honest report (did / cant_do separated).
    did = [r.tool for r in res.step_records if r.status == "SUCCEEDED"]
    cant_do = list(res.unsupported_clauses)
    for r in res.step_records:
        if r.status != "SUCCEEDED":
            cant_do.append(f"{r.tool}: {r.detail or r.status}")

    result = PipelineResult(
        task_id=task_id,
        source=req.source,
        status=res.final_status,
        summary=res.summary,
        did=did,
        cant_do=cant_do,
        execution=res,
    )
    if memory_store is not None:
        try:
            memory_store.record_task_outcome(
                task_id=task_id,
                source=req.source,
                status=result.status,
                summary=result.summary,
            )
        except Exception:
            # Never store secrets or fail a completed run due to memory refusal.
            pass
    return result
