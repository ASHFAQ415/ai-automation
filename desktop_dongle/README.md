# FALTU 3D Chibi Desktop Companion (`desktop_dongle/`)

- **Owner of Truth:** `desktop_dongle/chibi/main.py`, `desktop_dongle/gate_schedule.py`
- **Launch:** `start_chibi.bat` (silent `pythonw.exe`, single instance via `Startup\FaltuChibi.vbs`)
- **Stop (Game Mode):** Click Power button in panel or Tray -> *Quit until next login* (or `stop_dongle.bat`)
- **Verify:** `python -m py_compile desktop_dongle/gate_schedule.py desktop_dongle/chibi/main.py`
- **Scope:** PyQt6 + Three.js Chibi UI (`Chat | Today | GATE | Dots`), weather/news/jobs feeds, GATE War Room bridge.
