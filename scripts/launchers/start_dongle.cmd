@echo off
setlocal
cd /d "%~dp0"
echo Starting FALTU Desktop Companion and AI Engine...

set "PYTHONW=%~dp0backend\.venv\Scripts\pythonw.exe"
set "PYTHON=%~dp0backend\.venv\Scripts\python.exe"

set "RUNNER=%PYTHONW%"
if not exist "%RUNNER%" set "RUNNER=%PYTHON%"

start "" /d "%~dp0backend" "%RUNNER%" run_server.py
start "" "%RUNNER%" desktop_dongle\chibi\main.py

endlocal
exit /b 0
