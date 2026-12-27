"""Phase 3: Verify and recover tests (bounded read-only retry, readback verify, scope-locked replan)."""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from computer_use.auth import issue_approval_token
from computer_use.models import RiskTier
from computer_use.plan_executor import GeneralPlan, GeneralPlanExecutor, PlanStep
from computer_use.stop_signal import StopSignal
from computer_use.tools.registry import TOOL_REGISTRY, ToolSpec, ToolTier, register_tool


def test_readonly_step_retries_within_limit_and_succeeds(tmp_path: Path):
    class _Args(BaseModel):
        model_config = ConfigDict(extra="forbid")
        q: str = ""

    attempts = {"n": 0}
    name = "test_p3_flaky_ro"

    def _handler(_args):
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise RuntimeError("transient read error")
        return "recovered"

    register_tool(
        ToolSpec(
            name=name,
            tier=ToolTier.T0_READ_ONLY,
            risk_tier=RiskTier.READ_ONLY,
            description="Flaky read-only test tool.",
            schema_cls=_Args,
            mutating=False,
            handler=_handler,
        )
    )
    try:
        ex = GeneralPlanExecutor(
            db_path=tmp_path / "state.sqlite",
            allowed_roots=[tmp_path],
            stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
            max_readonly_retries=2,
        )
        res = ex.execute(
            task_id="p3a-ro",
            plan=GeneralPlan(raw_command="read", steps=[PlanStep(id="s1", tool=name, args={"q": "x"})]),
        )
        assert res.final_status == "SUCCEEDED"
        assert attempts["n"] == 2
        assert res.step_records[0].attempts == 2
        assert res.outputs["s1"] == "recovered"
    finally:
        TOOL_REGISTRY.pop(name, None)


def test_mutating_step_is_never_auto_retried(tmp_path: Path):
    secret = b"phase3-secret-bytes-0123456789"
    calls = {"n": 0}

    def _fail_send(_body: str) -> bool:
        calls["n"] += 1
        return False

    ex = GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        hmac_secret=secret,
        telegram_send_fn=_fail_send,
        approval_callback=lambda act, _preview: issue_approval_token(act, secret=secret, ttl_seconds=60),
        max_readonly_retries=2,
    )
    res = ex.execute(
        task_id="p3a-mut",
        plan=GeneralPlan(
            raw_command="send hi",
            steps=[PlanStep(id="s1", tool="send_message", args={"channel": "telegram", "body": "hi"})],
        ),
    )
    assert res.final_status == "FAILED"
    assert calls["n"] == 1, "Mutating step must NEVER be auto-retried"
    assert res.step_records[0].attempts == 1
