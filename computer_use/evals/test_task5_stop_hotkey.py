"""Task 5: Verify Ctrl+Alt+S hotkey is registered for general planner runs
and mutating actions fail closed when registration fails.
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


def _load_main(name: str):
    spec = importlib.util.spec_from_file_location(name, MAIN_PY)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tg_plan(body: str = "hotkey test") -> GeneralPlan:
    return GeneralPlan(
        raw_command="send note to telegram",
        steps=[PlanStep(id="s1", tool="send_message", args={"channel": "telegram", "body": body})],
        unsupported_clauses=[],
    )


def test_general_planner_registers_and_unregisters_stop_hotkey(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    events: list[str] = []
    require_flags: list[bool] = []
    orig_init = ss_mod.StopSignal.__init__

    def spy_init(self, flag_file=None, require_hotkey=False):
        require_flags.append(bool(require_hotkey))
        orig_init(self, flag_file=flag_file, require_hotkey=require_hotkey)

    def spy_reg(self, *_a, **_kw):
        events.append("register")
        self.hotkey_registered = True
        return True

    def spy_unreg(self):
        events.append("unregister")
        self.hotkey_registered = False

    monkeypatch.setattr(ss_mod.StopSignal, "__init__", spy_init)
    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", spy_reg)
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", spy_unreg)
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task5-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan())
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda _b: True)

    mod = _load_main("chibi_main_t5_reg")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "GP_APPROVAL_TIMEOUT_S", 0.05)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    dummy = types.SimpleNamespace(_emit=lambda **_kw: None, _bridge_runtime=None, _pending_gp_approvals={})
    mod.Bridge._try_general_planner(dummy, "r-reg", "send note to telegram")

    assert require_flags == [True], f"Expected require_hotkey=True, got {require_flags}"
    assert events == ["register", "unregister"], f"Expected register+unregister, got {events}"


def test_hotkey_registration_failure_refuses_mutating_actions(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", lambda self, *_a, **_k: False)
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: None)
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task5-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan("must refuse"))

    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda a, *_x, **_k: (issued.append(a.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t5_failclosed")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "GP_APPROVAL_TIMEOUT_S", 0.15)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(_emit=lambda **kw: emitted.append(kw), _bridge_runtime=None, _pending_gp_approvals={})
    mod.Bridge._try_general_planner(dummy, "r-fail", "send note to telegram")

    assert [e for e in emitted if e.get("type") == "gp_approval_request"] == []
    assert issued == []
    assert sent == []


def test_stop_halts_run_while_approval_card_is_open(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    active_stop: list[ss_mod.StopSignal] = []

    def spy_reg(self, *_a, **_k):
        active_stop.append(self)
        self.hotkey_registered = True
        return True

    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", spy_reg)
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: None)
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task5-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan("halt mid-card"))

    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda a, *_x, **_k: (issued.append(a.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t5_halt")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "GP_APPROVAL_TIMEOUT_S", 2.0)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(_emit=lambda **kw: emitted.append(kw), _bridge_runtime=None, _pending_gp_approvals={})

    def _trigger_stop_when_card_open():
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if any(e.get("type") == "gp_approval_request" for e in emitted) and active_stop:
                active_stop[0].request_stop()
                return
            time.sleep(0.01)

    t = threading.Thread(target=_trigger_stop_when_card_open, daemon=True)
    t.start()
    t0 = time.monotonic()
    mod.Bridge._try_general_planner(dummy, "r-halt", "send note to telegram")
    elapsed = time.monotonic() - t0
    t.join(timeout=2.0)

    assert elapsed < 1.0, f"Stop took too long: {elapsed:.2f}s"
    assert issued == []
    assert sent == []
