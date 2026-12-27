@echo off
setlocal
cd /d "%~dp0"

echo Disabling autostart for FALTU companion...
"%~dp0backend\.venv\Scripts\python.exe" "%~dp0desktop_dongle\chibi\main.py" --disable
pause

endlocal
exit /b 0
