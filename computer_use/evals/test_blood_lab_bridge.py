"""Step 5 tests: strict subprocess bridge contract for isolated blood_lab/."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PY = ROOT / "blood_lab" / "bridge.py"


def test_blood_bridge_enforces_shell_false():
    tree = ast.parse(BRIDGE_PY.read_text(encoding="utf-8"))
    found = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run":
            for kw in node.keywords:
                if kw.arg == "shell":
                    found = True
                    assert isinstance(kw.value, ast.Constant) and kw.value.value is False
    assert found, "bridge.py must explicitly pass shell=False to subprocess.run"


def test_blood_bridge_missing_binary_raises_explicit_error(tmp_path: Path):
    from blood_lab.bridge import BloodUnavailableError, run_blood_json

    with pytest.raises(BloodUnavailableError):
        run_blood_json(tmp_path / "does_not_exist.exe", {"ping": True})


def test_blood_bridge_json_roundtrip_and_invalid_output(tmp_path: Path):
    from blood_lab.bridge import BloodExecutionError, run_blood_json

    ok_script = tmp_path / "ok.cmd"
    ok_script.write_text(f'@"{sys.executable}" -c "import json,sys; d=json.load(sys.stdin); print(json.dumps({{\'ok\':True,\'echo\':d}}))"\r\n', encoding="utf-8")
    out = run_blood_json(ok_script, {"a": 1}, timeout_s=5.0)
    assert out == {"ok": True, "echo": {"a": 1}}

    bad_script = tmp_path / "bad.cmd"
    bad_script.write_text(f'@"{sys.executable}" -c "print(\'not json\')"\r\n', encoding="utf-8")
    with pytest.raises(BloodExecutionError, match="invalid JSON"):
        run_blood_json(bad_script, {"a": 1}, timeout_s=5.0)
