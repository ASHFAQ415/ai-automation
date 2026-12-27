"""FALTU Desktop Dongle — Configuration.

All runtime settings live here.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from dataclasses import dataclass, field

# ── Locate project root ───────────────────────────────────────────────────────
_HERE = Path(__file__).resolve().parent
PROJECT_ROOT = _HERE.parent

# Load backend/.env if present, then hermes/.env
_BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"
_HERMES_ENV = PROJECT_ROOT / "hermes" / ".env"

for _env_path in (_BACKEND_ENV, _HERMES_ENV):
    if _env_path.exists():
        for _line in _env_path.read_text(encoding="utf-8").splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                _key = _key.strip()
                _val = _val.strip().strip('"').strip("'")
                if _key not in os.environ:
                    os.environ[_key] = _val


@dataclass
class DongleConfig:
    # ── Backend connection ────────────────────────────────────────────────────
    backend_url: str = field(default_factory=lambda: os.getenv(
        "FALTU_BACKEND_URL", "http://127.0.0.1:8000"
    ))
    api_key: str = field(default_factory=lambda: os.getenv(
        "API_SECRET_KEY",
        os.getenv("FALTU_AGENT_API_KEY", "ashfaq"),
    ))
    primary_dot: str = "intelligence"       # dot used for all dongle requests
    request_timeout: float = 60.0           # seconds

    # ── Floating Robot Widget ─────────────────────────────────────────────────
    widget_size: int = 72                   # compact robot avatar diameter
    widget_margin_right: int = 24           # margin from right edge of screen
    widget_margin_bottom: int = 80          # margin from bottom edge (above taskbar)
    always_on_top: bool = True
    theme: str = "dark"                     # "dark" | "light"
    accent_color: str = "#6366F1"           # indigo-500
    robot_glow: str = "#38BDF8"             # sky-400 glowing cyan

    # ── Chat Flyout dimensions ────────────────────────────────────────────────
    flyout_width: int = 380
    flyout_height: int = 520

    # ── Hotkey ────────────────────────────────────────────────────────────────
    hotkey: str = "ctrl+shift+f"            # global hotkey to toggle robot / chat

    # ── Session ──────────────────────────────────────────────────────────────
    session_id: str = "desktop_dongle_session"
    tray_tooltip: str = "FALTU Robot Assistant (Ctrl+Shift+F)"


# Singleton
CONFIG = DongleConfig()
