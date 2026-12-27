"""FALTU Desktop Dongle — Tkinter UI.

A floating, always-on-top chat window that speaks to FALTU's backend.
Designed to look clean on Windows 11 dark mode.
"""
from __future__ import annotations

import asyncio
import sys
import threading
import tkinter as tk
from tkinter import scrolledtext, ttk
from typing import Callable, Awaitable
import logging

logger = logging.getLogger("dongle.ui")

# ── Colour palette (dark theme) ────────────────────────────────────────────────
DARK = {
    "bg":           "#0F0F14",
    "surface":      "#1A1A24",
    "surface2":     "#252533",
    "accent":       "#6366F1",
    "accent_hover": "#818CF8",
    "text":         "#E2E8F0",
    "subtext":      "#94A3B8",
    "user_bubble":  "#1E3A5F",
    "bot_bubble":   "#1A1A2E",
    "border":       "#2D2D40",
    "success":      "#10B981",
    "error":        "#EF4444",
    "warning":      "#F59E0B",
}

LIGHT = {
    "bg":           "#F8FAFC",
    "surface":      "#FFFFFF",
    "surface2":     "#F1F5F9",
    "accent":       "#6366F1",
    "accent_hover": "#4F46E5",
    "text":         "#0F172A",
    "subtext":      "#64748B",
    "user_bubble":  "#DBEAFE",
    "bot_bubble":   "#F1F5F9",
    "border":       "#E2E8F0",
    "success":      "#10B981",
    "error":        "#EF4444",
    "warning":      "#F59E0B",
}


class DongleUI:
    """Main chat window for the FALTU desktop dongle."""

    def __init__(
        self,
        *,
        theme: str = "dark",
        always_on_top: bool = True,
        width: int = 480,
        height: int = 640,
        title: str = "FALTU Agent",
        on_message: Callable[[str], Awaitable[str]] | None = None,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        self.colors = DARK if theme == "dark" else LIGHT
        self.on_message = on_message         # async callback(str) -> str
        self.loop = loop or asyncio.new_event_loop()
        self._busy = False

        # ── Root window ───────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.title(title)
        self.root.geometry(f"{width}x{height}+80+80")
        self.root.configure(bg=self.colors["bg"])
        self.root.attributes("-topmost", always_on_top)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self.root.resizable(True, True)
        self.root.minsize(360, 400)

        # Remove default title bar decorations on Windows for clean look
        # (keep standard bar so user can drag; skip overrideredirect)

        self._build_ui(width, height)

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self, width: int, height: int) -> None:
        c = self.colors

        # ── Header bar ───────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=c["surface"], height=52)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="⬡ FALTU",
            fg=c["accent"],
            bg=c["surface"],
            font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT, padx=16, pady=12)

        self._status_dot = tk.Label(
            header, text="●", fg=c["warning"], bg=c["surface"], font=("Segoe UI", 10)
        )
        self._status_dot.pack(side=tk.LEFT)
        self._status_label = tk.Label(
            header,
            text="Connecting…",
            fg=c["subtext"],
            bg=c["surface"],
            font=("Segoe UI", 9),
        )
        self._status_label.pack(side=tk.LEFT, padx=4)

        tk.Button(
            header,
            text="✕",
            command=self.hide,
            bg=c["surface"],
            fg=c["subtext"],
            activeforeground=c["error"],
            activebackground=c["surface"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI", 11),
            cursor="hand2",
        ).pack(side=tk.RIGHT, padx=12)

        # ── Separator ────────────────────────────────────────────────────────
        tk.Frame(self.root, bg=c["border"], height=1).pack(fill=tk.X)

        # ── Chat area ────────────────────────────────────────────────────────
        chat_frame = tk.Frame(self.root, bg=c["bg"])
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self._chat = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg=c["bg"],
            fg=c["text"],
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=8,
            insertbackground=c["text"],
            selectbackground=c["accent"],
        )
        self._chat.pack(fill=tk.BOTH, expand=True)

        # Tag styles for bubbles
        self._chat.tag_configure("user", foreground=c["text"],
                                 background=c["user_bubble"],
                                 lmargin1=48, lmargin2=48, rmargin=8,
                                 spacing1=4, spacing3=4, relief=tk.FLAT)
        self._chat.tag_configure("bot", foreground=c["text"],
                                 background=c["bot_bubble"],
                                 lmargin1=8, lmargin2=8, rmargin=48,
                                 spacing1=4, spacing3=4)
        self._chat.tag_configure("system", foreground=c["subtext"],
                                 font=("Segoe UI", 8, "italic"),
                                 justify=tk.CENTER, spacing1=2, spacing3=2)
        self._chat.tag_configure("label_user", foreground=c["accent"],
                                 font=("Segoe UI", 8, "bold"),
                                 lmargin1=48)
        self._chat.tag_configure("label_bot", foreground=c["subtext"],
                                 font=("Segoe UI", 8, "bold"),
                                 lmargin1=8)

        # ── Bottom input bar ──────────────────────────────────────────────────
        bottom = tk.Frame(self.root, bg=c["surface"], pady=10)
        bottom.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Frame(self.root, bg=c["border"], height=1).pack(fill=tk.X, side=tk.BOTTOM)

        self._entry = tk.Text(
            bottom,
            height=3,
            font=("Segoe UI", 10),
            bg=c["surface2"],
            fg=c["text"],
            insertbackground=c["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=6,
            wrap=tk.WORD,
        )
        self._entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(12, 6))
        self._entry.bind("<Return>", self._on_enter)
        self._entry.bind("<Shift-Return>", lambda e: None)  # allow newline

        self._send_btn = tk.Button(
            bottom,
            text="Send",
            command=self._on_send,
            bg=c["accent"],
            fg="#FFFFFF",
            activebackground=c["accent_hover"],
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            padx=14,
            pady=6,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        )
        self._send_btn.pack(side=tk.RIGHT, padx=(0, 12))

        # ── Keyboard shortcut hint ────────────────────────────────────────────
        tk.Label(
            self.root,
            text="Ctrl+Shift+F  to toggle  |  Shift+Enter for newline",
            fg=c["subtext"],
            bg=c["bg"],
            font=("Segoe UI", 7),
        ).pack(side=tk.BOTTOM, pady=(0, 2))

        # ── Welcome message ───────────────────────────────────────────────────
        self._append_system("FALTU Agent ready. Type a message or /swarm <task>.")

    # ── Chat helpers ──────────────────────────────────────────────────────────

    def _append_system(self, text: str) -> None:
        self._chat.configure(state=tk.NORMAL)
        self._chat.insert(tk.END, f"\n{text}\n", "system")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    def _append_user(self, text: str) -> None:
        self._chat.configure(state=tk.NORMAL)
        self._chat.insert(tk.END, "\nYou\n", "label_user")
        self._chat.insert(tk.END, f"{text}\n", "user")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    def _append_bot(self, text: str) -> None:
        self._chat.configure(state=tk.NORMAL)
        self._chat.insert(tk.END, "\nFALTU\n", "label_bot")
        self._chat.insert(tk.END, f"{text}\n", "bot")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    # ── Input handling ────────────────────────────────────────────────────────

    def _on_enter(self, event: tk.Event) -> str:
        if event.state & 0x1:          # Shift held → insert newline
            return
        self._on_send()
        return "break"

    def _on_send(self) -> None:
        raw = self._entry.get("1.0", tk.END).strip()
        if not raw or self._busy:
            return
        self._entry.delete("1.0", tk.END)
        self._send_message(raw)

    def _send_message(self, text: str) -> None:
        self._append_user(text)
        self._set_busy(True)

        if self.on_message:
            # Run the async callback in the event-loop thread
            future = asyncio.run_coroutine_threadsafe(
                self._async_send(text), self.loop
            )
            future.add_done_callback(self._on_reply_done)
        else:
            self._append_bot("(no backend connected)")
            self._set_busy(False)

    async def _async_send(self, text: str) -> str:
        if self.on_message:
            return await self.on_message(text)
        return "(no backend)"

    def _on_reply_done(self, future) -> None:
        try:
            reply = future.result()
        except Exception as exc:
            reply = f"❌ Error: {exc}"
        # Schedule UI update back on the Tk main thread
        self.root.after(0, self._append_bot, reply)
        self.root.after(0, self._set_busy, False)

    # ── Status bar ────────────────────────────────────────────────────────────

    def set_status(self, text: str, *, ok: bool | None = None) -> None:
        """Update the header status indicator."""
        def _update():
            self._status_label.configure(text=text)
            if ok is True:
                self._status_dot.configure(fg=self.colors["success"])
            elif ok is False:
                self._status_dot.configure(fg=self.colors["error"])
            else:
                self._status_dot.configure(fg=self.colors["warning"])
        self.root.after(0, _update)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self._send_btn.configure(state=state)
        if busy:
            self._append_system("🤔 Thinking…")

    # ── Window visibility ─────────────────────────────────────────────────────

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self._entry.focus_set()

    def hide(self) -> None:
        self.root.withdraw()

    def toggle(self) -> None:
        if self.root.state() == "withdrawn":
            self.show()
        else:
            self.hide()

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        self.root.mainloop()

