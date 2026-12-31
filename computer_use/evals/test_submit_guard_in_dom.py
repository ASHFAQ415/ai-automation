"""Security regression test: background.js applyClick must deterministically block submit controls."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BG_JS = ROOT / "faltu_browser_bridge" / "extension" / "background.js"


def _extract_apply_click(src: str) -> str:
    m = re.search(r"function applyClick\(fid\)\s*\{.*?\n\}", src, flags=re.S)
    assert m is not None, "applyClick(fid) not found in background.js"
    return m.group(0)


def test_background_js_comment_is_accurate():
    header = "\n".join(BG_JS.read_text(encoding="utf-8").splitlines()[:8])
    assert "NO click / submit / navigate action" not in header, (
        "Header comment is stale: background.js implements navigate/click_element while blocking submit."
    )
    assert "submit" in header.lower() and "blocked" in header.lower()


def test_apply_click_has_in_dom_submit_guard():
    body = _extract_apply_click(BG_JS.read_text(encoding="utf-8"))
    assert "submit" in body.lower(), "applyClick must check and block submit controls in DOM"
    assert "password" in body.lower(), "applyClick must block password controls in DOM"
    assert "closest" in body.lower(), "applyClick must check <button> with no explicit type inside <form>"

    node = shutil.which("node")
    if node:
        harness = f"""
const CSS = {{ escape: (s) => s }};
let clickedCount = 0;
function makeEl(cfg) {{
  return {{
    tagName: cfg.tag || "BUTTON",
    type: cfg.type || "",
    innerText: cfg.text || "",
    value: cfg.value || "",
    style: {{ outline: "" }},
    disabled: !!cfg.disabled,
    getAttribute: (k) => (cfg.attrs && cfg.attrs[k]) || "",
    closest: (sel) => (cfg.inForm && sel.includes("form") ? {{}} : null),
    scrollIntoView: () => {{}},
    click: () => {{ clickedCount++; }},
  }};
}}
const map = {{
  btn_submit: makeEl({{ tag: "BUTTON", type: "submit", text: "Submit" }}),
  input_submit: makeEl({{ tag: "INPUT", type: "submit", value: "Send" }}),
  form_default_btn: makeEl({{ tag: "BUTTON", type: "", text: "Continue", inForm: true }}),
  text_submit: makeEl({{ tag: "A", text: "Submit Application" }}),
  pw: makeEl({{ tag: "INPUT", type: "password" }}),
  safe_link: makeEl({{ tag: "A", text: "Watch Video" }}),
  safe_btn: makeEl({{ tag: "BUTTON", type: "button", text: "Next" }}),
}};
const document = {{
  querySelector: (sel) => {{
    const m = sel.match(/data-faltu-id="([^"]+)"/);
    return m ? (map[m[1]] || null) : null;
  }},
}};
{body}
const out = {{}};
for (const k of Object.keys(map)) {{
  const before = clickedCount;
  const r = applyClick(k);
  out[k] = {{ ok: r.ok, clicked: clickedCount > before, error: r.error || "" }};
}}
console.log(JSON.stringify(out));
"""
        proc = subprocess.run([node, "-e", harness], capture_output=True, text=True, check=True)
        res = json.loads(proc.stdout)
        for blocked in ("btn_submit", "input_submit", "form_default_btn", "text_submit", "pw"):
            assert res[blocked]["ok"] is False and res[blocked]["clicked"] is False, (
                f"{blocked} MUST be blocked in-DOM, got {res[blocked]}"
            )
        for allowed in ("safe_link", "safe_btn"):
            assert res[allowed]["ok"] is True and res[allowed]["clicked"] is True, (
                f"{allowed} should be allowed, got {res[allowed]}"
            )
