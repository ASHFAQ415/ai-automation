"""Step 3 regression tests: Chibi Profile & Resume review/edit slots and plain-text UI."""
from __future__ import annotations

import json
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "desktop_dongle" / "chibi" / "web" / "index.html"
APP_JS = ROOT / "desktop_dongle" / "chibi" / "web" / "app.js"


def test_chibi_profile_slots_round_trip_without_exposing_repo_files(tmp_path: Path, monkeypatch):
    import computer_use.form_automation.profile as prof_mod
    import desktop_dongle.chibi.main as chibi_main

    fake_profile_path = tmp_path / "cu_user_profile.json"
    monkeypatch.setattr(prof_mod, "DEFAULT_PROFILE_PATH", fake_profile_path)
    monkeypatch.setattr(prof_mod, "restrict_file_permissions", lambda _p: True)

    bridge = types.SimpleNamespace()
    bridge.getProfile = types.MethodType(chibi_main.Bridge.getProfile, bridge)
    bridge.updateProfileField = types.MethodType(chibi_main.Bridge.updateProfileField, bridge)

    res = json.loads(bridge.updateProfileField("full_name", "Ada Lovelace"))
    assert res["ok"] is True
    data = json.loads(bridge.getProfile())
    assert data["fields"]["full_name"]["value"] == "Ada Lovelace"
    assert data["fields"]["full_name"]["origin"] == "user_provided"

    # Empty value explicitly marks field missing (never invents facts).
    json.loads(bridge.updateProfileField("full_name", ""))
    data2 = json.loads(bridge.getProfile())
    assert data2["fields"]["full_name"]["origin"] == "missing"


def test_chibi_html_and_js_wire_profile_ui_as_plain_text():
    html = INDEX_HTML.read_text(encoding="utf-8")
    for marker in ('id="profKey"', 'id="profVal"', 'id="profSave"', 'id="profStatus"', 'id="profList"'):
        assert marker in html, f"index.html missing {marker}"

    js = APP_JS.read_text(encoding="utf-8")
    for fn in ("getProfile", "updateProfileField"):
        assert fn in js, f"app.js missing bridge call: {fn}"

    start = js.index("function renderProfile(")
    end = js.index("// end profile UI", start)
    block = js[start:end]
    assert "innerHTML" not in block
    assert "md(" not in block
    assert "textContent" in block
