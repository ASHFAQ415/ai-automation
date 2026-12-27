@echo off
setlocal
cd /d "%~dp0"

echo Installing the 3D companion dependencies...
"%~dp0backend\.venv\Scripts\python.exe" -m pip install -r "%~dp0desktop_dongle\chibi\requirements.txt"
if errorlevel 1 (
    echo [ERROR] Install failed
    pause
    exit /b 1
)

echo Registering her to appear when you log in to Windows...
"%~dp0backend\.venv\Scripts\python.exe" "%~dp0desktop_dongle\chibi\main.py" --enable

echo.
echo Done. Starting her now...
start "" "%~dp0backend\.venv\Scripts\pythonw.exe" "%~dp0desktop_dongle\chibi\main.py"
pause
endlocal
exit /b 0
