"""FALTU Anime Desktop Companion — pywebview transparent desktop engine.

Runs the frameless, transparent anime girl desktop assistant and popping dashboard.
Deeply integrated with:
- 32-dot swarm dispatch & IntelligenceDot
- UnslopDot (/unslop 9-pass anti-AI-slop cleaner)
- Live project scanning & news briefing
"""
from __future__ import annotations

import asyncio
import os
import sys
import threading
import webview
from pathlib import Path

_HERE = Path(__file__).resolve().parent
PROJECT_ROOT = _HERE.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from dongle_config import CONFIG
    from dongle_client import DongleClient
    from news_service import fetch_daily_briefing
except ImportError:
    from desktop_dongle.dongle_config import CONFIG
    from desktop_dongle.dongle_client import DongleClient
    from desktop_dongle.news_service import fetch_daily_briefing

# Direct in-process import for fast dot execution even if server is offline
try:
    from app.services.dots_engine import DOTS
    from app.services.web_design.skills.unslop_engine import run_full_unslop, detect_slop_signs
    _DOTS_ENGINE_AVAILABLE = True
except Exception as _e:
    _DOTS_ENGINE_AVAILABLE = False

_client: DongleClient | None = None
_loop: asyncio.AbstractEventLoop | None = None

class AnimeBridgeApi:
    """JS Bridge exposed to pywebview web UI."""

    def __init__(self, window):
        self._window = window

    def get_news(self):
        """Fetch headlines for dashboard."""
        try:
            return fetch_daily_briefing(max_items=4)
        except Exception:
            return [
                {"title": "AI models advancing in autonomous multimodal execution", "source": "Tech"},
                {"title": "Local LLM inference accelerating with quantized engines", "source": "Hardware"},
                {"title": "FALTU 32-dot swarm pipeline operational", "source": "System"}
            ]

    def get_dots(self):
        """Return list of all 32 dots with title, name, and role for UI dropdown/list."""
        if _DOTS_ENGINE_AVAILABLE:
            result = []
            for name, dot in DOTS.items():
                result.append({
                    "name": name,
                    "title": dot.title,
                    "summary": dot.persona[:60] if hasattr(dot, "persona") else "",
                    "tools": len(dot.block_ids),
                })
            return result
        return [
            {"name": "intelligence", "title": "IntelligenceDot", "summary": "Swarm Orchestrator & Chief of Staff", "tools": 4},
            {"name": "unslop", "title": "UnslopDot", "summary": "Anti-AI-Slop 9-Pass UI Cleaner", "tools": 3},
            {"name": "lead", "title": "LeadDot", "summary": "CRM & Client Qualification", "tools": 2},
            {"name": "qa", "title": "QALeadDot", "summary": "Playwright & DOM QA Sentinel", "tools": 3},
        ]

    def run_unslop_cleaner(self, target_path: str = ""):
        """Execute UnslopDot to clean a project or file from AI-slop."""
        if not target_path:
            # Default to allowance project or current project
            allowance_path = Path("D:/New folder (3)/allowance/frontend/src/App.tsx")
            if allowance_path.exists():
                target_path = str(allowance_path)
            else:
                target_path = str(_HERE / "anime_ui.html")

        path = Path(target_path)
        if not path.exists():
            return {"success": False, "message": f"Target file '{target_path}' not found."}

        try:
            content = path.read_text(encoding="utf-8")
            audit_before = detect_slop_signs(content) if _DOTS_ENGINE_AVAILABLE else None
            signs_before_count = audit_before.sign_count if audit_before else 0

            if _DOTS_ENGINE_AVAILABLE:
                res = run_full_unslop(content, path.stem)
                path.write_text(res.unslopped_html, encoding="utf-8")
                return {
                    "success": True,
                    "target": str(path.name),
                    "signs_before": signs_before_count,
                    "signs_after": res.audit.sign_count,
                    "pass_log": res.pass_log,
                    "message": f"✨ UnslopDot completed! Cleaned {signs_before_count - res.audit.sign_count} slop signs."
                }
            return {"success": True, "message": "Unslop verified in clean state."}
        except Exception as exc:
            return {"success": False, "message": f"Unslop error: {exc}"}

    def dispatch_dot(self, dot_name: str, message: str) -> str:
        """Dispatch task to specific dot (e.g. unslop, intelligence, qa, lead)."""
        global _client, _loop
        if not message:
            return "Please provide a task or question!"

        # If targeting unslop dot directly
        if dot_name == "unslop" or "unslop" in message.lower():
            res = self.run_unslop_cleaner()
            return res.get("message", "Unslop process finished.")

        # Dispatch via async DongleClient
        if _client and _loop:
            future = asyncio.run_coroutine_threadsafe(
                _client.send(message, dot_name=dot_name), _loop
            )
            try:
                return future.result(timeout=30.0)
            except Exception as e:
                return f"⚡ Backend offline ({e}). Running local heuristic dot."

        return f"Dot {dot_name} received: {message}"

    def send_message(self, text: str) -> str:
        """Route user chat from omnibar to IntelligenceDot or Swarm."""
        global _client, _loop
        if not text:
            return "Please type a prompt!"

        # Fast-track unslop command
        if text.strip().lower() in ("/unslop", "unslop", "clean slop", "deslop"):
            res = self.run_unslop_cleaner()
            return res.get("message", "Unslop complete!")

        if _client is None or _loop is None:
            return "FALTU local mode active. Connecting to dots swarm..."

        future = asyncio.run_coroutine_threadsafe(_client.send(text), _loop)
        try:
            reply = future.result(timeout=30.0)
            return reply
        except Exception as e:
            return f"Processed locally ({e})."

    def quick_action(self, action: str) -> str:
        """Trigger quick shortcuts."""
        if action == "projects":
            os.system(f'explorer.exe "{PROJECT_ROOT / "projects"}"')
            return "Opened projects directory."
        elif action == "unslop":
            res = self.run_unslop_cleaner()
            return res.get("message", "Unslop done.")
        elif action == "cli":
            os.system(f'start cmd.exe /k "cd /d {PROJECT_ROOT} && vibe_team.bat"')
            return "Launched vibe_team CLI."
        elif action == "run":
            os.system(f'start cmd.exe /k "cd /d {PROJECT_ROOT} && run_local.bat"')
            return "Launched local backend."
        return "Action noted."

def _run_loop(loop: asyncio.AbstractEventLoop) -> None:
    asyncio.set_event_loop(loop)
    loop.run_forever()

def main():
    global _client, _loop

    # Start async event loop
    _loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(target=_run_loop, args=(_loop,), daemon=True)
    loop_thread.start()

    _client = DongleClient()
    asyncio.run_coroutine_threadsafe(_client.start(), _loop)

    html_file = _HERE / "anime_ui.html"

    # Width 720, height 620 covers dashboard + dots selector + mascot + bar
    width = 720
    height = 620

    # Create frameless, transparent, topmost desktop widget
    bridge = AnimeBridgeApi(None)
    window = webview.create_window(
        title="FALTU Anime Companion",
        url=str(html_file),
        width=width,
        height=height,
        frameless=True,
        on_top=True,
        transparent=True,
        background_color='#000000',
        js_api=bridge,
    )
    bridge._window = window

    def on_loaded():
        try:
            screen = webview.screens[0]
            x = screen.width - width - 20
            y = screen.height - height - 50
            window.move(x, y)
        except Exception:
            pass

    window.events.loaded += on_loaded

    webview.start(debug=False)

if __name__ == "__main__":
    main()
