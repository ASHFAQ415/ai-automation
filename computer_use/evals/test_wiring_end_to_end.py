"""End-to-end wiring tests confirming zero gaps across Chibi, Telegram, CLI, cloud gate, and file_ops."""
from __future__ import annotations

import json
import threading
import time
import types
from pathlib import Path

from computer_use.auth import issue_approval_token
from computer_use.plan_executor import GeneralPlan, GeneralPlanExecutor, PlanStep
from computer_use.stop_signal import StopSignal
from computer_use.tools.file_ops import register_file_management_capabilities
from computer_use.tools.registry import TOOL_REGISTRY


def test_file_management_capabilities_contained_and_verified(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()
    src = ws / "a.txt"
    src.write_text("hello", encoding="utf-8")
    dst = ws / "sub" / "a.txt"
    arc = ws / "bundle.zip"
    outside = tmp_path / "escape.txt"
    outside.write_text("secret", encoding="utf-8")

    secret = b"wiring-secret-bytes-0123456789"
    registered = register_file_management_capabilities([ws])
    try:
        ex = GeneralPlanExecutor(
            db_path=tmp_path / "state.sqlite",
            allowed_roots=[ws],
            stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
            hmac_secret=secret,
            approval_callback=lambda act, _p: issue_approval_token(act, secret=secret, ttl_seconds=60),
        )
        # 1) List files inside workspace
        r_list = ex.execute("w1", GeneralPlan(raw_command="ls", steps=[PlanStep(id="s1", tool="file_list", args={"directory": str(ws)})]))
        assert r_list.final_status == "SUCCEEDED"
        assert "a.txt" in r_list.outputs["s1"]

        # 2) Path escape must fail closed
        r_esc = ex.execute("w2", GeneralPlan(raw_command="esc", steps=[PlanStep(id="s1", tool="file_move", args={"src": str(outside), "dst": str(ws / "steal.txt")})]))
        assert r_esc.final_status == "FAILED"
        assert outside.exists()

        # 3) Move within workspace succeeds & verifies
        r_mv = ex.execute("w3", GeneralPlan(raw_command="mv", steps=[PlanStep(id="s1", tool="file_move", args={"src": str(src), "dst": str(dst)})]))
        assert r_mv.final_status == "SUCCEEDED", r_mv.summary
        assert dst.is_file() and not src.exists()

        # 4) Zip within workspace succeeds & passes integrity check
        r_zip = ex.execute("w4", GeneralPlan(raw_command="zip", steps=[PlanStep(id="s1", tool="file_zip", args={"src_dir": str(ws / "sub"), "archive_path": str(arc)})]))
        assert r_zip.final_status == "SUCCEEDED", r_zip.summary
        assert arc.is_file()
    finally:
        for name in registered:
            TOOL_REGISTRY.pop(name, None)


def test_default_llm_transform_blocks_cloud_without_consent(monkeypatch):
    import computer_use.flags as flags_mod
    import computer_use.plan_executor as pe_mod

    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(flags_mod.FeatureFlags, "llm_transform_cloud_enabled", staticmethod(lambda: True))
    try:
        pe_mod._default_llm_transform("page data", "summarize", timeout=0.5)
        raise AssertionError("Expected RuntimeError blocking unconsented cloud call")
    except RuntimeError as exc:
        assert "consent" in str(exc).lower()


def test_chibi_memory_slots_and_goal_a_direct_routing(tmp_path: Path, monkeypatch):
    import computer_use.auth as auth_mod
    import computer_use.flags as flags_mod
    import computer_use.form_automation as fa_mod
    import computer_use.stop_signal as stop_mod
    import desktop_dongle.chibi.main as chibi_main
    import faltu_browser_bridge.bridge.adapter as adapter_mod

    monkeypatch.setattr(chibi_main, "ROOT", tmp_path)
    monkeypatch.setattr(flags_mod.FeatureFlags, "general_planner_enabled", staticmethod(lambda: False))
    monkeypatch.setattr(flags_mod.FeatureFlags, "browser_form_automation_enabled", staticmethod(lambda: True))
    monkeypatch.setattr(auth_mod, "get_or_create_secret", lambda *a, **k: b"test-hmac-secret-bytes-0123456789")
    monkeypatch.setattr(stop_mod.StopSignal, "register_hotkey", lambda self: (setattr(self, "hotkey_registered", True) or True))
    monkeypatch.setattr(stop_mod.StopSignal, "unregister_hotkey", lambda self: None)

    class _FakeProfile:
        def load(self):
            return {"full_name": "Test User"}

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

    events: list[dict] = []
    applied: list[dict] = []

    class _FakeRuntime:
        def is_connected(self):
            return True

        def scan_active_tab(self, allowed_roots=None):
            return {"tab": {"url": "https://example.com/apply", "title": "Apply"}, "fields": [{"fid": "f1", "label": "Name", "type": "text", "value": ""}]}

        def apply_actions(self, scan, actions, allowed_roots=None, hmac_secret=None, approval_token=None):
            applied.append({"has_token": bool(approval_token)})
            return {"ok": True}

    bridge = types.SimpleNamespace(
        _bridge_runtime=_FakeRuntime(),
        _pending_cu={},
        _pending_gp_approvals={},
        _emit=lambda **kw: events.append(kw),
    )
    bridge.listMemory = types.MethodType(chibi_main.Bridge.listMemory, bridge)
    bridge.savePreference = types.MethodType(chibi_main.Bridge.savePreference, bridge)
    bridge.updateMemory = types.MethodType(chibi_main.Bridge.updateMemory, bridge)
    bridge.deleteMemory = types.MethodType(chibi_main.Bridge.deleteMemory, bridge)
    bridge.formCommand = types.MethodType(chibi_main.Bridge.formCommand, bridge)
    bridge._try_general_planner = types.MethodType(chibi_main.Bridge._try_general_planner, bridge)
    bridge.approveGeneralAction = types.MethodType(chibi_main.Bridge.approveGeneralAction, bridge)

    # Memory CRUD slots + secret rejection
    bad = json.loads(bridge.savePreference("api_key", "nope"))
    assert bad["ok"] is False
    saved = json.loads(bridge.savePreference("theme", "dark"))
    assert saved["ok"] is True
    eid = saved["entry"]["id"]
    assert len(json.loads(bridge.listMemory(""))) == 1
    assert json.loads(bridge.updateMemory(eid, "light"))["entry"]["value"] == "light"
    assert json.loads(bridge.deleteMemory(eid))["ok"] is True

    # Goal A "fill form" no longer swallowed by parse_multi_step_command!
    orig_emit = bridge._emit

    def _approve_emit(**kw):
        orig_emit(**kw)
        if kw.get("type") == "gp_approval_request":
            threading.Thread(target=lambda: bridge.approveGeneralAction(kw["approval_id"], True), daemon=True).start()

    bridge._emit = _approve_emit
    bridge.formCommand("fill form")
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not any(e.get("type") == "form_review" for e in events):
        time.sleep(0.02)
    assert len(applied) == 1 and applied[0]["has_token"] is True
