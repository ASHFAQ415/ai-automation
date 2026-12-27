"""Task 2: Real human approval gate for Chibi _try_general_planner.

All senders and planners are faked; zero real messages or sites are touched.
"""
from __future__ import annotations

import importlib.util
import threading
import time
import types
from pathlib import Path

from computer_use.plan_executor import GeneralPlan, PlanStep

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_PY = REPO_ROOT / "desktop_dongle" / "chibi" / "main.py"
APP_JS = REPO_ROOT / "desktop_dongle" / "chibi" / "web" / "app.js"


def _load_chibi_main(module_name: str = "chibi_main_t2"):
    spec = importlib.util.spec_from_file_location(module_name, MAIN_PY)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_dummy_bridge(mod, emitted: list[dict]):
    dummy = types.SimpleNamespace(
        _emit=lambda **kw: emitted.append(kw),
        _bridge_runtime=None,
        _pending_gp_approvals={},
    )
    dummy.approveGeneralAction = types.MethodType(mod.Bridge.approveGeneralAction, dummy)
    dummy._cancel_all_gp_approvals = types.MethodType(mod.Bridge._cancel_all_gp_approvals, dummy)
    return dummy


def _telegram_plan(body: str = "<b>Hello</b> secret note") -> GeneralPlan:
    return GeneralPlan(
        raw_command="send hello to telegram",
        steps=[
            PlanStep(
                id="s1",
                tool="send_message",
                args={"channel": "telegram", "body": body},
                depends_on=[],
                outputs="sent",
            )
        ],
        unsupported_clauses=[],
    )


def test_no_auto_approve_lambda_in_chibi_main() -> None:
    src = MAIN_PY.read_text(encoding="utf-8")
    assert "approval_callback=lambda" not in src, "Auto-approve lambda is still present in main.py!"


def test_gp_deny_issues_no_token_and_sends_nothing(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", lambda self, *_a, **_k: (setattr(self, "hotkey_registered", True) or True))
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: setattr(self, "hotkey_registered", False))
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"test-secret-bytes-task2-only")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _telegram_plan())
    issued: list[str] = []
    sent: list[str] = []
    orig_issue = auth_mod.issue_approval_token

    def spy_issue(act, *args, **kwargs):
        issued.append(act.action_type)
        return orig_issue(act, *args, **kwargs)

    monkeypatch.setattr(auth_mod, "issue_approval_token", spy_issue)
    monkeypatch.setattr(
        pe_mod,
        "_default_telegram_sender",
        lambda body: (sent.append(body) or True),
    )

    mod = _load_chibi_main("chibi_main_t2_deny")
    emitted: list[dict] = []
    dummy = _make_dummy_bridge(mod, emitted)

    def _deny_when_prompted():
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
            if reqs:
                dummy.approveGeneralAction(reqs[0]["approval_id"], False)
                return
            time.sleep(0.02)

    t = threading.Thread(target=_deny_when_prompted, daemon=True)
    t.start()
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)
    ok = mod.Bridge._try_general_planner(dummy, "r-deny", "send hello to telegram")
    t.join(timeout=2.0)

    assert ok is True
    reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
    assert len(reqs) == 1
    assert reqs[0]["tool"] == "send_message"
    assert "telegram" in reqs[0]["destination"].lower()
    assert reqs[0]["preview"] == "<b>Hello</b> secret note"
    assert issued == []
    assert sent == []


def test_gp_timeout_issues_no_token_and_sends_nothing(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"test-secret-bytes-task2-only")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _telegram_plan("timeout body"))
    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda act, *_a, **_kw: (issued.append(act.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda body: (sent.append(body) or True))

    mod = _load_chibi_main("chibi_main_t2_timeout")
    monkeypatch.setattr(mod, "GP_APPROVAL_TIMEOUT_S", 0.1)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = _make_dummy_bridge(mod, emitted)
    ok = mod.Bridge._try_general_planner(dummy, "r-to", "send hello to telegram")

    assert ok is True
    assert issued == []
    assert sent == []
    assert dummy._pending_gp_approvals == {}


def test_gp_approve_runs_once_and_double_approve_ignored(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", lambda self, *_a, **_k: (setattr(self, "hotkey_registered", True) or True))
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: setattr(self, "hotkey_registered", False))
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"test-secret-bytes-task2-only")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _telegram_plan("approved exact text"))
    issued: list[str] = []
    sent: list[str] = []
    orig_issue = auth_mod.issue_approval_token

    def spy_issue(act, *args, **kwargs):
        issued.append(act.action_type)
        return orig_issue(act, *args, **kwargs)

    monkeypatch.setattr(auth_mod, "issue_approval_token", spy_issue)
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda body: (sent.append(body) or True))

    mod = _load_chibi_main("chibi_main_t2_approve")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = _make_dummy_bridge(mod, emitted)

    def _approve_twice():
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
            if reqs:
                aid = reqs[0]["approval_id"]
                dummy.approveGeneralAction(aid, True)
                dummy.approveGeneralAction(aid, True)  # second click must be ignored
                return
            time.sleep(0.02)

    t = threading.Thread(target=_approve_twice, daemon=True)
    t.start()
    ok = mod.Bridge._try_general_planner(dummy, "r-ok", "send hello to telegram")
    t.join(timeout=2.0)

    assert ok is True
    assert issued == ["send_message"]
    assert sent == ["approved exact text"]


def test_gp_cancel_all_unblocks_with_no_token(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"test-secret-bytes-task2-only")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _telegram_plan("stop test"))
    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda act, *_a, **_kw: (issued.append(act.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda body: (sent.append(body) or True))

    mod = _load_chibi_main("chibi_main_t2_cancel")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = _make_dummy_bridge(mod, emitted)

    def _cancel_when_prompted():
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
            if reqs:
                dummy._cancel_all_gp_approvals()
                return
            time.sleep(0.02)

    t = threading.Thread(target=_cancel_when_prompted, daemon=True)
    t.start()
    t0 = time.monotonic()
    ok = mod.Bridge._try_general_planner(dummy, "r-cancel", "send hello to telegram")
    elapsed = time.monotonic() - t0
    t.join(timeout=2.0)

    assert ok is True
    assert elapsed < 3.0
    assert issued == []
    assert sent == []


def test_app_js_renders_gp_approval_as_plain_text() -> None:
    js = APP_JS.read_text(encoding="utf-8")
    assert 'e.type === "gp_approval_request"' in js
    idx = js.index('e.type === "gp_approval_request"')
    block = js[idx : idx + 2200]
    assert "textContent" in block
    assert "approveGeneralAction" in block
    assert "innerHTML" not in block
    assert "md(" not in block
