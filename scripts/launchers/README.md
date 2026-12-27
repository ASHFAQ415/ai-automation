# Launchers (`scripts/launchers/`)

All Windows launchers and CLI entrypoints live here so the repository root stays minimal. Every primary launcher below automatically resolves the repo root (`%~dp0..\..`).

## Primary Launchers
- `run_system.bat` — Full system (Ollama + FastAPI + Telegram + Chibi + Hermes)
- `run_local.bat` — Alias calling `run_system.bat`
- `run_tests.bat` — Backend verification pytest suite (`TEST_MODE=true`)
- `start_chibi.bat` / `start_chibi.cmd` — 3D Chibi desktop companion
- `start_gate_app.bat` — GATE 2027 CS Study Studio (`http://localhost:3027`)
- `vibe_team.bat` / `vibe_team.py` — Developer CLI

## Setup & Legacy Scripts
- `install_startup.bat` / `uninstall_startup.bat` / `uninstall_chibi.bat` / `setup_chibi.bat`
- `start_dongle.bat` / `start_dongle.cmd` / `stop_dongle.bat`
- `start_live_clipper.bat` / `start_live_clipper.ps1` / `open_clips.bat`
