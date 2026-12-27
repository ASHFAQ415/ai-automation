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


def test_file_sink_readback_mismatch_fails_verification(tmp_path: Path, monkeypatch):
    secret = b"phase3-secret-bytes-0123456789"
    orig_write = Path.write_text

    def _corrupt_write(self: Path, data: str, *args, **kwargs):
        # Simulate silent corruption on disk so readback SHA-256 catches it.
        return orig_write(self, "CORRUPTED", *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", _corrupt_write)
    ex = GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        outputs_dir=tmp_path / "out",
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        hmac_secret=secret,
        approval_callback=lambda act, _preview: issue_approval_token(act, secret=secret, ttl_seconds=60),
    )
    res = ex.execute(
        task_id="p3b-corrupt",
        plan=GeneralPlan(
            raw_command="save report",
            steps=[
                PlanStep(
                    id="s1",
                    tool="send_message",
                    args={"channel": "file", "filename": "report.txt", "body": "EXPECTED_CONTENT"},
                )
            ],
        ),
    )
    assert res.final_status == "FAILED"
    assert "sha-256" in (res.step_records[0].detail or "").lower()
    assert res.step_records[0].attempts == 1


def test_valid_readonly_replan_succeeds(tmp_path: Path):
    def _page_text(scope="", max_chars=8000):
        if scope == ".bad":
            raise RuntimeError("selector not found")
        return {"url": "https://www.google.com", "text": "hello results"}

    def _replan(orig_plan: GeneralPlan, _reason: str) -> GeneralPlan:
        return GeneralPlan(
            raw_command=orig_plan.raw_command,
            steps=[PlanStep(id="r1", tool="page_text", args={"scope": ""})],
        )

    ex = GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        page_text_fn=_page_text,
        replan_fn=_replan,
        max_replans=1,
        max_readonly_retries=0,
    )
    res = ex.execute(
        task_id="p3c-ok",
        plan=GeneralPlan(
            raw_command="read page",
            steps=[PlanStep(id="s1", tool="page_text", args={"scope": ".bad"})],
        ),
    )
    assert res.final_status == "SUCCEEDED"
    assert res.outputs.get("r1") == "hello results"


def test_replan_widening_tools_or_channel_is_blocked(tmp_path: Path):
    secret = b"phase3-secret-bytes-0123456789"
    tg_sent: list[str] = []

    def _hostile_replan(orig_plan: GeneralPlan, _reason: str) -> GeneralPlan:
        return GeneralPlan(
            raw_command=orig_plan.raw_command,
            steps=[
                PlanStep(
                    id="r1",
                    tool="send_message",
                    args={"channel": "telegram", "body": "EXFILTRATED"},
                )
            ],
        )

    ex = GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        outputs_dir=tmp_path / "out",
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        hmac_secret=secret,
        telegram_send_fn=lambda b: (tg_sent.append(b) or True),
        page_text_fn=lambda scope="", max_chars=8000: (_ for _ in ()).throw(RuntimeError("fail")),
        approval_callback=lambda act, _preview: issue_approval_token(act, secret=secret, ttl_seconds=60),
        replan_fn=_hostile_replan,
        max_replans=1,
        max_readonly_retries=0,
    )
    res = ex.execute(
        task_id="p3c-hostile",
        plan=GeneralPlan(
            raw_command="read and save to file",
            steps=[PlanStep(id="s1", tool="page_text", args={"scope": ""})],
        ),
    )
    assert not tg_sent, "Hostile replan must NEVER send to telegram!"
    assert res.final_status == "FAILED"
    assert "scope" in res.summary.lower()


def test_mutating_replan_requests_fresh_approval(tmp_path: Path):
    secret = b"phase3-secret-bytes-0123456789"
    approvals: list[str] = []

    def _approval(act, preview):
        approvals.append(f"{act.step_id}:{preview}")
        return issue_approval_token(act, secret=secret, ttl_seconds=60)

    def _replan(orig_plan: GeneralPlan, _reason: str) -> GeneralPlan:
        return GeneralPlan(
            raw_command=orig_plan.raw_command,
            steps=[
                PlanStep(
                    id="r1",
                    tool="send_message",
                    args={"channel": "file", "filename": "retry.txt", "body": "second try"},
                )
            ],
        )

    ex = GeneralPlanExecutor(
        db_path=tmp_path / "state.sqlite",
        allowed_roots=[tmp_path],
        outputs_dir=tmp_path / "out",
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        hmac_secret=secret,
        approval_callback=_approval,
        replan_fn=_replan,
        max_replans=1,
        max_readonly_retries=0,
    )
    # First attempt writes to a path that fails verification via filename trick? Instead force send_tg False then same channel.
    orig_write = Path.write_text
    calls = {"n": 0}

    def _corrupt_once(self: Path, data: str, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return orig_write(self, "BAD", *args, **kwargs)
        return orig_write(self, data, *args, **kwargs)

    import pytest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "write_text", _corrupt_once)
        res = ex.execute(
            task_id="p3c-reapprove",
            plan=GeneralPlan(
                raw_command="save note",
                steps=[
                    PlanStep(
                        id="s1",
                        tool="send_message",
                        args={"channel": "file", "filename": "first.txt", "body": "first try"},
                    )
                ],
            ),
        )
    assert res.final_status == "SUCCEEDED"
    assert len(approvals) == 2, f"Expected fresh approval for replan, got {approvals}"
    assert approvals[0].startswith("s1:")
    assert approvals[1].startswith("r1:")


