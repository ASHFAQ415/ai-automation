# Incident & Failure Log (`logs/dev/`)

Every failure records: **Incident -> Root Cause -> Fix -> Regression Guard**.

| Date | Incident | Root Cause | Fix | Regression Guard |
|---|---|---|---|---|
| 2026-12-06 | `Mat_Skin` & `Mat_Sash` exported as greyscale AO with black streaks | Khronos glTF exporter dropped `ShaderNodeMix (MULTIPLY)` | Switched to glTF-native Principled BSDF `Base Color` + 4K normal maps; separated `Mat_Buttons` | Clean-scene Blender reimport verification |
| 2026-12-10 | Chibi `Start Diagnostic Round 1` replied *"Please answer the questions above."* | Routed to general backend `intelligence` dot without GATE context | Added deterministic `handle_gate_chat()` in `gate_schedule.py` + `app.js` auto-refresh | `verify_all_wiring.py` (`START_OK: True`) |
| 2026-12-12 | Repeated CMD popups at Windows boot & `Errno 10048` in `server.log` | `CREATE_NO_WINDOW \| DETACHED_PROCESS` allowed child consoles; duplicate `HKCU\Run` & `FaltuChibi.vbs` raced | Used `CREATE_NO_WINDOW` only, added `_is_port_in_use(8000)`, removed duplicate `HKCU\Run` keys | `py_compile` + Startup registry check |
