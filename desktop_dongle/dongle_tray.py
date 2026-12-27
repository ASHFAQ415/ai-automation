"""FALTU Desktop Dongle — System-tray icon helper.

Wraps pystray to give a system-tray icon with a right-click menu.
The icon is generated programmatically from Pillow so there is no
external image file dependency.
"""
from __future__ import annotations

import threading
from typing import Callable

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    _PYSTRAY_OK = True
except ImportError:
    _PYSTRAY_OK = False

try:
    from dongle_config import CONFIG
except ImportError:
    from desktop_dongle.dongle_config import CONFIG


def _make_icon(size: int = 64, color: str = "#6366F1") -> "Image.Image":
    """Generate a simple circular tray icon with a lightning bolt."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Circle background
    draw.ellipse([2, 2, size - 2, size - 2], fill=color)
    # Simple 'F' letter for FALTU
    draw.text(
        (size // 2 - 8, size // 2 - 10),
        "F",
        fill="white",
        font=None,  # default PIL bitmap font
    )
    return img


class DongleTray:
    """System-tray icon that controls the dongle window."""

    def __init__(
        self,
        *,
        on_show: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._on_show = on_show
        self._on_quit = on_quit
        self._icon: "pystray.Icon | None" = None

    def start(self) -> None:
        if not _PYSTRAY_OK:
            return          # gracefully degrade if pystray not installed

        icon_image = _make_icon()

        menu = pystray.Menu(
            pystray.MenuItem("Show FALTU Agent", self._show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._quit),
        )

        self._icon = pystray.Icon(
            name="FALTU",
            icon=icon_image,
            title=CONFIG.tray_tooltip,
            menu=menu,
        )
        # pystray.Icon.run() blocks, so it must be called from its own thread
        tray_thread = threading.Thread(
            target=self._icon.run, daemon=True, name="faltu-tray"
        )
        tray_thread.start()

    def _show(self, icon=None, item=None) -> None:
        self._on_show()

    def _quit(self, icon=None, item=None) -> None:
        if self._icon:
            self._icon.stop()
        self._on_quit()

    def stop(self) -> None:
        if self._icon:
            self._icon.stop()

