"""Unit tests for FALTU 3D Chibi Companion."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
PROJECT_ROOT = _HERE.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
CHIBI_DIR = PROJECT_ROOT / "desktop_dongle" / "chibi"
if str(CHIBI_DIR) not in sys.path:
    sys.path.insert(0, str(CHIBI_DIR))

from desktop_dongle.chibi.main import (
    load_api_key,
    extract_text,
    set_autostart,
    get_startup_vbs,
)


def test_chibi_assets_exist():
    """Verify all 3D assets and web UI resources are properly positioned."""
    web_dir = CHIBI_DIR / "web"
    assert web_dir.exists(), "chibi/web directory missing"
    assert (web_dir / "index.html").exists(), "index.html missing"
    assert (web_dir / "app.js").exists(), "app.js missing"
    assert (web_dir / "app.css").exists(), "app.css missing"
    assert (web_dir / "chibi.js").exists(), "chibi.js missing"
    assert (web_dir / "chibi_data.js").exists(), "chibi_data.js missing"
    assert (web_dir / "three.min.js").exists(), "three.min.js missing"
    assert (web_dir / "GLTFLoader.js").exists(), "GLTFLoader.js missing"
    
    # Verify 3D GLB Model
    glb_web = web_dir / "chibi_style_anime_girl.glb"
    assert glb_web.exists(), "chibi_style_anime_girl.glb missing in web/"
    assert glb_web.stat().st_size > 15_000_000, "GLB model size invalid"

    glb_backend = PROJECT_ROOT / "backend" / "assets" / "3d" / "chibi_style_anime_girl.glb"
    assert glb_backend.exists(), "chibi_style_anime_girl.glb missing in backend/assets/3d/"


def test_chibi_load_api_key():
    """Verify API key auto-discovery from environment or .env."""
    key = load_api_key()
    assert isinstance(key, str)
    assert len(key) > 0, "API key should be detected from backend/.env"


def test_chibi_extract_text():
    """Verify dot payload text extraction across multiple schema shapes."""
    assert extract_text("hello") == "hello"
    assert extract_text({"reply": "answer 1"}) == "answer 1"
    assert extract_text({"response": "answer 2"}) == "answer 2"
    assert extract_text({"output": {"text": "nested answer"}}) == "nested answer"
    assert extract_text({"message": "status msg"}) == "status msg"


def test_chibi_autostart_toggle():
    """Verify enabling and disabling autostart returns success code 0."""
    res_enable = set_autostart(True)
    assert res_enable == 0, "set_autostart(True) must succeed"

    res_disable = set_autostart(False)
    assert res_disable == 0, "set_autostart(False) must succeed"

    # Re-enable for the user
    set_autostart(True)


if __name__ == "__main__":
    test_chibi_assets_exist()
    test_chibi_load_api_key()
    test_chibi_extract_text()
    test_chibi_autostart_toggle()
    print("ALL 4 CHIBI COMPANION TESTS PASSED!")

