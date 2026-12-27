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


def test_telegram_is_authorized_fails_closed_when_empty_or_mismatched_chat(monkeypatch):
    import sys

    backend_dir = str(Path(__file__).resolve().parents[2] / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    import app.services.telegram_bot as tg_mod

    monkeypatch.setattr(tg_mod.settings, "TELEGRAM_CHAT_ID", "")
    assert tg_mod.is_authorized("") is False
    assert tg_mod.is_authorized("12345") is False

    monkeypatch.setattr(tg_mod.settings, "TELEGRAM_CHAT_ID", "99999")
    assert tg_mod.is_authorized("99999") is True
    assert tg_mod.is_authorized("12345") is False


def test_telegram_do_command_routes_through_run_pipeline_without_auto_approve(monkeypatch):
    import asyncio
    import sys

    backend_dir = str(Path(__file__).resolve().parents[2] / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    import app.services.telegram_bot as tg_mod
    import computer_use.pipeline as pipeline_mod

    monkeypatch.setattr(tg_mod.settings, "TELEGRAM_CHAT_ID", "99999")
    sent_msgs: list[str] = []
    pipeline_calls: list[dict] = []

    async def _fake_send(_chat_id, text, **_kw):
        sent_msgs.append(text)
        return True

    def _fake_pipeline(req, **kwargs):
        pipeline_calls.append({"source": req.source, "text": req.text, "approval": kwargs.get("approval_callback")})
        return pipeline_mod.PipelineResult(
            task_id="tg-1c",
            source=req.source,
            status="PARTIAL",
            summary="Did read-only; mutating denied.",
            did=[],
            cant_do=["send_message: Missing approval_token."],
        )

    monkeypatch.setattr(tg_mod, "send_tg_message", _fake_send)
    monkeypatch.setattr(pipeline_mod, "run_pipeline", _fake_pipeline)

    # 1) Mismatched chat_id must be rejected even if sender_id matches.
    asyncio.run(
        tg_mod.process_update(
            {"message": {"from": {"id": 99999}, "chat": {"id": 11111}, "text": "/do search python"}}
        )
    )
    assert not pipeline_calls, "Mismatched chat_id must never reach run_pipeline"

    # 2) Authorized sender_id + chat_id routes through run_pipeline with approval_callback=None.
    asyncio.run(
        tg_mod.process_update(
            {"message": {"from": {"id": 99999}, "chat": {"id": 99999}, "text": "/do search python"}}
        )
    )
    assert len(pipeline_calls) == 1
    assert pipeline_calls[0]["source"] == "telegram"
    assert pipeline_calls[0]["text"] == "search python"
    assert pipeline_calls[0]["approval"] is None
    assert any("PARTIAL" in m for m in sent_msgs)


def test_vibe_team_root_dir_and_do_route_fail_closed(monkeypatch):
    import importlib.util
    import computer_use.pipeline as pipeline_mod

    repo_root = Path(__file__).resolve().parents[2]
    vt_path = repo_root / "scripts" / "launchers" / "vibe_team.py"
    spec = importlib.util.spec_from_file_location("vibe_team_p1d", vt_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    assert mod.ROOT_DIR == repo_root, f"Expected ROOT_DIR={repo_root}, got {mod.ROOT_DIR}"
    assert (mod.BACKEND_DIR / "app").is_dir()

    captured: list[dict] = []

    def _fake_pipeline(req, **kwargs):
        cb = kwargs.get("approval_callback")
        captured.append({"source": req.source, "text": req.text, "cb": cb})
        # Simulate non-TTY / EOF input: approval callback must deny (return None).
        res_tok = cb(object(), "preview") if cb else None
        captured[-1]["token_on_eof"] = res_tok
        return pipeline_mod.PipelineResult(
            task_id="cli-1d",
            source=req.source,
            status="PARTIAL",
            summary="CLI routed.",
        )

    monkeypatch.setattr(pipeline_mod, "run_pipeline", _fake_pipeline)
    monkeypatch.setattr("builtins.input", lambda _prompt="": (_ for _ in ()).throw(EOFError()))

    assert hasattr(mod, "run_cli_do"), "vibe_team.py must expose run_cli_do(task_text)"
    res = mod.run_cli_do("search python")
    assert res.status == "PARTIAL"
    assert len(captured) == 1
    assert captured[0]["source"] == "cli"
    assert captured[0]["token_on_eof"] is None



