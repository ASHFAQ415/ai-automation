"""Task 3: Regression tests against real desktop_dongle/chibi/main.py wiring.

These tests fail immediately if auto-approval returns, if _emit errors bypass
approval, if a forged approval_id can approve a pending step, or if STOP.flag
does not block token issuance.
"""
from __future__ import annotations

import ast
import hashlib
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


def _tg_plan(body: str) -> GeneralPlan:
    return GeneralPlan(
        raw_command="send note to telegram",
        steps=[PlanStep(id="s1", tool="send_message", args={"channel": "telegram", "body": body})],
        unsupported_clauses=[],
    )


def test_ast_forbids_lambda_or_unguarded_token_issue_in_try_general_planner() -> None:
    tree = ast.parse(MAIN_PY.read_text(encoding="utf-8"))
    target_fn = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_try_general_planner":
            target_fn = node
            break
    assert target_fn is not None, "_try_general_planner missing in main.py"

    for node in ast.walk(target_fn):
        if isinstance(node, ast.keyword) and node.arg == "approval_callback":
            assert not isinstance(node.value, ast.Lambda), "approval_callback must never be a lambda!"

    # Ensure issue_approval_token appears ONLY inside nested _request_human_approval
    req_fn = next(
        (n for n in ast.walk(target_fn) if isinstance(n, ast.FunctionDef) and n.name == "_request_human_approval"),
        None,
    )
    assert req_fn is not None, "_request_human_approval missing inside _try_general_planner"
    issue_calls_total = [
        n for n in ast.walk(target_fn)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "issue_approval_token"
    ]
    issue_calls_in_req = [
        n for n in ast.walk(req_fn)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "issue_approval_token"
    ]
    assert len(issue_calls_total) == 1
    assert len(issue_calls_in_req) == 1


def test_emit_error_during_approval_issues_no_token(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task3-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan("must not send"))
    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda a, *_x, **_k: (issued.append(a.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t3_emit_err")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    def _bad_emit(**kw):
        if kw.get("type") == "gp_approval_request":
            raise RuntimeError("UI channel broke")

    dummy = types.SimpleNamespace(_emit=_bad_emit, _bridge_runtime=None, _pending_gp_approvals={})
    ok = mod.Bridge._try_general_planner(dummy, "r-err", "send note to telegram")
    assert ok is True
    assert issued == []
    assert sent == []


def test_forged_approval_id_cannot_approve_pending_step(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task3-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan("protected"))
    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda a, *_x, **_k: (issued.append(a.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t3_forged")
    monkeypatch.setattr(mod, "GP_APPROVAL_TIMEOUT_S", 0.15)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(_emit=lambda **kw: emitted.append(kw), _bridge_runtime=None, _pending_gp_approvals={})
    dummy.approveGeneralAction = types.MethodType(mod.Bridge.approveGeneralAction, dummy)

    def _send_forged():
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if any(e.get("type") == "gp_approval_request" for e in emitted):
                dummy.approveGeneralAction("forged-other-id", True)
                return
            time.sleep(0.01)

    t = threading.Thread(target=_send_forged, daemon=True)
    t.start()
    mod.Bridge._try_general_planner(dummy, "r-forged", "send note to telegram")
    t.join(timeout=2.0)

    assert issued == []
    assert sent == []


def test_stop_flag_prevents_approval_prompt_and_token(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod

    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task3-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan("blocked by stop"))
    issued: list[str] = []
    sent: list[str] = []
    monkeypatch.setattr(auth_mod, "issue_approval_token", lambda a, *_x, **_k: (issued.append(a.action_type) or "tok"))
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t3_stop")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    flag_dir = tmp_path / "logs" / "dev"
    flag_dir.mkdir(parents=True, exist_ok=True)
    (flag_dir / "STOP.flag").write_text("stopped", encoding="utf-8")

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(_emit=lambda **kw: emitted.append(kw), _bridge_runtime=None, _pending_gp_approvals={})
    mod.Bridge._try_general_planner(dummy, "r-stop", "send note to telegram")

    assert [e for e in emitted if e.get("type") == "gp_approval_request"] == []
    assert issued == []
    assert sent == []


def test_approved_preview_sha256_matches_sent_body(monkeypatch, tmp_path: Path) -> None:
    import computer_use.auth as auth_mod
    import computer_use.plan_executor as pe_mod
    import computer_use.planner as planner_mod
    import computer_use.stop_signal as ss_mod

    monkeypatch.setattr(ss_mod.StopSignal, "register_hotkey", lambda self, *_a, **_k: (setattr(self, "hotkey_registered", True) or True))
    monkeypatch.setattr(ss_mod.StopSignal, "unregister_hotkey", lambda self: setattr(self, "hotkey_registered", False))
    exact_body = "Line 1\n<script>alert(1)</script>\nFinal item"
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda: b"task3-secret-bytes")
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda _cmd: _tg_plan(exact_body))
    sent: list[str] = []
    monkeypatch.setattr(pe_mod, "_default_telegram_sender", lambda b: (sent.append(b) or True))

    mod = _load_main("chibi_main_t3_parity")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    (tmp_path / "logs" / "dev").mkdir(parents=True, exist_ok=True)

    emitted: list[dict] = []
    dummy = types.SimpleNamespace(_emit=lambda **kw: emitted.append(kw), _bridge_runtime=None, _pending_gp_approvals={})
    dummy.approveGeneralAction = types.MethodType(mod.Bridge.approveGeneralAction, dummy)

    def _approve():
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
            if reqs:
                dummy.approveGeneralAction(reqs[0]["approval_id"], True)
                return
            time.sleep(0.01)

    t = threading.Thread(target=_approve, daemon=True)
    t.start()
    mod.Bridge._try_general_planner(dummy, "r-parity", "send note to telegram")
    t.join(timeout=2.0)

    reqs = [e for e in emitted if e.get("type") == "gp_approval_request"]
    assert len(reqs) == 1
    assert len(sent) == 1
    assert hashlib.sha256(reqs[0]["preview"].encode("utf-8")).hexdigest() == hashlib.sha256(sent[0].encode("utf-8")).hexdigest()
