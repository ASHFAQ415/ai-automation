"""Step 2 regression test: Chibi Memory tab & floating Stop control use plain textContent only."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = ROOT / "desktop_dongle" / "chibi" / "web" / "index.html"
APP_JS = ROOT / "desktop_dongle" / "chibi" / "web" / "app.js"


def test_chibi_html_has_memory_tab_and_floating_stop():
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert 'data-tab="memory"' in html
    assert 'id="view-memory"' in html
    assert 'id="memKey"' in html
    assert 'id="memVal"' in html
    assert 'id="memSave"' in html
    assert 'id="memList"' in html
    assert 'id="floatCmdStop"' in html


def test_chibi_js_wires_memory_crud_and_stop_without_inner_html():
    js = APP_JS.read_text(encoding="utf-8")
    for fn in ("listMemory", "savePreference", "updateMemory", "deleteMemory", "stopCuJob"):
        assert fn in js, f"app.js missing bridge call: {fn}"

    start = js.index("function renderMemory(")
    end = js.index("// end memory UI", start)
    block = js[start:end]
    assert "innerHTML" not in block, "Memory UI must not use innerHTML"
    assert "md(" not in block, "Memory UI must not render untrusted entries via md()"
    assert "textContent" in block
