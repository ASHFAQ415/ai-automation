"""Phase 0 Task 0A: legacy cu_approval_request must render as plain text (no md/innerHTML)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP_JS = ROOT / "desktop_dongle" / "chibi" / "web" / "app.js"


def _extract_handler_block(src: str, marker: str, next_marker: str) -> str:
    start = src.index(marker)
    end = src.index(next_marker, start + len(marker))
    return src[start:end]


def test_cu_approval_request_uses_plain_text_not_md_or_inner_html():
    src = APP_JS.read_text(encoding="utf-8")
    block = _extract_handler_block(
        src,
        'e.type === "cu_approval_request"',
        'e.type === "chat_reply"',
    )
    assert "md(" not in block, "cu_approval_request must not render untrusted text through md()"
    assert "innerHTML" not in block, "cu_approval_request must not use innerHTML"
    assert "addMsg(" not in block, "cu_approval_request must build DOM nodes directly instead of HTML addMsg()"
    assert "textContent" in block, "cu_approval_request must assign untrusted fields via textContent"


def test_no_unguarded_issue_approval_token_in_chibi_main():
    """Every issue_approval_token call in Chibi main.py must live inside _request_human_approval."""
    import ast

    main_py = ROOT / "desktop_dongle" / "chibi" / "main.py"
    tree = ast.parse(main_py.read_text(encoding="utf-8"))

    calls_outside: list[int] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.fn_stack: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.fn_stack.append(node.name)
            self.generic_visit(node)
            self.fn_stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id == "issue_approval_token":
                if "_request_human_approval" not in self.fn_stack:
                    calls_outside.append(node.lineno)
            self.generic_visit(node)

    Visitor().visit(tree)
    assert not calls_outside, (
        f"issue_approval_token called outside _request_human_approval at line(s): {calls_outside}"
    )


def _make_fake_bridge_for_form_command(tmp_path: Path, monkeypatch, events: list[dict], applied: list[dict]):
    import computer_use.auth as auth_mod
    import computer_use.flags as flags_mod
    import computer_use.form_automation as fa_mod
    import types
    import computer_use.router as router_mod
    import computer_use.stop_signal as stop_mod
    import desktop_dongle.chibi.main as chibi_main
    import faltu_browser_bridge.bridge.adapter as adapter_mod

    monkeypatch.setattr(flags_mod.FeatureFlags, "general_planner_enabled", staticmethod(lambda: False))
    monkeypatch.setattr(flags_mod.FeatureFlags, "browser_form_automation_enabled", staticmethod(lambda: True))
    monkeypatch.setattr(
        router_mod,
        "parse_multi_step_command",
        lambda raw, workspace_root=None: types.SimpleNamespace(
            has_unsupported=False, supported_steps=[], unsupported_clauses=[], summary="", final_status="SUCCEEDED", explanation=""
        ),
    )
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda *a, **k: b"test-hmac-secret-bytes-0123456789")
    monkeypatch.setattr(
        stop_mod.StopSignal,
        "register_hotkey",
        lambda self: setattr(self, "hotkey_registered", True) or True,
    )
    monkeypatch.setattr(stop_mod.StopSignal, "unregister_hotkey", lambda self: None)
    monkeypatch.setattr(chibi_main, "ROOT", tmp_path)

    class _FakeProfile:
        def load(self):
            return {"full_name": "Test User", "email": "test@example.com"}

    monkeypatch.setattr(fa_mod, "UserProfileManager", _FakeProfile)
    monkeypatch.setattr(
        adapter_mod,
        "map_scan_to_bridge_actions",
        lambda scan, profile, fill_only_missing=False: (
            [{"type": "fill", "fid": "f1", "value": "Test User"}],
            [],
            [],
            {"f1": "Test User"},
        ),
    )

    class _FakeRuntime:
        def is_connected(self) -> bool:
            return True

        def scan_active_tab(self, allowed_roots=None):
            return {
                "tab": {"url": "https://example.com/apply", "title": "Apply"},
                "fields": [{"fid": "f1", "label": "Full Name", "type": "text", "value": ""}],
            }

        def apply_actions(self, scan, actions, allowed_roots=None, hmac_secret=None, approval_token=None):
            applied.append({"actions": actions, "has_token": bool(approval_token)})
            return {"ok": True}

    bridge = types.SimpleNamespace(
        _bridge_runtime=_FakeRuntime(),
        _pending_cu={},
        _pending_gp_approvals={},
        _emit=lambda **kw: events.append(kw),
    )
    bridge.formCommand = types.MethodType(chibi_main.Bridge.formCommand, bridge)
    bridge._try_general_planner = types.MethodType(chibi_main.Bridge._try_general_planner, bridge)
    bridge.approveGeneralAction = types.MethodType(chibi_main.Bridge.approveGeneralAction, bridge)
    if hasattr(chibi_main.Bridge, "_request_human_approval"):
        bridge._request_human_approval = types.MethodType(
            chibi_main.Bridge._request_human_approval, bridge
        )
    return bridge


def test_form_command_requires_human_approval_deny_and_approve(tmp_path: Path, monkeypatch):
    import threading
    import time

    events: list[dict] = []
    applied: list[dict] = []
    bridge = _make_fake_bridge_for_form_command(tmp_path, monkeypatch, events, applied)

    # 1) Deny: apply_actions must NOT be called.
    orig_emit = bridge._emit

    def _deny_emit(**kw):
        orig_emit(**kw)
        if kw.get("type") == "gp_approval_request":
            threading.Thread(
                target=lambda: bridge.approveGeneralAction(kw["approval_id"], False),
                daemon=True,
            ).start()

    bridge._emit = _deny_emit
    bridge.formCommand("fill this job application")
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not any(
        "not approved" in str(e.get("text", "")).lower() for e in events if e.get("type") == "form_status"
    ):
        time.sleep(0.02)
    assert any(e.get("type") == "gp_approval_request" for e in events), f"Expected Approve/Deny card; got {events}"
    assert not applied, "Denied fill must never call apply_actions"
    assert any("not approved" in str(e.get("text", "")).lower() for e in events)

    # 2) Approve: card shows URL & field count, and apply_actions runs once with token.
    events.clear()
    applied.clear()

    def _approve_emit(**kw):
        orig_emit(**kw)
        if kw.get("type") == "gp_approval_request":
            threading.Thread(
                target=lambda: bridge.approveGeneralAction(kw["approval_id"], True),
                daemon=True,
            ).start()

    bridge._emit = _approve_emit
    bridge.formCommand("fill this job application")
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not any(e.get("type") == "form_review" for e in events):
        time.sleep(0.02)
    req_cards = [e for e in events if e.get("type") == "gp_approval_request"]
    assert len(req_cards) == 1
    assert "https://example.com/apply" in req_cards[0]["preview"]
    assert len(applied) == 1 and applied[0]["has_token"] is True


def test_form_command_refuses_fill_when_stop_hotkey_unavailable(tmp_path: Path, monkeypatch):
    import time
    import computer_use.stop_signal as stop_mod

    events: list[dict] = []
    applied: list[dict] = []
    bridge = _make_fake_bridge_for_form_command(tmp_path, monkeypatch, events, applied)
    monkeypatch.setattr(stop_mod.StopSignal, "register_hotkey", lambda self: False)

    bridge.formCommand("fill this job application")
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not any(
        "hotkey" in str(e.get("text", "")).lower() for e in events if e.get("type") == "form_status"
    ):
        time.sleep(0.02)
    assert not applied, "Fill must be refused when Ctrl+Alt+S Stop hotkey cannot be registered"
    assert not any(e.get("type") == "gp_approval_request" for e in events)
    assert any("hotkey" in str(e.get("text", "")).lower() for e in events), f"Expected hotkey message; got {events}"

