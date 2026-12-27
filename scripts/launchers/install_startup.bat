@echo off
setlocal
cd /d "%~dp0"
echo ========================================================
echo   Registering FALTU 3D Chibi Companion to Windows Startup
echo ========================================================

backend\.venv\Scripts\python.exe desktop_dongle\chibi\main.py --enable

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [OK] Successfully registered! FALTU 3D Chibi will start when your laptop logs in.
    echo You can also start it right now by running start_chibi.cmd or start_dongle.cmd
) else (
    echo.
    echo [ERROR] Failed to register startup. Please run as Administrator if restricted.
)
echo ========================================================
pause
