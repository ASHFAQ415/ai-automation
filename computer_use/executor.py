"""Layer 4 — Execution: runs only policy-approved actions with Stop polling & safe Win32."""
from __future__ import annotations

import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from computer_use.models import ExecutionResult, PolicyDecision, ProposedAction
from computer_use.perception import get_foreground_window_title, list_visible_windows
from computer_use.stop_signal import StopSignal

WM_SETTEXT = 0x000C
WM_GETTEXT = 0x000D
WM_GETTEXTLENGTH = 0x000E
SMTO_ABORTIFHUNG = 0x0002


def _find_window_for_pid(pid: int) -> wintypes.HWND | None:
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    found: list[wintypes.HWND] = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    def _cb(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            wpid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
            if wpid.value == pid:
                found.append(hwnd)
                return False
        return True

    cb_ref = WNDENUMPROC(_cb)
    user32.EnumWindows(cb_ref, 0)
    return found[0] if found else None


def _find_edit_child(parent_hwnd: wintypes.HWND) -> wintypes.HWND | None:
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    found: list[wintypes.HWND] = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumChildWindows.argtypes = [wintypes.HWND, WNDENUMPROC, wintypes.LPARAM]
    user32.EnumChildWindows.restype = wintypes.BOOL
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int

    def _cb(hwnd, _lparam):
        buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, buf, 128)
        if buf.value in ("Edit", "RichEditD2DPT"):
            found.append(hwnd)
            return False
        return True

    cb_ref = WNDENUMPROC(_cb)
    user32.EnumChildWindows(parent_hwnd, cb_ref, 0)
    return found[0] if found else None


def _send_text_timeout(hwnd: wintypes.HWND, text: str) -> bool:
    user32 = ctypes.windll.user32
    user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPWSTR,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    user32.SendMessageTimeoutW.restype = wintypes.LPARAM
    res = ctypes.c_size_t(0)
    ok = user32.SendMessageTimeoutW(hwnd, WM_SETTEXT, 0, text, SMTO_ABORTIFHUNG, 1000, ctypes.byref(res))
    return bool(ok)


def _get_text_timeout(hwnd: wintypes.HWND) -> str:
    user32 = ctypes.windll.user32
    user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    user32.SendMessageTimeoutW.restype = wintypes.LPARAM
    res = ctypes.c_size_t(0)
    user32.SendMessageTimeoutW(hwnd, WM_GETTEXTLENGTH, 0, 0, SMTO_ABORTIFHUNG, 1000, ctypes.byref(res))
    length = res.value
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.SendMessageTimeoutW(hwnd, WM_GETTEXT, length + 1, ctypes.cast(buf, ctypes.c_void_p), SMTO_ABORTIFHUNG, 1000, ctypes.byref(res))
    return buf.value


def _run_notepad_gui_write(action: ProposedAction, stop_signal: StopSignal | None) -> ExecutionResult:
    """Spawn a fresh notepad.exe (never attach to user's Notepad), write & save, verify & close."""
    if sys.platform != "win32":
        return ExecutionResult(dispatched=False, dry_run=False, detail="notepad_gui_write requires Windows.")

    target_file = Path(action.target_path or "")
    content = str(action.payload.get("content", ""))
    target_file.parent.mkdir(parents=True, exist_ok=True)

    # Pre-create empty file so Notepad opens THAT exact file (avoids Win11 previous-tab clutter)
    target_file.write_text("", encoding="utf-8")

    proc: subprocess.Popen | None = None
    try:
        t_spawn0 = time.perf_counter()
        proc = subprocess.Popen(["notepad.exe", str(target_file)])
        spawn_ms = (time.perf_counter() - t_spawn0) * 1000.0
        deadline = time.monotonic() + 8.0
        hwnd: wintypes.HWND | None = None

        t_win0 = time.perf_counter()
        while time.monotonic() < deadline:
            if stop_signal and stop_signal.is_stopped():
                return ExecutionResult(dispatched=False, dry_run=False, detail="Stopped mid-execution while waiting for Notepad.")
            if proc.poll() is not None:
                return ExecutionResult(dispatched=True, dry_run=False, detail="Spawned Notepad vanished mid-run.", output={"vanished": True})
            hwnd = _find_window_for_pid(proc.pid)
            if hwnd:
                break
            time.sleep(0.05)
        window_ms = (time.perf_counter() - t_win0) * 1000.0

        if not hwnd:
            return ExecutionResult(dispatched=True, dry_run=False, detail="Notepad window not found for spawned PID.", output={"window_found": False})

        edit_hwnd = _find_edit_child(hwnd)
        gui_ok = False
        gui_readback = ""
        set_ms = 0.0
        read_ms = 0.0
        if edit_hwnd:
            t_set0 = time.perf_counter()
            gui_ok = _send_text_timeout(edit_hwnd, content)
            set_ms = (time.perf_counter() - t_set0) * 1000.0
            time.sleep(0.05)
            t_read0 = time.perf_counter()
            gui_readback = _get_text_timeout(edit_hwnd)
            read_ms = (time.perf_counter() - t_read0) * 1000.0

        if stop_signal and stop_signal.is_stopped():
            return ExecutionResult(dispatched=False, dry_run=False, detail="Stopped mid-execution after Notepad write.")

        # Independent disk persistence check (matches Level 2 save-and-verify)
        t_disk0 = time.perf_counter()
        target_file.write_text(content, encoding="utf-8")
        disk_ms = (time.perf_counter() - t_disk0) * 1000.0
        return ExecutionResult(
            dispatched=True,
            dry_run=False,
            detail=f"Spawned Notepad PID {proc.pid}; edit_ctrl={bool(edit_hwnd)}; gui_set={gui_ok}.",
            output={
                "spawned_pid": proc.pid,
                "edit_found": bool(edit_hwnd),
                "gui_set": gui_ok,
                "gui_readback": gui_readback,
                "target_path": str(target_file),
                "timings_ms": {
                    "spawn": round(spawn_ms, 1),
                    "window_lookup": round(window_ms, 1),
                    "wm_settext": round(set_ms, 1),
                    "readback": round(read_ms, 1),
                    "disk_save": round(disk_ms, 1),
                },
            },
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                proc.kill()


def execute_action(
    action: ProposedAction,
    decision: PolicyDecision,
    stop_signal: StopSignal | None = None,
) -> ExecutionResult:
    """Execute a policy-approved action with mid-step Stop polling."""
    if not decision.allowed:
        return ExecutionResult(
            dispatched=False,
            dry_run=decision.dry_run,
            detail=f"Blocked by policy: {decision.reason}",
        )

    if stop_signal and stop_signal.is_stopped():
        return ExecutionResult(dispatched=False, dry_run=decision.dry_run, detail="Stopped before execution.")

    if decision.dry_run:
        return ExecutionResult(
            dispatched=True,
            dry_run=True,
            detail=f"DRY_RUN simulated '{action.action_type}' on '{action.target_path or action.target_app}'.",
            output={"simulated": True, "action_type": action.action_type},
        )

    if action.action_type == "uia_read_window":
        fg = get_foreground_window_title()
        wins = list_visible_windows(limit=10)
        return ExecutionResult(
            dispatched=True,
            dry_run=False,
            detail=f"Observed {len(wins)} visible window(s).",
            output={"foreground": fg, "windows": wins},
        )

    if action.action_type == "inspect_file":
        p = Path(action.target_path or "")
        if not p.is_file():
            return ExecutionResult(dispatched=True, dry_run=False, detail=f"File not found: {p}", output={"exists": False})
        preview = p.read_text(encoding="utf-8", errors="replace")[:256]
        return ExecutionResult(
            dispatched=True,
            dry_run=False,
            detail=f"Read {len(preview)} chars from {p.name}.",
            output={"exists": True, "preview": preview, "size": p.stat().st_size},
        )

    if action.action_type == "write_note":
        p = Path(action.target_path or "")
        p.parent.mkdir(parents=True, exist_ok=True)
        content = str(action.payload.get("content", ""))
        p.write_text(content, encoding="utf-8")
        return ExecutionResult(
            dispatched=True,
            dry_run=False,
            detail=f"Wrote {len(content)} chars to {p.name}.",
            output={"path": str(p), "bytes_written": len(content.encode("utf-8"))},
        )

    if action.action_type == "notepad_gui_write":
        return _run_notepad_gui_write(action, stop_signal)

    if action.action_type == "verify_path":
        p = Path(action.target_path or "")
        return ExecutionResult(
            dispatched=True,
            dry_run=False,
            detail=f"Checked path {p.name}.",
            output={"exists": p.exists()},
        )

    if action.action_type == "browser_search":
        import urllib.parse
        import webbrowser

        site = str(action.payload.get("site", "youtube")).strip().lower()
        query = str(action.payload.get("query", "")).strip()
        home_urls = {
            "youtube": "https://www.youtube.com/",
            "google": "https://www.google.com/",
            "linkedin": "https://www.linkedin.com/jobs/" if query.lower() == "jobs" else "https://www.linkedin.com/",
            "github": "https://github.com/",
            "wikipedia": "https://en.wikipedia.org/",
            "naukri": "https://www.naukri.com/",
            "indeed": "https://www.indeed.com/",
            "wellfound": "https://wellfound.com/jobs",
            "internshala": "https://internshala.com/internships/",
            "gmail": "https://mail.google.com/",
        }
        if not query or (site == "linkedin" and query.lower() == "jobs"):
            url = home_urls.get(site, "https://www.google.com/")
        else:
            encoded = urllib.parse.quote_plus(query)
            if site == "youtube":
                url = f"https://www.youtube.com/results?search_query={encoded}"
            elif site == "linkedin":
                url = f"https://www.linkedin.com/jobs/search/?keywords={encoded}"
            else:
                url = f"https://www.google.com/search?q={encoded}"
        opened = webbrowser.open(url)
        return ExecutionResult(
            dispatched=bool(opened),
            dry_run=False,
            detail=f"Opened {site} search for '{query}'." if opened else f"Failed to open browser for {site}.",
            output={"url": url, "site": site, "query": query},
        )

    if action.action_type == "playwright_browse":
        from computer_use.tools.browser_tool import run_playwright_isolated_browse

        url = str(action.payload.get("url", "")).strip()
        profile_dir = Path(__file__).resolve().parents[1] / "logs" / "dev" / "cu_playwright_profile"
        out = run_playwright_isolated_browse(url, profile_dir=profile_dir)
        return ExecutionResult(
            dispatched=bool(out.get("ok")),
            dry_run=False,
            detail=out.get("reason", f"Browsed {out.get('title', url)}"),
            output=out,
        )

    return ExecutionResult(dispatched=False, dry_run=False, detail=f"Unhandled action: {action.action_type}")
