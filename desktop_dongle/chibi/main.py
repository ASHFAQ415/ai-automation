"""FALTU Chibi Companion - 3D anime girl desktop agent.

Run:      python desktop_dongle/chibi/main.py
Autostart python desktop_dongle/chibi/main.py --enable   (--disable to remove)
"""
import ctypes
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # project root (contains backend/)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
WEB = HERE / "web"

API_URL = os.environ.get("FALTU_API_URL", "http://127.0.0.1:8000").rstrip("/")
SESSION_ID = "chibi-desktop-session"
DEFAULT_DOT = "intelligence"
REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_NAME = "FALTUChibi"


def get_startup_vbs() -> Path:
    appdata = os.getenv("APPDATA")
    if appdata:
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "FaltuChibi.vbs"
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "FaltuChibi.vbs"


# --------------------------------------------------------------------------- #
# Autostart (HKCU Run + User Startup Folder Fallback)
# --------------------------------------------------------------------------- #
def set_autostart(enable: bool) -> int:
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")
    runner = pyw if pyw.exists() else exe
    cmd = f'"{runner}" "{Path(__file__).resolve()}" --boot'
    reg_ok = False

    # Method 1: Clean up any legacy/duplicate HKCU Run entries so Startup VBS is the single launcher
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            for legacy_name in (REG_NAME, "FaltuDesktopDongle"):
                try:
                    winreg.DeleteValue(key, legacy_name)
                except FileNotFoundError:
                    pass
            reg_ok = True
    except Exception:
        pass

    # Method 2: User Startup Folder (100% reliable without admin/registry restrictions)
    vbs = get_startup_vbs()
    backend_script = ROOT / "backend" / "run_server.py"
    try:
        if enable:
            vbs.parent.mkdir(parents=True, exist_ok=True)
            vbs_content = (
                'Set WshShell = CreateObject("WScript.Shell")\r\n'
                f'WshShell.CurrentDirectory = "{ROOT / "backend"}"\r\n'
                f'WshShell.Run chr(34) & "{runner}" & chr(34) & " " & chr(34) & "{backend_script}" & chr(34), 0\r\n'
                'WScript.Sleep 1500\r\n'
                f'WshShell.CurrentDirectory = "{ROOT}"\r\n'
                f'WshShell.Run chr(34) & "{runner}" & chr(34) & " " & chr(34) & "{Path(__file__).resolve()}" & chr(34) & " --boot", 0\r\n'
                'Set WshShell = Nothing\r\n'
            )
            vbs.write_text(vbs_content, encoding="utf-8")
            print("Autostart enabled in Startup folder (Backend + Companion):", vbs)
            return 0
        else:
            if vbs.exists():
                vbs.unlink()
                print("Autostart disabled in Startup folder")
                return 0
    except Exception:
        pass

    # Method 3: Local workspace fallback (e.g. sandbox/CI environment)
    local_marker = ROOT / ".chibi_startup_enabled"
    try:
        if enable:
            local_marker.write_text(cmd, encoding="utf-8")
            print("Autostart recorded in local workspace marker:", local_marker)
            return 0
        else:
            if local_marker.exists():
                local_marker.unlink()
                print("Autostart disabled in local workspace marker")
                return 0
    except Exception as e:
        print("Autostart error:", e, file=sys.stderr)
        return 1

    return 0


if "--enable" in sys.argv:
    sys.exit(set_autostart(True))
if "--disable" in sys.argv:
    sys.exit(set_autostart(False))

from PyQt6.QtCore import QLockFile, QObject, QStandardPaths, Qt, QTimer, QUrl, pyqtSignal, pyqtSlot  # noqa: E402
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap  # noqa: E402
from PyQt6.QtWebChannel import QWebChannel  # noqa: E402
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings  # noqa: E402
from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon  # noqa: E402


# --------------------------------------------------------------------------- #
# Backend helpers
# --------------------------------------------------------------------------- #
def load_api_key() -> str:
    # 1. Environment variables (prefer API_SECRET_KEY)
    for env_var in ("API_SECRET_KEY", "FALTU_AGENT_API_KEY"):
        val = os.environ.get(env_var, "").strip()
        if val:
            return val
    # 2. Prefer API_SECRET_KEY from backend/.env or hermes/.env
    for env_rel in ("backend/.env", "hermes/.env"):
        env_file = ROOT / env_rel
        if env_file.exists():
            content = env_file.read_text(encoding="utf-8", errors="ignore")
            # First pass: look specifically for API_SECRET_KEY
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("API_SECRET_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
            # Second pass: fallback to FALTU_AGENT_API_KEY
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("FALTU_AGENT_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    return ""


API_KEY = load_api_key()

# Global mutable so http_json can use a refreshed key after a 401
_current_api_key: list[str] = [API_KEY]


def _refresh_api_key() -> str:
    """Reload API key from .env on disk (called after 401 to recover from stale key)."""
    fresh = load_api_key()
    _current_api_key[0] = fresh
    return fresh


def http_json(method: str, path: str, body: dict | None = None, timeout: float = 130.0):
    data = json.dumps(body).encode("utf-8") if body is not None else None

    def _make_req(key: str):
        r = urllib.request.Request(API_URL + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if key:
            r.add_header("X-Api-Key", key)
            r.add_header("Authorization", f"Bearer {key}")
        return r

    try:
        with urllib.request.urlopen(_make_req(_current_api_key[0]), timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            # Key may have changed since chibi launched — reload from .env and retry once
            fresh = _refresh_api_key()
            if fresh and fresh != _current_api_key[0]:
                try:
                    with urllib.request.urlopen(_make_req(fresh), timeout=timeout) as resp2:
                        return json.loads(resp2.read().decode("utf-8") or "{}")
                except Exception:
                    pass
        raise


def extract_text(payload) -> str:
    """Dot replies may come back under different keys; find the text."""
    if isinstance(payload, str):
        return payload
    if isinstance(payload, dict):
        for k in ("reply", "response", "output", "result", "message", "text", "content"):
            if k in payload and payload[k]:
                return extract_text(payload[k])
        return json.dumps(payload, indent=2, ensure_ascii=False)
    return str(payload)


def ensure_backend_running() -> bool:
    """Ensure FALTU FastAPI backend and Ollama are running; spawn silently if offline."""
    import socket
    import subprocess
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        res = s.connect_ex(("127.0.0.1", 8000))
        s.close()
        if res == 0:
            return True
    except Exception:
        pass

    pyw = ROOT / "backend" / ".venv" / "Scripts" / "pythonw.exe"
    if not pyw.exists():
        pyw = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    server_script = ROOT / "backend" / "run_server.py"

    if pyw.exists() and server_script.exists():
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            subprocess.Popen(
                [str(pyw), str(server_script)],
                cwd=str(ROOT / "backend"),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                close_fds=True,
            )
            return True
        except Exception as e:
            print("Auto-start backend error:", e, file=sys.stderr)
    return False


def chat_with_dot(dot: str, text: str) -> tuple[bool, str]:
    lower = text.strip().lower()
    # Route GATE 2027 diagnostic, grading, and /gate status deterministically
    try:
        try:
            from desktop_dongle.gate_schedule import handle_gate_chat
        except ImportError:
            sys.path.insert(0, str(ROOT))
            from desktop_dongle.gate_schedule import handle_gate_chat
        handled, gate_reply = handle_gate_chat(text)
        if handled:
            return True, gate_reply
    except Exception:
        pass

    if lower.startswith("/schedule") or any(
        phrase in lower
        for phrase in (
            "what should i do",
            "what to do now",
            "my schedule",
            "today's schedule",
            "todays schedule",
            "current schedule",
            "gate schedule",
        )
    ):
        try:
            try:
                from desktop_dongle.gate_schedule import get_friendly_companion_message
            except ImportError:
                sys.path.insert(0, str(ROOT))
                from desktop_dongle.gate_schedule import get_friendly_companion_message
            return True, get_friendly_companion_message()["chat_intro"]
        except Exception:
            pass

    # >>> If your /api/dots/{name}/chat body differs, change this one dict. <<<
    body = {"message": text, "session_id": SESSION_ID}
    try:
        return True, extract_text(http_json("POST", f"/api/dots/{dot}/chat", body))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8")[:300]
        except Exception:
            pass
        hints = {
            401: "The API key was rejected. Set FALTU_AGENT_API_KEY in backend/.env.",
            503: "Dot execution is switched off. Set DOTS_EXECUTION_ENABLED=true in backend/.env and restart the backend.",
            404: f"No dot named '{dot}'. Open the Dots tab and pick one.",
            422: f"The backend rejected the message format. Details: {detail}",
            429: "Too many requests. Wait a minute and try again.",
        }
        return False, hints.get(e.code, f"Backend error {e.code}. {detail}")
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        ensure_backend_running()
        return False, "FALTU backend was offline and is now starting up in the background... Please ask again in 3 seconds!"
    except Exception as e:  # noqa: BLE001
        return False, f"Something went wrong: {e}"


WMO = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy", 45: "Fog", 48: "Fog",
       51: "Drizzle", 53: "Drizzle", 55: "Drizzle", 61: "Rain", 63: "Rain", 65: "Heavy rain",
       80: "Showers", 81: "Showers", 82: "Heavy showers", 95: "Thunderstorm", 96: "Thunderstorm", 99: "Thunderstorm"}


def fetch_today() -> dict:
    out = {"weather": None, "news": [], "jobs": [], "gate": None, "gate_war_room": None, "companion": None, "backend": {"online": False, "leads": None}}
    try:
        url = "https://api.open-meteo.com/v1/forecast?latitude=17.385&longitude=78.4867&current_weather=true"
        with urllib.request.urlopen(url, timeout=6) as r:
            cw = json.loads(r.read())["current_weather"]
        out["weather"] = {"temp": round(cw["temperature"]), "text": WMO.get(cw["weathercode"], "—"), "city": "Hyderabad"}
    except Exception:
        pass
    try:
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
        with urllib.request.urlopen(url, timeout=6) as r:
            root = ET.fromstring(r.read())
        out["news"] = [i.findtext("title", "") for i in root.iter("item")][:5]
    except Exception:
        pass
    try:
        # Fetch fresh daily job openings across Wellfound, RemoteOK, and Arbeitnow
        from desktop_dongle.job_service import fetch_daily_jobs
        out["jobs"] = fetch_daily_jobs(max_items=4)
    except Exception:
        try:
            sys.path.insert(0, str(ROOT))
            from desktop_dongle.job_service import fetch_daily_jobs
            out["jobs"] = fetch_daily_jobs(max_items=4)
        except Exception:
            pass
    try:
        # GATE 2027 daily schedule & friendly companion message
        try:
            from desktop_dongle.gate_schedule import (
                get_today_schedule,
                get_friendly_companion_message,
                get_gate_war_room_snapshot,
            )
        except ImportError:
            sys.path.insert(0, str(ROOT))
            from desktop_dongle.gate_schedule import (
                get_today_schedule,
                get_friendly_companion_message,
                get_gate_war_room_snapshot,
            )
        out["gate"] = get_today_schedule()
        out["gate_war_room"] = get_gate_war_room_snapshot()
        out["companion"] = get_friendly_companion_message()
    except Exception:
        pass
    try:
        http_json("GET", "/api/health/live", timeout=2.0)
        out["backend"]["online"] = True
    except Exception:
        # Backend appears offline; auto-spawn it silently and wait briefly
        ensure_backend_running()
        for _ in range(4):
            import time
            time.sleep(0.6)
            try:
                http_json("GET", "/api/health/live", timeout=1.0)
                out["backend"]["online"] = True
                break
            except Exception:
                pass

    if out["backend"]["online"]:
        try:
            leads = http_json("GET", "/api/leads", timeout=2)
            if isinstance(leads, list):
                out["backend"]["leads"] = len(leads)
            elif isinstance(leads, dict):
                items = leads.get("items") or leads.get("leads")
                if isinstance(items, list):
                    out["backend"]["leads"] = len(items)
        except Exception:
            pass
    return out


# --------------------------------------------------------------------------- #
# Qt <-> JS bridge
# --------------------------------------------------------------------------- #
GP_APPROVAL_TIMEOUT_S = 120.0


def _emit_and_wait_human_approval(
    bridge,
    rid: str,
    act,
    preview_text: str,
    *,
    stop,
    destination_override: str | None = None,
) -> bool:
    """Emit a plain-text Approve/Deny card and wait on worker thread (never blocks Qt UI).

    Returns True ONLY when the human explicitly clicked Approve and Stop is not active.
    """
    import uuid

    if not hasattr(bridge, "_pending_gp_approvals"):
        bridge._pending_gp_approvals = {}
    if stop.is_stopped():
        return False
    if stop.require_hotkey and not stop.hotkey_registered:
        bridge._emit(type="form_status", busy=False, text="Blocked: Ctrl+Alt+S Stop hotkey unavailable.")
        return False
    approval_id = f"{rid}-{act.step_id or 'step'}-{uuid.uuid4().hex[:8]}"
    payload = getattr(act, "payload", {}) or {}
    if destination_override is not None:
        destination = destination_override
    elif act.action_type == "send_message":
        ch = str(payload.get("channel", "")).strip().lower()
        fname = str(payload.get("filename", "")).strip()
        destination = f"{ch} ({fname})" if (ch == "file" and fname) else (ch or act.target_app)
    elif act.action_type == "browser_search":
        destination = str(payload.get("site", "google"))
    else:
        destination = str(act.target_app or "local")

    entry = {"event": threading.Event(), "approved": False}
    bridge._pending_gp_approvals[approval_id] = entry
    try:
        bridge._emit(
            type="gp_approval_request",
            approval_id=approval_id,
            rid=rid,
            tool=str(act.action_type),
            destination=destination,
            preview=str(preview_text),
            timeout_s=int(GP_APPROVAL_TIMEOUT_S),
        )
        deadline = time.monotonic() + float(GP_APPROVAL_TIMEOUT_S)
        while time.monotonic() < deadline:
            if stop.is_stopped():
                bridge._pending_gp_approvals.pop(approval_id, None)
                return False
            if entry["event"].wait(timeout=0.05):
                break
        else:
            bridge._pending_gp_approvals.pop(approval_id, None)
            bridge._emit(type="form_status", busy=False, text="Approval timed out — nothing sent.")
            return False
        if not entry.get("approved") or stop.is_stopped():
            return False
        return True
    except Exception:
        bridge._pending_gp_approvals.pop(approval_id, None)
        return False


class Bridge(QObject):
    event = pyqtSignal(str)
    _dispatch_signal = pyqtSignal(str)

    def __init__(self, window, boot: bool):
        super().__init__()
        self.window = window
        self.boot = boot
        self._pending_cu: dict[str, tuple[object, str]] = {}
        self._pending_gp_approvals: dict[str, dict] = {}
        self._eyes_enabled: bool = False
        self._eyes_stop = threading.Event()
        self._eyes_thread: threading.Thread | None = None
        self._popup_hotkey_thread_id: int | None = None
        self._popup_hotkey_thread: threading.Thread | None = None
        self._bridge_runtime = None
        # QueuedConnection guarantees signals from background threads run on main GUI loop
        self._dispatch_signal.connect(self.event.emit, Qt.ConnectionType.QueuedConnection)
        self._start_popup_hotkey()
        self._start_browser_bridge()

    def _start_browser_bridge(self) -> None:
        """Start FALTU Browser Bridge (MV3 extension over localhost WebSocket, no port 9222)."""
        try:
            from computer_use.stop_signal import StopSignal
            from contracts.audit_chain import default_audit_anchor_path, get_or_create_audit_key
            from faltu_browser_bridge.bridge.adapter import BridgeRuntime

            stop = StopSignal(flag_file=ROOT / "logs" / "dev" / "STOP.flag")
            self._bridge_runtime = BridgeRuntime(
                db_path=ROOT / "logs" / "dev" / "cu_chibi_state.sqlite",
                stop_signal=stop,
                on_connection_change=lambda ok: self._emit(type="bridge_status", connected=bool(ok)),
                audit_hmac_key=get_or_create_audit_key(),
                audit_anchor_path=default_audit_anchor_path(),
            )
            self._bridge_runtime.start()
        except Exception as exc:
            log_path = ROOT / "logs" / "dev" / "bridge_boot.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(f"BrowserBridge failed to start: {exc!r}\n", encoding="utf-8")

    def _emit(self, **kw):
        self._dispatch_signal.emit(json.dumps(kw, ensure_ascii=False))

    def _start_popup_hotkey(self) -> None:
        """Register configurable popup hotkey (default ctrl+alt+space) on dedicated message loop."""
        if sys.platform != "win32":
            return
        combo = os.getenv("CHIBI_POPUP_HOTKEY", "ctrl+alt+space").strip().lower()
        vk_map = {"space": 0x20, "f8": 0x77, "f9": 0x78, "f10": 0x79, "k": 0x4B, "c": 0x43}
        parts = [p.strip() for p in combo.split("+") if p.strip()]
        mods = 0x4000  # MOD_NOREPEAT
        if "ctrl" in parts:
            mods |= 0x0002
        if "alt" in parts:
            mods |= 0x0001
        if "shift" in parts:
            mods |= 0x0004
        vk = vk_map.get(parts[-1] if parts else "space", 0x20)

        def _loop():
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
            user32.RegisterHotKey.restype = wintypes.BOOL
            user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.UnregisterHotKey.restype = wintypes.BOOL
            user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
            user32.GetMessageW.restype = wintypes.BOOL
            kernel32.GetCurrentThreadId.restype = wintypes.DWORD

            self._popup_hotkey_thread_id = kernel32.GetCurrentThreadId()
            ok = bool(user32.RegisterHotKey(None, 2, mods, vk))
            if not ok:
                self._emit(
                    type="hotkey_error",
                    text=f"Popup hotkey '{combo}' failed to register (already claimed). Set CHIBI_POPUP_HOTKEY to another key.",
                )
                return
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312 and msg.wParam == 2:
                    self._emit(type="open_panel_hotkey")
            user32.UnregisterHotKey(None, 2)

        self._popup_hotkey_thread = threading.Thread(target=_loop, daemon=True)
        self._popup_hotkey_thread.start()

    @pyqtSlot(bool)
    def setScreenEyes(self, enabled: bool):
        """Toggle opt-in Screen Eyes watcher in a background worker thread."""
        self._eyes_enabled = bool(enabled)
        if not self._eyes_enabled:
            self._eyes_stop.set()
            return
        self._eyes_stop.clear()
        if self._eyes_thread and self._eyes_thread.is_alive():
            return

        def _watch():
            import time as _time
            from computer_use.perception import (
                get_foreground_window_title,
                is_fullscreen_foreground_app,
                is_privacy_sensitive_window,
                sanitize_observation_text,
            )

            last_title = ""
            last_hey_ts = 0.0
            while not self._eyes_stop.wait(5.0):
                if not self._eyes_enabled:
                    break
                if is_fullscreen_foreground_app():
                    continue
                title = (get_foreground_window_title() or "").strip()
                if not title or "FALTU" in title or is_privacy_sensitive_window(title):
                    continue
                now = _time.monotonic()
                if title != last_title and (now - last_hey_ts) >= 60.0:
                    last_title = title
                    last_hey_ts = now
                    clean = sanitize_observation_text(title, max_len=55)
                    self._emit(type="screen_hey", text=f"Hey! Seeing \"{clean}\" — ask me if you need help.")

        self._eyes_thread = threading.Thread(target=_watch, daemon=True)
        self._eyes_thread.start()

    @pyqtSlot()
    def ready(self):
        # Notify the web view to hop the character in
        self._emit(type="boot", delay=2000 if self.boot else 300)
        if self._bridge_runtime is not None:
            self._emit(type="bridge_status", connected=self._bridge_runtime.is_connected())

    @staticmethod
    def _parse_cu_intent(text: str):
        """Route explicit Computer Use intent via Phase 7 rules-first router without minting tokens."""
        from computer_use.router import route_user_intent

        routed = route_user_intent(text, workspace_root=ROOT)
        if not routed:
            return None
        steps, summary = routed
        return steps[0], summary

    def _cancel_all_gp_approvals(self) -> None:
        """Deny and wake every pending general-planner approval card immediately."""
        pending = getattr(self, "_pending_gp_approvals", None)
        if not pending:
            return
        for aid in list(pending.keys()):
            entry = pending.pop(aid, None)
            if entry is not None:
                entry["approved"] = False
                entry["event"].set()

    @pyqtSlot(str, bool)
    def approveGeneralAction(self, approval_id: str, approved: bool) -> None:
        """Single-use human decision slot for general-planner Approve/Deny cards."""
        pending = getattr(self, "_pending_gp_approvals", None)
        if not pending:
            return
        entry = pending.pop(approval_id, None)
        if entry is None:
            return
        entry["approved"] = bool(approved)
        entry["event"].set()

    def _try_general_planner(self, rid: str, raw_cmd: str, *, source: str = "chibi_chat") -> bool:
        """Step 3c: unified general planner path via computer_use.pipeline.run_pipeline.

        Active ONLY when CHIBI_GENERAL_PLANNER_ENABLED=1.
        """
        from computer_use.flags import FeatureFlags

        if not FeatureFlags.general_planner_enabled():
            return False
        try:
            from computer_use.auth import get_or_create_secret, issue_approval_token
            from computer_use.pipeline import PipelineRequest, run_pipeline
            from computer_use.planner import plan_general_command
            from computer_use.stop_signal import StopSignal

            self._emit(type="form_status", busy=True, text="Planning steps...")
            stop = StopSignal(flag_file=ROOT / "logs" / "dev" / "STOP.flag", require_hotkey=True)
            stop.register_hotkey()
            try:
                from contracts.audit_chain import default_audit_anchor_path, get_or_create_audit_key
                secret = get_or_create_secret()
                try:
                    _audit_key = get_or_create_audit_key()
                    _audit_anchor = default_audit_anchor_path()
                except OSError:
                    _audit_key = None
                    _audit_anchor = None

                def _request_human_approval(act, preview_text: str) -> str | None:
                    if not _emit_and_wait_human_approval(self, rid, act, preview_text, stop=stop):
                        return None
                    return issue_approval_token(act, secret=secret, ttl_seconds=120)

                def _navigate_and_wait(url: str, timeout: float = 12.0) -> dict:
                    from urllib.parse import urlparse

                    if self._bridge_runtime is None:
                        raise RuntimeError("Chrome bridge is not connected.")
                    res = self._bridge_runtime._call(self._bridge_runtime.bridge.navigate(url), timeout=20.0)
                    target_host = urlparse(url).netloc.lower().removeprefix("www.")
                    deadline = time.monotonic() + timeout
                    while time.monotonic() < deadline:
                        if stop.is_stopped():
                            raise RuntimeError("Stopped while waiting for navigation.")
                        try:
                            st = self._bridge_runtime._call(self._bridge_runtime.bridge.status(), timeout=5.0)
                            tab_url = str((st.get("tab") or {}).get("url", ""))
                            cur_host = urlparse(tab_url).netloc.lower().removeprefix("www.")
                            if target_host and (cur_host == target_host or cur_host.endswith("." + target_host)):
                                # Brief settle so search results DOM renders before page_text.
                                for _ in range(4):
                                    if stop.is_stopped():
                                        raise RuntimeError("Stopped while waiting for page render.")
                                    time.sleep(0.25)
                                return res
                        except RuntimeError:
                            raise
                        except Exception:
                            pass
                        time.sleep(0.25)
                    raise RuntimeError(f"Navigation timed out waiting for {target_host or url}.")

                req = PipelineRequest(
                    source=source,  # type: ignore[arg-type]
                    text=raw_cmd,
                    allowed_roots=[ROOT],
                    db_path=ROOT / "logs" / "dev" / "cu_chibi_state.sqlite",
                    task_id=f"chibi-{rid}",
                )
                from computer_use.memory import LocalMemoryStore

                mem_store = LocalMemoryStore(ROOT / "logs" / "dev" / "cu_memory.sqlite")
                res = run_pipeline(
                    req,
                    stop_signal=stop,
                    approval_callback=_request_human_approval,
                    hmac_secret=secret,
                    planner_fn=plan_general_command,
                    navigate_fn=_navigate_and_wait if self._bridge_runtime else None,
                    page_text_fn=(lambda scope="", max_chars=8000: self._bridge_runtime.extract_page_text([ROOT], scope=scope, max_chars=max_chars)) if self._bridge_runtime else None,
                    page_links_fn=(lambda scope="", max_items=80: self._bridge_runtime.extract_page_links([ROOT], scope=scope, max_items=max_items)) if self._bridge_runtime else None,
                    audit_hmac_key=_audit_key,
                    audit_anchor_path=_audit_anchor,
                    memory_store=mem_store,
                )
                self._emit(
                    type="chat_reply",
                    id=rid,
                    ok=(res.status == "SUCCEEDED"),
                    text=f"{res.status}: {res.summary}",
                    dot="computer_use",
                )
                self._emit(type="form_status", busy=False, text=f"{res.status}: {res.summary[:100]}")
                return True
            finally:
                stop.unregister_hotkey()
        except Exception as exc:
            self._emit(type="form_status", busy=False, text=f"Planner fallback: {str(exc)[:80]}")
            return False

    @pyqtSlot(str, str, str)
    def chat(self, rid: str, dot: str, text: str):
        from computer_use.flags import FeatureFlags

        if FeatureFlags.general_planner_enabled() and dot in ("", "intelligence", "cu"):
            def _gp_work():
                if self._try_general_planner(rid, text, source="chibi_chat"):
                    return
                ok, reply = chat_with_dot(dot or DEFAULT_DOT, text)
                self._emit(type="chat_reply", id=rid, ok=ok, text=reply, dot=dot)
            threading.Thread(target=_gp_work, daemon=True).start()
            return

        cu = self._parse_cu_intent(text)
        if cu is not None and (dot in ("", "intelligence", "cu")):
            act, summary = cu
            self._pending_cu[rid] = (act, summary)
            self._emit(
                type="cu_approval_request",
                id=rid,
                summary=summary,
                action_type=act.action_type,
                target_app=act.target_app,
            )
            return

        def work():
            extra_ctx = ""
            if self._eyes_enabled:
                try:
                    from computer_use.context import build_context_bundle
                    from computer_use.vision import VisionUnavailableError, analyze_screen_context

                    bundle = build_context_bundle(text, ROOT / "logs" / "dev" / "screen_cache")
                    if bundle.badges:
                        self._emit(type="context_badges", id=rid, badges=bundle.badges)
                    if not bundle.withheld:
                        extra_ctx = f"\n\n{bundle.to_untrusted_block()}"
                        if bundle.image_path:
                            vision_obs = analyze_screen_context(
                                Path(bundle.image_path),
                                user_prompt=text,
                                window_title=bundle.window_title,
                            )
                            extra_ctx += f"\n{vision_obs}"
                except VisionUnavailableError as exc:
                    self._emit(type="chat_reply", id=rid, ok=False, text=f"Vision unavailable: {exc}", dot="vision")
                    return
                except Exception as exc:
                    self._emit(type="chat_reply", id=rid, ok=False, text=f"Context error: {exc}", dot="vision")
                    return
            ok, reply = chat_with_dot(dot or DEFAULT_DOT, text + extra_ctx)
            self._emit(type="chat_reply", id=rid, ok=ok, text=reply, dot=dot)
        threading.Thread(target=work, daemon=True).start()

    @pyqtSlot(str, bool)
    def approveCuAction(self, rid: str, approved: bool):
        pending = self._pending_cu.pop(rid, None)
        if pending is None:
            self._emit(type="chat_reply", id=rid, ok=False, text="Approval request expired.", dot="computer_use")
            return
        act, summary = pending
        if not approved:
            self._emit(type="chat_reply", id=rid, ok=False, text=f"Cancelled: {summary}", dot="computer_use")
            return

        def work():
            try:
                from computer_use.approval_gate import mint_plan_tokens, validate_plan_dry_run
                from computer_use.auth import get_or_create_secret
                from computer_use.job_runner import run_approved_job

                ok_dry, dry_msg, _ = validate_plan_dry_run([act], allowed_roots=[ROOT])
                if not ok_dry:
                    self._emit(type="chat_reply", id=rid, ok=False, text=f"Plan rejected: {dry_msg}", dot="computer_use")
                    return
                secret = get_or_create_secret()
                plan_digest, tokens = mint_plan_tokens([act], secret=secret, ttl_seconds=600, caller_tag="chibi_ui_slot")
                state, results = run_approved_job(
                    job_id=f"chibi-{rid}",
                    goal_text=summary,
                    plan_digest=plan_digest,
                    steps=[act],
                    tokens=tokens,
                    db_path=ROOT / "logs" / "dev" / "cu_chibi_state.sqlite",
                    allowed_roots=[ROOT],
                    hmac_secret=secret,
                    stop_flag_file=ROOT / "logs" / "dev" / "STOP.flag",
                    dry_run=False,
                )
                res = results[0] if results else None
                msg = f"Done ({state.value}): {res.reason}" if (res and res.verified) else f"Blocked ({state.value}): {res.reason if res else 'stopped'}"
                self._emit(type="chat_reply", id=rid, ok=bool(res and res.verified), text=msg, dot="computer_use")
            except Exception as exc:
                self._emit(type="chat_reply", id=rid, ok=False, text=f"Computer Use error: {exc}", dot="computer_use")

        threading.Thread(target=work, daemon=True).start()

    @pyqtSlot()
    def stopCuJob(self):
        """Emergency Stop button in Chibi UI."""
        from computer_use.stop_signal import StopSignal
        StopSignal(flag_file=ROOT / "logs" / "dev" / "STOP.flag").request_stop()
        self._cancel_all_gp_approvals()
        if self._bridge_runtime is not None:
            self._bridge_runtime.stop()
        self._emit(type="form_status", busy=False, text="Stopped.")

    @pyqtSlot(str)
    def formCommand(self, raw_cmd: str):
        """Handle natural-language commands from the Floating AI Command Assistant."""
        def work():
            from computer_use.auth import get_or_create_secret
            from computer_use.flags import FeatureFlags
            from computer_use.stop_signal import StopSignal
            from computer_use.form_automation import UserProfileManager, parse_command_intent
            from computer_use.models import ProposedAction, RiskTier
            from computer_use.router import parse_multi_step_command
            from computer_use.stop_signal import StopSignal
            from faltu_browser_bridge.bridge.adapter import build_review_from_readback, map_scan_to_bridge_actions
            from faltu_browser_bridge.bridge.browser_bridge import BridgeError, BridgeNotConnected, PolicyError

            stop = StopSignal(flag_file=ROOT / "logs" / "dev" / "STOP.flag")
            intent = parse_command_intent(raw_cmd)

            if intent.intent == "stop_automation":
                stop.request_stop()
                if self._bridge_runtime is not None:
                    self._bridge_runtime.stop()
                self._emit(type="form_status", busy=False, text="Automation stopped.")
                return

            if intent.intent == "help":
                self._emit(
                    type="form_status",
                    busy=False,
                    text="Try: Scan Page, Fill Form, Open YouTube, or ask any question.",
                )
                return

            # 0) Unified General Planner path (ONLY when CHIBI_GENERAL_PLANNER_ENABLED=1)
            if self._try_general_planner(f"fc_{int(time.time() * 1000)}", raw_cmd, source="chibi_form"):
                return

            # 1) Goal B Browser Operator (handles compound commands like "open youtube and play endgame movie")
            from computer_use.operator import parse_operator_plan

            if intent.intent in ("unknown", "help") or raw_cmd.lower().startswith(
                ("open youtube", "play ", "watch ", "search amazon", "scroll ", "go back", "pause", "next episode", "open my github")
            ):
                op_plan = parse_operator_plan(raw_cmd)
                if op_plan.steps and not op_plan.unsupported_steps and intent.intent not in ("help",):
                    if self._bridge_runtime is None or not self._bridge_runtime.is_connected():
                        self._emit(
                            type="form_error",
                            label="Chrome isn't linked yet",
                            explanation="Open Chrome and make sure the FALTU Bridge extension is enabled.",
                            suggested_fix="Enable the extension in Chrome and reload it.",
                        )
                        self._emit(type="form_status", busy=False, text="Not linked to Chrome.")
                        return
                    # Reset stop flag for a fresh explicit user command? Never bypass active stale flag!
                    try:
                        ok_op, op_msg = self._bridge_runtime.execute_operator_plan(
                            op_plan,
                            allowed_roots=[ROOT],
                            on_step_update=lambda txt, busy: self._emit(type="form_status", busy=busy, text=txt),
                        )
                    except Exception as exc:
                        ok_op, op_msg = False, str(exc)
                        self._emit(type="form_status", busy=False, text=f"Stopped: {op_msg[:80]}")
                    if not ok_op:
                        self._emit(
                            type="form_error",
                            label="Operator paused",
                            explanation=op_msg,
                            suggested_fix="Check the active Chrome tab and retry.",
                        )
                    return

            # 2) Multi-step validated command parser (never silently drops unsupported clauses).
            # Recognized Goal A form intents fall straight through to step (3) behind human approval.
            _GOAL_A_INTENTS = frozenset(
                {"scan_page", "check_info", "explain_blockers", "fill_job_application", "fill_missing", "upload_resume"}
            )
            plan = parse_multi_step_command(raw_cmd, workspace_root=ROOT) if intent.intent not in _GOAL_A_INTENTS else None
            if plan is not None and plan.has_unsupported:
                unsup_list = ", ".join(f'"{u}"' for u in plan.unsupported_clauses)
                card_label = (
                    "PARTIAL — some steps not supported yet"
                    if plan.final_status == "PARTIAL"
                    else "Action not supported yet"
                )
                self._emit(
                    type="form_error",
                    label=card_label,
                    explanation=f"{plan.explanation}",
                    suggested_fix="I can open sites/search URLs and fill forms. Click videos/Submit manually.",
                )
                self._emit(type="form_status", busy=False, text=f"{plan.final_status}: {unsup_list}")
                return

            if plan is not None and plan.supported_steps:
                step = plan.supported_steps[0]
                summary = plan.summary or f"{step.action_type} on {step.target_app}"
                rid = f"fc_{int(time.time() * 1000)}"
                self._pending_cu[rid] = (step, summary)
                self._emit(
                    type="cu_approval_request",
                    id=rid,
                    summary=summary,
                    action_type=step.action_type,
                    target_app=step.target_app,
                )
                self._emit(type="form_status", busy=False, text=f"Ready in Chat: {summary}.")
                return

            # 2) LLM Planner for any open-ended natural-language command (strictly policy-gated)
            if intent.intent == "unknown":
                self._emit(type="form_status", busy=True, text="Planning...")
                try:
                    from computer_use.approval_gate import validate_plan_dry_run
                    from computer_use.models import GoalState
                    from computer_use.perception import observe, wrap_untrusted_observation
                    from computer_use.planner import auto_model_call, build_planner_prompt, parse_planner_turn

                    snap = observe(ROOT, active_app="workspace")
                    prompt = build_planner_prompt(
                        GoalState(goal_id="fc-llm", goal_text=raw_cmd),
                        wrap_untrusted_observation(snap),
                        [],
                    )
                    turn = parse_planner_turn(auto_model_call(prompt, timeout=30.0))
                    if turn.action is not None:
                        ok_dry, _dry_msg, _ = validate_plan_dry_run([turn.action], allowed_roots=[ROOT])
                        if ok_dry:
                            rid = f"fc_{int(time.time() * 1000)}"
                            summary = turn.summary or f"{turn.action.action_type} on {turn.action.target_app}"
                            self._pending_cu[rid] = (turn.action, summary)
                            self._emit(
                                type="cu_approval_request",
                                id=rid,
                                summary=summary,
                                action_type=turn.action.action_type,
                                target_app=turn.action.target_app,
                            )
                            self._emit(type="form_status", busy=False, text=f"Ready in Chat: {summary}.")
                            return
                except Exception:
                    pass

                # Fall back to normal FALTU Dot chat reply
                self._emit(type="form_status", busy=True, text="Thinking...")
                _ok, reply = chat_with_dot(DEFAULT_DOT, raw_cmd)
                self._emit(type="form_status", busy=False, text=reply[:140] + ("..." if len(reply) > 140 else ""))
                self._emit(type="screen_hey", text=reply[:95])
                return

            # 3) Form automation via FALTU Browser Bridge (MV3 extension, no port 9222)
            if not FeatureFlags.browser_form_automation_enabled():
                self._emit(
                    type="form_error",
                    label="Feature flag OFF",
                    explanation="Browser form automation is disabled by default for safety.",
                    suggested_fix="Launch via start_chibi.bat to turn it on.",
                )
                self._emit(type="form_status", busy=False, text="Browser automation is OFF.")
                return

            if self._bridge_runtime is None or not self._bridge_runtime.is_connected():
                self._emit(
                    type="form_error",
                    label="Chrome isn't linked yet",
                    explanation="Open Chrome and make sure the FALTU Bridge extension is enabled.",
                    suggested_fix="Load faltu_browser_bridge/extension in Chrome (Developer mode) and pair it once.",
                )
                self._emit(type="form_status", busy=False, text="Not linked to Chrome.")
                return

            try:
                self._emit(type="form_status", busy=True, text="Scanning active Chrome tab...")
                scan = self._bridge_runtime.scan_active_tab(allowed_roots=[ROOT])
                tab_url = str(scan.get("tab", {}).get("url", ""))
                if not tab_url.startswith(("http://", "https://")):
                    self._emit(
                        type="form_error",
                        label="Open a web form tab",
                        explanation="The active tab isn't a normal web page.",
                        suggested_fix="Switch to the application form tab and try again.",
                    )
                    self._emit(type="form_status", busy=False, text="Switch to a form tab.")
                    return

                profile = UserProfileManager().load()
                if intent.intent in ("scan_page", "check_info", "explain_blockers"):
                    summary = build_review_from_readback(scan, {}, [])
                    self._emit(type="form_status", busy=False, text=f"Scanned {len(summary.entries)} field(s).")
                    self._emit(type="form_review", summary=summary.model_dump(mode="json"))
                    return

                self._emit(type="form_status", busy=True, text="Mapping profile fields...")
                actions, missing, _notes, intended = map_scan_to_bridge_actions(
                    scan,
                    profile,
                    fill_only_missing=(intent.intent == "fill_missing"),
                )
                if actions:
                    secret = get_or_create_secret()
                    has_upload = any(a.get("type") == "upload_file" for a in actions)
                    p_act = ProposedAction(
                        action_type="browser.upload" if has_upload else "browser.fill",
                        target_app="browser",
                        mutating=True,
                        risk_tier=RiskTier.IRREVERSIBLE,
                    )
                    field_labels = {
                        str(f.get("fid", "")): str(f.get("label") or f.get("name") or f.get("fid") or "field")
                        for f in (scan.get("fields") or [])
                    }
                    lines = [f"URL: {tab_url}", f"Actions: {len(actions)} (Submit stays manual)"]
                    for a in actions:
                        atype = str(a.get("type", "fill"))
                        label = field_labels.get(str(a.get("fid", "")), str(a.get("fid", "")))
                        if atype == "upload_file":
                            lines.append(f"- upload: {label} ({Path(str(a.get('path', ''))).name})")
                        else:
                            lines.append(f"- {atype}: {label}")
                    preview = "\n".join(lines)
                    stop = StopSignal(flag_file=ROOT / "logs" / "dev" / "STOP.flag", require_hotkey=True)
                    stop.register_hotkey()
                    def _request_human_approval(act, preview_text: str) -> str | None:
                        from computer_use.auth import issue_approval_token

                        if not _emit_and_wait_human_approval(
                            self,
                            f"form_{int(time.time() * 1000)}",
                            act,
                            preview_text,
                            stop=stop,
                            destination_override=tab_url,
                        ):
                            return None
                        return issue_approval_token(act, secret=secret, ttl_seconds=120)

                    try:
                        self._emit(type="form_status", busy=False, text=f"Approve filling {len(actions)} field(s)...")
                        tok = _request_human_approval(p_act, preview)
                        if tok is None:
                            self._emit(type="form_status", busy=False, text="Form fill not approved — nothing changed.")
                            return
                        self._emit(type="form_status", busy=True, text=f"Filling {len(actions)} field(s)...")
                        self._bridge_runtime.apply_actions(
                            scan, actions, allowed_roots=[ROOT], hmac_secret=secret, approval_token=tok
                        )
                    finally:
                        stop.unregister_hotkey()

                self._emit(type="form_status", busy=True, text="Verifying filled values...")
                verify_scan = self._bridge_runtime.scan_active_tab(allowed_roots=[ROOT])
                summary = build_review_from_readback(verify_scan, intended, missing)
                self._emit(
                    type="form_status",
                    busy=False,
                    text=f"Ready for review ({len(summary.entries)} fields). Submit manually.",
                )
                self._emit(type="form_review", summary=summary.model_dump(mode="json"))
            except BridgeNotConnected:
                self._emit(
                    type="form_error",
                    label="Chrome isn't linked yet",
                    explanation="Open Chrome and make sure the FALTU Bridge extension is enabled.",
                    suggested_fix="Enable the extension in Chrome and retry.",
                )
                self._emit(type="form_status", busy=False, text="Not linked to Chrome.")
            except (PolicyError, BridgeError) as exc:
                self._emit(
                    type="form_error",
                    label="Action blocked or failed",
                    explanation=str(exc),
                    suggested_fix="Check the active tab and your profile, then retry.",
                )
                self._emit(type="form_status", busy=False, text="Action stopped.")

        threading.Thread(target=work, daemon=True).start()

    @pyqtSlot(str, result=str)
    def listMemory(self, kind: str = "") -> str:
        from computer_use.memory import LocalMemoryStore

        store = LocalMemoryStore(ROOT / "logs" / "dev" / "cu_memory.sqlite")
        entries = store.list_entries(kind=kind or None)  # type: ignore[arg-type]
        return json.dumps([e.model_dump(mode="json") for e in entries])

    @pyqtSlot(str, str, result=str)
    def savePreference(self, key: str, value: str) -> str:
        from computer_use.memory import LocalMemoryStore, SecretRejectedError

        store = LocalMemoryStore(ROOT / "logs" / "dev" / "cu_memory.sqlite")
        try:
            entry = store.set_preference(key, value)
            return json.dumps({"ok": True, "entry": entry.model_dump(mode="json")})
        except SecretRejectedError as exc:
            return json.dumps({"ok": False, "error": str(exc)})

    @pyqtSlot(str, str, result=str)
    def updateMemory(self, entry_id: str, value: str) -> str:
        from computer_use.memory import LocalMemoryStore, SecretRejectedError

        store = LocalMemoryStore(ROOT / "logs" / "dev" / "cu_memory.sqlite")
        try:
            entry = store.update_entry(entry_id, value)
            return json.dumps({"ok": True, "entry": entry.model_dump(mode="json")})
        except (SecretRejectedError, KeyError) as exc:
            return json.dumps({"ok": False, "error": str(exc)})

    @pyqtSlot(str, result=str)
    def deleteMemory(self, entry_id: str) -> str:
        from computer_use.memory import LocalMemoryStore

        store = LocalMemoryStore(ROOT / "logs" / "dev" / "cu_memory.sqlite")
        return json.dumps({"ok": store.delete_entry(entry_id)})

    @pyqtSlot(result=str)
    def getProfile(self) -> str:
        import computer_use.form_automation.profile as prof_mod

        mgr = prof_mod.UserProfileManager(prof_mod.DEFAULT_PROFILE_PATH)
        prof = mgr.load()
        return json.dumps(prof.model_dump(mode="json"))

    @pyqtSlot(str, str, result=str)
    def updateProfileField(self, key: str, value: str) -> str:
        import computer_use.form_automation.profile as prof_mod
        from computer_use.form_automation.models import DataOrigin

        clean_key = str(key or "").strip()
        if not clean_key:
            return json.dumps({"ok": False, "error": "Field name is required."})
        mgr = prof_mod.UserProfileManager(prof_mod.DEFAULT_PROFILE_PATH)
        prof = mgr.update_field(clean_key, str(value or ""), origin=DataOrigin.USER_PROVIDED)
        return json.dumps({"ok": True, "profile": prof.model_dump(mode="json")})

    @pyqtSlot()
    def today(self):
        threading.Thread(target=lambda: self._emit(type="today", **fetch_today()), daemon=True).start()

    @pyqtSlot(bool)
    def setPanel(self, is_open: bool):
        self.window.set_panel(is_open)

    @pyqtSlot(bool)
    def setFloatOpen(self, is_open: bool):
        self.window.set_float_open(is_open)

    @pyqtSlot(int, int)
    def dragWindow(self, dx: int, dy: int):
        self.window.move_by(dx, dy)

    @pyqtSlot(str)
    def openUrl(self, url: str):
        """Open job links or external websites in user's default browser."""
        import webbrowser
        if url and url.startswith(("http://", "https://")):
            try:
                webbrowser.open(url)
            except Exception as exc:
                print("Failed to open browser URL:", exc)

    @pyqtSlot()
    def quit(self):
        """Cleanly exit Chibi + workspace backend so nothing pops back up while gaming."""
        self._eyes_enabled = False
        self._eyes_stop.set()
        self._cancel_all_gp_approvals()
        if sys.platform == "win32" and self._popup_hotkey_thread_id:
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(self._popup_hotkey_thread_id, 0x0012, 0, 0)
            except Exception:
                pass
        try:
            self.window.hide()
        except Exception:
            pass
        _shutdown_workspace_processes(exclude_pid=os.getpid())
        QApplication.quit()


# --------------------------------------------------------------------------- #
# Window
# --------------------------------------------------------------------------- #
CLOSED = (260, 340)
FLOAT_OPENED = (576, 460)
OPENED = (740, 700)
POS_FILE = HERE.parent / ".chibi_pos.json"


class Companion(QWebEngineView):
    def __init__(self, boot: bool):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")
        
        self.page().setBackgroundColor(QColor(0, 0, 0, 0))
        s = self.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.ShowScrollBars, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)

        self.channel = QWebChannel(self.page())
        self.bridge = Bridge(self, boot)
        self.channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(self.channel)

        self._panel_open = False
        self.set_panel(False)
        self.load(QUrl.fromLocalFile(str(WEB / "index.html")))

        # Automatically wake up and ensure FALTU backend is online on boot
        threading.Thread(target=ensure_backend_running, daemon=True).start()

    def _load_pos(self) -> tuple[int, int]:
        geo = QApplication.primaryScreen().availableGeometry()
        default_x = geo.right() - CLOSED[0] - 16
        default_y = geo.bottom() - CLOSED[1] - 12
        if POS_FILE.exists():
            try:
                data = json.loads(POS_FILE.read_text(encoding="utf-8"))
                x = int(data.get("x", default_x))
                y = int(data.get("y", default_y))
                x = max(10, min(geo.right() - CLOSED[0] - 10, x))
                y = max(10, min(geo.bottom() - CLOSED[1] - 10, y))
                return x, y
            except Exception:
                pass
        return default_x, default_y

    def _save_pos(self, x: int, y: int):
        try:
            POS_FILE.write_text(json.dumps({"x": x, "y": y}), encoding="utf-8")
        except Exception:
            pass

    def closeEvent(self, event):
        if hasattr(self, "bridge") and hasattr(self.bridge, "_cancel_all_gp_approvals"):
            self.bridge._cancel_all_gp_approvals()
        super().closeEvent(event)

    def move_by(self, dx: int, dy: int):
        p = self.pos()
        nx = p.x() + dx
        ny = p.y() + dy
        geo = QApplication.primaryScreen().availableGeometry()
        nx = max(-100, min(geo.right() - 80, nx))
        ny = max(0, min(geo.bottom() - 80, ny))
        self.move(nx, ny)
        if not self._panel_open:
            self._save_pos(nx, ny)

    def set_float_open(self, is_open: bool):
        if getattr(self, "_panel_open", False):
            return
        was_float = getattr(self, "_float_open", False)
        if bool(is_open) == was_float:
            return
        self._float_open = bool(is_open)
        target_w, target_h = FLOAT_OPENED if self._float_open else CLOSED
        cur = self.geometry()
        right_edge = cur.x() + cur.width()
        bottom_edge = cur.y() + cur.height()
        geo = QApplication.primaryScreen().availableGeometry()
        nx = max(10, min(geo.right() - target_w - 10, right_edge - target_w))
        ny = max(10, min(geo.bottom() - target_h - 10, bottom_edge - target_h))
        self.setGeometry(nx, ny, target_w, target_h)

    def set_panel(self, is_open: bool):
        was_open = getattr(self, "_panel_open", False)
        self._panel_open = is_open
        if is_open:
            self._float_open = False
        target_w, target_h = OPENED if is_open else CLOSED
        geo = QApplication.primaryScreen().availableGeometry()

        if is_open and not was_open:
            cur = self.geometry()
            right_edge = cur.x() + cur.width()
            bottom_edge = cur.y() + cur.height()
            nx = max(10, min(geo.right() - target_w - 10, right_edge - target_w))
            ny = max(10, min(geo.bottom() - target_h - 10, bottom_edge - target_h))
            self.setGeometry(nx, ny, target_w, target_h)
        elif not is_open and was_open:
            cur = self.geometry()
            right_edge = cur.x() + cur.width()
            bottom_edge = cur.y() + cur.height()
            nx = max(10, min(geo.right() - target_w - 10, right_edge - target_w))
            ny = max(10, min(geo.bottom() - target_h - 10, bottom_edge - target_h))
            self.setGeometry(nx, ny, target_w, target_h)
        else:
            x, y = self._load_pos()
            self.setGeometry(x, y, target_w, target_h)


def tray_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#8a4bff"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(4, 4, 56, 56)
    p.setBrush(QColor("#ffe3d4"))
    p.drawEllipse(16, 18, 32, 30)
    p.end()
    return QIcon(pm)


def _shutdown_workspace_processes(exclude_pid: int | None = None) -> None:
    """Terminate background workspace backend/dongle python processes cleanly on user quit."""
    if sys.platform != "win32":
        return
    import subprocess
    try:
        root_str = str(ROOT).replace("'", "''")
        ps = (
            f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" "
            f"| Where-Object {{ $_.ProcessId -ne {exclude_pid or 0} -and $_.CommandLine -like '*{root_str}*' "
            f"-and ($_.CommandLine -like '*run_server.py*' -or $_.CommandLine -like '*desktop_anime_girl.py*' -or $_.CommandLine -like '*chibi*main.py*') }} "
            f"| ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}"
        )
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception:
        pass


def main():
    boot = "--boot" in sys.argv
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--ignore-gpu-blocklist --enable-gpu-rasterization")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    lock_dir = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation)
    lock_file = os.path.join(lock_dir, "faltu_chibi.pid")
    if os.path.exists(lock_file):
        try:
            old_pid = int(Path(lock_file).read_text(encoding="utf-8").strip())
            if old_pid != os.getpid():
                try:
                    h = ctypes.windll.kernel32.OpenProcess(0x0001, False, old_pid)
                    if h:
                        ctypes.windll.kernel32.TerminateProcess(h, 0)
                        ctypes.windll.kernel32.CloseHandle(h)
                except Exception:
                    pass
        except Exception:
            pass
    try:
        Path(lock_file).write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass

    win = Companion(boot)
    win.show()

    tray = QSystemTrayIcon(tray_icon(), app)
    tray.setToolTip("FALTU companion")
    menu = QMenu()
    act_show = QAction("Call her out", menu)
    act_show.triggered.connect(lambda: win.bridge._emit(type="boot", delay=0))
    act_quit = QAction("Quit until next login", menu)
    act_quit.triggered.connect(lambda: (tray.hide(), win.bridge.quit()))
    menu.addAction(act_show)
    menu.addAction(act_quit)
    tray.setContextMenu(menu)
    tray.show()

    code = app.exec()
    try:
        if os.path.exists(lock_file):
            os.remove(lock_file)
    except Exception:
        pass
    sys.exit(code)


if __name__ == "__main__":
    main()
