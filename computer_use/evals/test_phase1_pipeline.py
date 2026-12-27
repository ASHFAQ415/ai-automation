"""Phase 1 Task 1A: canonical computer_use.pipeline.run_pipeline tests."""
from __future__ import annotations

from pathlib import Path

from computer_use.plan_executor import GeneralPlan, PlanStep
from computer_use.stop_signal import StopSignal


def test_pipeline_rejects_empty_text(tmp_path: Path):
    from computer_use.pipeline import PipelineRequest, run_pipeline

    req = PipelineRequest(
        source="cli",
        text="   ",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
    )
    res = run_pipeline(req, stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"))
    assert res.status == "FAILED"
    assert "empty" in res.summary.lower()


def test_pipeline_rejects_invalid_plan_without_executing(tmp_path: Path):
    from computer_use.pipeline import PipelineRequest, run_pipeline

    bad_plan = GeneralPlan(
        raw_command="do fake tool",
        steps=[PlanStep(id="s1", tool="totally_fake_tool", args={})],
    )
    req = PipelineRequest(
        source="chibi_chat",
        text="do fake tool",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
    )
    res = run_pipeline(
        req,
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        planner_fn=lambda _txt: bad_plan,
    )
    assert res.status == "FAILED"
    assert "rejected" in res.summary.lower()


def test_pipeline_denies_mutating_step_when_approval_callback_is_none(tmp_path: Path):
    from computer_use.pipeline import PipelineRequest, run_pipeline

    sent: list[str] = []
    plan = GeneralPlan(
        raw_command="send hello to telegram",
        steps=[
            PlanStep(
                id="s1",
                tool="send_message",
                args={"channel": "telegram", "body": "hello world"},
            )
        ],
    )
    req = PipelineRequest(
        source="telegram",
        text="send hello to telegram",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
    )
    res = run_pipeline(
        req,
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        approval_callback=None,
        planner_fn=lambda _txt: plan,
        hmac_secret=b"phase1-test-hmac-secret-bytes",
        telegram_send_fn=lambda body: (sent.append(body) or True),
    )
    assert not sent, "Mutating action must NEVER run when approval_callback is None"
    assert res.status != "SUCCEEDED"


def test_pipeline_reports_partial_and_did_cant_do_honestly(tmp_path: Path):
    from computer_use.pipeline import PipelineRequest, run_pipeline

    plan = GeneralPlan(
        raw_command="search python and send to whatsapp",
        steps=[
            PlanStep(id="s1", tool="browser_search", args={"site": "google", "query": "python"}),
        ],
        unsupported_clauses=["send to whatsapp"],
    )
    req = PipelineRequest(
        source="cli",
        text="search python and send to whatsapp",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
    )
    from computer_use.auth import issue_approval_token

    secret = b"phase1-test-hmac-secret-bytes"
    res = run_pipeline(
        req,
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        planner_fn=lambda _txt: plan,
        approval_callback=lambda act, _preview: issue_approval_token(act, secret=secret, ttl_seconds=60),
        navigate_fn=lambda _url: {"ok": True},
        hmac_secret=secret,
    )
    assert res.status == "PARTIAL", f"Expected PARTIAL, got {res.status}: {res.summary} / {res.cant_do}"
    assert "send to whatsapp" in res.cant_do
    assert "browser_search" in " ".join(res.did)


def test_pipeline_stops_immediately_when_stop_signal_active(tmp_path: Path):
    from computer_use.pipeline import PipelineRequest, run_pipeline

    stop_file = tmp_path / "STOP.flag"
    stop_file.write_text("STOP", encoding="utf-8")
    called: list[str] = []

    req = PipelineRequest(
        source="chibi_form",
        text="open example",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
    )
    res = run_pipeline(
        req,
        stop_signal=StopSignal(flag_file=stop_file),
        planner_fn=lambda txt: (called.append(txt) or GeneralPlan(raw_command=txt, steps=[])),
    )
    assert res.status == "STOPPED"
    assert not called, "Planner must not even run when StopSignal is already active"


def test_chibi_try_general_planner_uses_run_pipeline(tmp_path: Path, monkeypatch):
    import importlib.util
    import types
    import computer_use.auth as auth_mod
    import computer_use.pipeline as pipeline_mod
    import computer_use.stop_signal as ss_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"phase1b-secret-bytes")
    monkeypatch.setattr(
        ss_mod.StopSignal,
        "register_hotkey",
        lambda self, *_a, **_k: (setattr(self, "hotkey_registered", True) or True),
    )
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: None)

    calls: list[dict] = []

    def _fake_run_pipeline(req, **kwargs):
        calls.append({"source": req.source, "text": req.text, "has_approval": kwargs.get("approval_callback") is not None})
        return pipeline_mod.PipelineResult(
            task_id="t-1b",
            source=req.source,
            status="SUCCEEDED",
            summary="Delegated cleanly.",
        )

    monkeypatch.setattr(pipeline_mod, "run_pipeline", _fake_run_pipeline)

    main_py = Path(__file__).resolve().parents[2] / "desktop_dongle" / "chibi" / "main.py"
    spec = importlib.util.spec_from_file_location("chibi_main_p1b", main_py)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", tmp_path)

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(
        _emit=lambda **kw: emitted.append(kw),
        _bridge_runtime=None,
        _pending_gp_approvals={},
    )
    ok = mod.Bridge._try_general_planner(dummy, "r-1b", "search python docs", source="chibi_chat")
    assert ok is True
    assert len(calls) == 1
    assert calls[0]["source"] == "chibi_chat"
    assert calls[0]["has_approval"] is True

