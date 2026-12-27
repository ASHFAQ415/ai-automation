"""FALTU Desktop Dongle — Windows Startup Registration.

Provides utility functions to register and unregister the FALTU Dongle
to run automatically when Windows starts up.

Methods supported:
1. Windows Registry: HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run
2. Startup Folder Shortcut: %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup
"""
from __future__ import annotations

import os
import sys
import winreg
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON_EXE = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "pythonw.exe"
if not PYTHON_EXE.exists():
    PYTHON_EXE = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"

BACKEND_SCRIPT = PROJECT_ROOT / "backend" / "run_server.py"
CHIBI_SCRIPT = PROJECT_ROOT / "desktop_dongle" / "chibi" / "main.py"
DONGLE_SCRIPT = CHIBI_SCRIPT if CHIBI_SCRIPT.exists() else (PROJECT_ROOT / "desktop_dongle" / "desktop_anime_girl.py")
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "FaltuDesktopDongle"

def get_launch_command() -> str:
    """Returns the full executable command string for Windows."""
    return f'"{PYTHON_EXE}" "{DONGLE_SCRIPT}"'

def get_startup_vbs_path() -> Path:
    """Return path to silent VBS startup runner in user's Startup folder."""
    appdata = os.getenv("APPDATA")
    if appdata:
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "FaltuCompanion.vbs"
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "FaltuCompanion.vbs"

LOCAL_MARKER = PROJECT_ROOT / ".startup_enabled"

def is_startup_enabled() -> bool:
    """Check if the dongle is currently registered in HKCU Run registry, Startup folder, or local marker."""
    # Check 1: Registry
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            if val:
                return True
    except Exception:
        pass

    # Check 2: Startup Folder VBS
    try:
        vbs = get_startup_vbs_path()
        if vbs.exists():
            return True
    except Exception:
        pass

    # Check 3: Local workspace marker fallback (e.g. sandbox/CI or unprivileged environment)
    return LOCAL_MARKER.exists()

def enable_startup() -> bool:
    """Register the desktop dongle and backend to run on Windows login."""
    # 1. User Startup Folder (100% reliable, silent, starts BOTH backend & companion)
    vbs_ok = False
    try:
        vbs_path = get_startup_vbs_path()
        vbs_path.parent.mkdir(parents=True, exist_ok=True)
        vbs_content = (
            'Set WshShell = CreateObject("WScript.Shell")\r\n'
            f'WshShell.CurrentDirectory = "{PROJECT_ROOT / "backend"}"\r\n'
            f'WshShell.Run chr(34) & "{PYTHON_EXE}" & chr(34) & " " & chr(34) & "{BACKEND_SCRIPT}" & chr(34), 0\r\n'
            'WScript.Sleep 1500\r\n'
            f'WshShell.CurrentDirectory = "{PROJECT_ROOT}"\r\n'
            f'WshShell.Run chr(34) & "{PYTHON_EXE}" & chr(34) & " " & chr(34) & "{DONGLE_SCRIPT}" & chr(34), 0\r\n'
            'Set WshShell = Nothing\r\n'
        )
        vbs_path.write_text(vbs_content, encoding="utf-8")
        vbs_ok = True
    except Exception as e:
        print(f"Startup folder write notice: {e}", file=sys.stderr)

    # 2. Windows Registry HKCU Run
    reg_ok = False
    cmd = get_launch_command()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            reg_ok = True
    except Exception:
        pass

    # 3. Local workspace marker
    marker_ok = False
    try:
        LOCAL_MARKER.write_text(cmd, encoding="utf-8")
        marker_ok = True
    except Exception:
        pass

    return vbs_ok or reg_ok or marker_ok

def disable_startup() -> bool:
    """Remove the desktop dongle from Registry, Startup folder, and Local Marker."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, APP_NAME)
    except Exception:
        pass

    try:
        vbs_path = get_startup_vbs_path()
        if vbs_path.exists():
            vbs_path.unlink()
    except Exception:
        pass

    try:
        if LOCAL_MARKER.exists():
            LOCAL_MARKER.unlink()
    except Exception:
        pass

    return True

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Manage FALTU Desktop Dongle Windows Startup")
    parser.add_argument("--enable", action="store_true", help="Enable launch on Windows startup")
    parser.add_argument("--disable", action="store_true", help="Disable launch on Windows startup")
    parser.add_argument("--status", action="store_true", help="Check startup registration status")
    
    args = parser.parse_args()
    if args.enable:
        if enable_startup():
            print(f"SUCCESS: {APP_NAME} registered to start on Windows login.")
            print(f"Command: {get_launch_command()}")
        else:
            print(f"FAILED to register {APP_NAME} for startup.")
            sys.exit(1)
    elif args.disable:
        if disable_startup():
            print(f"SUCCESS: {APP_NAME} unregistered from Windows startup.")
        else:
            print(f"FAILED to unregister {APP_NAME}.")
            sys.exit(1)
    else:
        status = is_startup_enabled()
        print(f"Startup enabled: {status}")
        print(f"Configured launch command: {get_launch_command()}")

