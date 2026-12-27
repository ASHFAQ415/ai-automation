"""FALTU Mini Cutie Robot Widget UI.

Features:
1. Floating Mini Cutie Robot Avatar:
   - Positioned on the right edge of screen.
   - Frameless, true transparent circular avatar with cute animated glowing robot face.
   - Animated blinking cyan eyes, cute pink blushing cheeks, animated antenna orb.
   - Hover glow effect & subtle floating bobbing animation.
   - Draggable anywhere across the screen.
   - Click or right-click to slide open / close the Updates Panel sideways.

2. Sideways Popping Updates & News Flyout:
   - Frameless, modern rounded card sliding out from the side of the robot.
   - Clean gradient header with close, refresh, and collapse buttons.
   - Formatted cards for Today's News, Project Alerts, and Weather.
   - Quick input to chat with FALTU dots (/swarm, /news, or general questions).
"""
from __future__ import annotations

import asyncio
import math
import sys
import threading
import tkinter as tk
from tkinter import scrolledtext
from typing import Callable, Awaitable
import logging

try:
    from dongle_config import CONFIG
    from news_service import format_daily_briefing, fetch_daily_briefing
except ImportError:
    from desktop_dongle.dongle_config import CONFIG
    from desktop_dongle.news_service import format_daily_briefing, fetch_daily_briefing

logger = logging.getLogger("dongle.cutie_robot")

DARK = {
    "bg":           "#0C0D14",
    "surface":      "#151722",
    "surface2":     "#1F2232",
    "accent":       "#6366F1",
    "accent_hover": "#818CF8",
    "text":         "#F1F5F9",
    "subtext":      "#94A3B8",
    "user_bubble":  "#1E293B",
    "bot_bubble":   "#181B2A",
    "border":       "#272B40",
    "success":      "#10B981",
    "error":        "#F43F5E",
    "warning":      "#F59E0B",
    
    # Cute Robot Palette
    "head":         "#1E2235",
    "head_outline": "#4F46E5",
    "face":         "#0B0D17",
    "eye":          "#38BDF8",
    "eye_pupil":    "#FFFFFF",
    "eye_glow":     "#0284C7",
    "blush":        "#F43F5E",
    "antenna_glow": "#A855F7",
}

class MiniCutieRobotUI:
    """Floating Desktop Mini Cutie Robot with sideways popping updates."""

    def __init__(
        self,
        *,
        on_message: Callable[[str], Awaitable[str]] | None = None,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        self.colors = DARK
        self.on_message = on_message
        self.loop = loop or asyncio.new_event_loop()
        self._busy = False
        self._blink_state = False
        self._flyout_visible = False
        self._bob_angle = 0.0

        # ── 1. Create Robot Floating Head Window ──────────────────────────────
        self.root = tk.Tk()
        self.root.title("FALTU Cutie Robot")
        self.root.overrideredirect(True)       # Frameless
        self.root.attributes("-topmost", True) # Always on top
        
        # Transparent background key for circular cut-out
        self._trans_color = "#000001"
        try:
            self.root.wm_attributes("-transparentcolor", self._trans_color)
            self.root.configure(bg=self._trans_color)
        except Exception:
            self._trans_color = self.colors["bg"]
            self.root.configure(bg=self._trans_color)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.robot_size = CONFIG.widget_size
        
        # Position by default on the right edge, slightly above taskbar
        self.pos_x = screen_w - self.robot_size - CONFIG.widget_margin_right
        self.pos_y = screen_h - self.robot_size - CONFIG.widget_margin_bottom
        self._base_pos_y = self.pos_y
        self.root.geometry(f"{self.robot_size}x{self.robot_size}+{self.pos_x}+{self.pos_y}")

        # Drag tracking
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._is_dragging = False

        # Canvas for drawing cute robot
        self._canvas = tk.Canvas(
            self.root,
            width=self.robot_size,
            height=self.robot_size,
            bg=self._trans_color,
            highlightthickness=0,
            cursor="hand2",
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        self._canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self._canvas.bind("<B1-Motion>", self._on_drag_motion)
        self._canvas.bind("<ButtonRelease-1>", self._on_click_robot)
        self._canvas.bind("<Button-3>", lambda e: self.toggle_flyout())

        # ── 2. Create Sideways Popping Flyout Panel ───────────────────────────
        self.flyout = tk.Toplevel(self.root)
        self.flyout.title("Daily Updates")
        self.flyout.overrideredirect(True)       # Frameless card
        self.flyout.attributes("-topmost", True)
        self.flyout.configure(bg=self.colors["border"])
        self.flyout.withdraw()

        self._build_flyout_ui()

        # Start animations
        self._draw_robot()
        self._animate_blink()
        self._animate_bob()

        # Auto-load news in background
        self.root.after(600, self._load_initial_news)

    # ── Cute Robot Drawing & Animation ───────────────────────────────────────

    def _draw_robot(self) -> None:
        c = self.colors
        s = self.robot_size
        self._canvas.delete("all")

        # Antenna
        cx, cy = s // 2, (s // 2) + 2
        self._canvas.create_line(cx, 12, cx, 4, fill=c["head_outline"], width=3)
        # Antenna glowing orb
        self._canvas.create_oval(cx - 5, 2, cx + 5, 12, fill=c["antenna_glow"], outline="#E9D5FF", width=1)

        # Ears / Side bolts
        self._canvas.create_rectangle(cx - 30, cy - 6, cx - 25, cy + 6, fill=c["accent"], outline="")
        self._canvas.create_rectangle(cx + 25, cy - 6, cx + 30, cy + 6, fill=c["accent"], outline="")

        # Cute rounded head
        self._canvas.create_oval(
            cx - 27, cy - 23, cx + 27, cy + 25,
            fill=c["head"],
            outline=c["head_outline"],
            width=2,
        )

        # Glass visor
        self._canvas.create_rectangle(
            cx - 20, cy - 13, cx + 20, cy + 13,
            fill=c["face"],
            outline=c["border"],
            width=1,
        )

        # Cute blushing cheeks
        self._canvas.create_oval(cx - 18, cy + 4, cx - 11, cy + 9, fill=c["blush"], outline="")
        self._canvas.create_oval(cx + 11, cy + 4, cx + 18, cy + 9, fill=c["blush"], outline="")

        # Big Cutie Eyes
        eye1_x = cx - 10
        eye2_x = cx + 10
        eye_y = cy - 2
        eye_r = 5

        if self._blink_state:
            # Cute happy curved blink line ^ ^
            self._canvas.create_arc(eye1_x - 5, eye_y - 4, eye1_x + 5, eye_y + 4, start=0, extent=180, style=tk.ARC, outline=c["eye"], width=2)
            self._canvas.create_arc(eye2_x - 5, eye_y - 4, eye2_x + 5, eye_y + 4, start=0, extent=180, style=tk.ARC, outline=c["eye"], width=2)
        else:
            # Open glowing round eyes with pupil highlight
            for ex in (eye1_x, eye2_x):
                self._canvas.create_oval(ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r, fill=c["eye"], outline=c["eye_glow"], width=1)
                # Pupil shiny light reflection
                self._canvas.create_oval(ex - 3, eye_y - 3, ex - 1, eye_y - 1, fill=c["eye_pupil"], outline="")

        # Little smiling mouth
        self._canvas.create_arc(cx - 5, cy + 2, cx + 5, cy + 10, start=180, extent=180, style=tk.ARC, outline=c["eye"], width=2)

    def _animate_blink(self) -> None:
        self._blink_state = not self._blink_state
        self._draw_robot()
        delay = 140 if self._blink_state else 3400
        self.root.after(delay, self._animate_blink)

    def _animate_bob(self) -> None:
        """Gentle gentle floating bob effect when resting."""
        if not self._is_dragging:
            self._bob_angle += 0.15
            offset = int(math.sin(self._bob_angle) * 3)
            current_y = self._base_pos_y + offset
            self.root.geometry(f"+{self.pos_x}+{current_y}")
        self.root.after(60, self._animate_bob)

    # ── Drag & Click ─────────────────────────────────────────────────────────

    def _on_drag_start(self, event: tk.Event) -> None:
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._is_dragging = False

    def _on_drag_motion(self, event: tk.Event) -> None:
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        if abs(dx) > 3 or abs(dy) > 3:
            self._is_dragging = True
            self.pos_x += dx
            self._base_pos_y += dy
            self.pos_y = self._base_pos_y
            self.root.geometry(f"+{self.pos_x}+{self.pos_y}")
            if self._flyout_visible:
                self._reposition_flyout()

    def _on_click_robot(self, event: tk.Event) -> None:
        if not self._is_dragging:
            self.toggle_flyout()

    # ── Sideways Popping Flyout Panel ─────────────────────────────────────────

    def _build_flyout_ui(self) -> None:
        c = self.colors

        # Card container with inner padding for 1px sleek border
        card = tk.Frame(self.flyout, bg=c["bg"], padx=1, pady=1)
        card.pack(fill=tk.BOTH, expand=True)

        # Header bar
        header = tk.Frame(card, bg=c["surface"], height=46)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="✨ FALTU Daily Briefing",
            fg=c["accent"],
            bg=c["surface"],
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT, padx=12, pady=8)

        self._status_badge = tk.Label(
            header,
            text="Online",
            fg=c["success"],
            bg=c["surface"],
            font=("Segoe UI", 8),
        )
        self._status_badge.pack(side=tk.LEFT, padx=4)

        # Close button
        tk.Button(
            header,
            text="✕",
            command=self.hide_flyout,
            bg=c["surface"],
            fg=c["subtext"],
            activeforeground=c["error"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI", 9),
            cursor="hand2",
        ).pack(side=tk.RIGHT, padx=10)

        # Refresh news button
        tk.Button(
            header,
            text="↻ News",
            command=self._load_initial_news,
            bg=c["surface2"],
            fg=c["text"],
            relief=tk.FLAT,
            bd=0,
            padx=6,
            pady=2,
            font=("Segoe UI", 8),
            cursor="hand2",
        ).pack(side=tk.RIGHT, padx=4)

        tk.Frame(card, bg=c["border"], height=1).pack(fill=tk.X)

        # Scrolled chat and updates area
        chat_frame = tk.Frame(card, bg=c["bg"])
        chat_frame.pack(fill=tk.BOTH, expand=True)

        self._chat = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg=c["bg"],
            fg=c["text"],
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
            insertbackground=c["text"],
        )
        self._chat.pack(fill=tk.BOTH, expand=True)

        # Tag styles
        self._chat.tag_configure("headline_card", foreground="#38BDF8", font=("Segoe UI", 9, "bold"))
        self._chat.tag_configure("news_title", foreground="#E2E8F0", font=("Segoe UI", 9))
        self._chat.tag_configure("source_tag", foreground="#818CF8", font=("Segoe UI", 8, "italic"))
        self._chat.tag_configure("user", foreground=c["text"], background=c["user_bubble"], lmargin1=16, lmargin2=16, spacing1=3, spacing3=3)
        self._chat.tag_configure("bot", foreground=c["text"], background=c["bot_bubble"], lmargin1=6, lmargin2=6, spacing1=3, spacing3=3)

        # Bottom Input Bar
        bottom = tk.Frame(card, bg=c["surface"], pady=6)
        bottom.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Frame(card, bg=c["border"], height=1).pack(fill=tk.X, side=tk.BOTTOM)

        self._entry = tk.Text(
            bottom,
            height=2,
            font=("Segoe UI", 9),
            bg=c["surface2"],
            fg=c["text"],
            insertbackground=c["text"],
            relief=tk.FLAT,
            bd=0,
            padx=8,
            pady=4,
            wrap=tk.WORD,
        )
        self._entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 4))
        self._entry.bind("<Return>", self._on_enter)

        self._send_btn = tk.Button(
            bottom,
            text="Ask",
            command=self._on_send,
            bg=c["accent"],
            fg="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        self._send_btn.pack(side=tk.RIGHT, padx=(0, 8))

    def _reposition_flyout(self) -> None:
        """Position sideways next to the robot."""
        fw = CONFIG.flyout_width
        fh = CONFIG.flyout_height
        screen_w = self.root.winfo_screenwidth()
        
        # If robot is on right half of screen, pop out to the LEFT of the robot
        if self.pos_x > screen_w // 2:
            fx = self.pos_x - fw - 14
        else:
            fx = self.pos_x + self.robot_size + 14

        fy = max(20, self._base_pos_y - fh + self.robot_size)
        self.flyout.geometry(f"{fw}x{fh}+{fx}+{fy}")

    def toggle_flyout(self) -> None:
        if self._flyout_visible:
            self.hide_flyout()
        else:
            self.show_flyout()

    def show_flyout(self) -> None:
        self._reposition_flyout()
        self.flyout.deiconify()
        self.flyout.lift()
        self.flyout.focus_force()
        self._entry.focus_set()
        self._flyout_visible = True

    def hide_flyout(self) -> None:
        self.flyout.withdraw()
        self._flyout_visible = False

    # ── Daily Briefing & Chat ─────────────────────────────────────────────────

    def _load_initial_news(self) -> None:
        def _fetch():
            try:
                briefing_text = format_daily_briefing()
            except Exception as e:
                briefing_text = f"🤖 Good day, Ashfaq!\n\nReady to assist you today.\nError loading RSS: {e}"
            self.root.after(0, self._append_briefing, briefing_text)

        threading.Thread(target=_fetch, daemon=True).start()

    def _append_briefing(self, text: str) -> None:
        self._chat.configure(state=tk.NORMAL)
        self._chat.delete("1.0", tk.END)
        self._chat.insert(tk.END, f"{text}\n\n", "news_title")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    def _on_enter(self, event: tk.Event) -> str:
        if event.state & 0x1:
            return
        self._on_send()
        return "break"

    def _on_send(self) -> None:
        raw = self._entry.get("1.0", tk.END).strip()
        if not raw or self._busy:
            return
        self._entry.delete("1.0", tk.END)

        self._chat.configure(state=tk.NORMAL)
        self._chat.insert(tk.END, f"\nYou: {raw}\n", "user")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

        if self.on_message:
            self._busy = True
            self._send_btn.configure(state=tk.DISABLED)
            future = asyncio.run_coroutine_threadsafe(self.on_message(raw), self.loop)
            future.add_done_callback(self._on_reply_done)
        else:
            self._append_bot("(backend offline)")

    def _on_reply_done(self, future) -> None:
        try:
            reply = future.result()
        except Exception as exc:
            reply = f"❌ Error: {exc}"
        self.root.after(0, self._append_bot, reply)
        self.root.after(0, self._set_busy, False)

    def _append_bot(self, text: str) -> None:
        self._chat.configure(state=tk.NORMAL)
        self._chat.insert(tk.END, f"\nFALTU: {text}\n", "bot")
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._send_btn.configure(state=tk.NORMAL if not busy else tk.DISABLED)

    def set_status(self, text: str, *, ok: bool | None = None) -> None:
        def _update():
            self._status_badge.configure(text=text)
            if ok is True:
                self._status_badge.configure(fg=self.colors["success"])
            elif ok is False:
                self._status_badge.configure(fg=self.colors["error"])
            else:
                self._status_badge.configure(fg=self.colors["warning"])
        self.root.after(0, _update)

    def run(self) -> None:
        self.root.mainloop()
