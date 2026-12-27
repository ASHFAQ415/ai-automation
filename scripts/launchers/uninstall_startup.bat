@echo off
setlocal
cd /d "%~dp0"
echo ========================================================
echo   Removing FALTU Companions from Windows Startup
echo ========================================================

backend\.venv\Scripts\python.exe desktop_dongle\chibi\main.py --disable
backend\.venv\Scripts\python.exe desktop_dongle\startup_manager.py --disable

echo [OK] Removed from Windows startup.
echo ========================================================
pause
