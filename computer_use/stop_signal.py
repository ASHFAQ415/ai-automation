"""Principle 7: Hard Stop Path with Win32 RegisterHotKey (no keylogger hook)."""
from __future__ import annotations

import ctypes
import sys
import threading
from ctypes import wintypes
from pathlib import Path

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
VK_S = 0x53


class StopSignal:
    """Thread-safe + optional file-backed global stop switch with Win32 RegisterHotKey."""

    def __init__(self, flag_file: Path | None = None, require_hotkey: bool = False) -> None:
        self._event = threading.Event()
        self._flag_file = flag_file
        self.require_hotkey = require_hotkey
        self.hotkey_registered = False
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._hotkey_id = 1

    def request_stop(self) -> None:
        self._event.set()
        if self._flag_file is not None:
            self._flag_file.parent.mkdir(parents=True, exist_ok=True)
            self._flag_file.write_text("STOP", encoding="utf-8")

    def reset(self) -> None:
        """Explicitly clear both in-memory stop event and any stale stop file."""
        self._event.clear()
        if self._flag_file is not None and self._flag_file.exists():
            self._flag_file.unlink()

    def is_stopped(self) -> bool:
        if self._event.is_set():
            return True
        if self._flag_file is not None and self._flag_file.exists():
            return True
        return False

    def register_hotkey(self, vk_code: int = VK_S, modifiers: int = MOD_CONTROL | MOD_ALT | MOD_NOREPEAT) -> bool:
        """Register a Win32 RegisterHotKey on a dedicated message-loop thread."""
        if sys.platform != "win32":
            return False
        if self.hotkey_registered:
            return True

        ready = threading.Event()
        result_box = [False]

        def _msg_loop() -> None:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
            user32.RegisterHotKey.restype = wintypes.BOOL
            user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.UnregisterHotKey.restype = wintypes.BOOL
            user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
            user32.GetMessageW.restype = wintypes.BOOL
            kernel32.GetCurrentThreadId.restype = wintypes.DWORD

            self._thread_id = kernel32.GetCurrentThreadId()
            ok = bool(user32.RegisterHotKey(None, self._hotkey_id, modifiers, vk_code))
            result_box[0] = ok
            self.hotkey_registered = ok
            ready.set()
            if not ok:
                return

            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY and msg.wParam == self._hotkey_id:
                    self.request_stop()
            user32.UnregisterHotKey(None, self._hotkey_id)
            self.hotkey_registered = False

        self._thread = threading.Thread(target=_msg_loop, daemon=True)
        self._thread.start()
        ready.wait(timeout=2.0)
        return result_box[0]

    def unregister_hotkey(self) -> None:
        if sys.platform == "win32" and self._thread_id:
            user32 = ctypes.windll.user32
            user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user32.PostThreadMessageW.restype = wintypes.BOOL
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            if self._thread:
                self._thread.join(timeout=1.5)
            self._thread_id = None
            self.hotkey_registered = False
