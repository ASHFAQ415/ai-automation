@echo off
setlocal
cd /d "%~dp0..\.."

set "PYTHONW=%~dp0..\..\backend\.venv\Scripts\pythonw.exe"
set "PYTHON=%~dp0..\..\backend\.venv\Scripts\python.exe"
set "TARGET=%~dp0..\..\desktop_dongle\chibi\main.py"

if exist "%PYTHONW%" (
    start "" "%PYTHONW%" "%TARGET%"
) else if exist "%PYTHON%" (
    start "" "%PYTHON%" "%TARGET%"
) else (
    start "" pythonw "%TARGET%"
)

endlocal
exit /b 0
