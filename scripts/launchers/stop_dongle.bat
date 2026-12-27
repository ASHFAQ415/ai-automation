@echo off
setlocal
cd /d "%~dp0"
echo Stopping any running FALTU Desktop Companion instances...

rem 1. Kill by PID from lock files if present
if exist "desktop_dongle\.dongle.lock" (
    set /p OLD_PID=<"desktop_dongle\.dongle.lock"
    if defined OLD_PID (
        echo Terminating PID %OLD_PID%...
        taskkill /F /PID %OLD_PID% >nul 2>&1
    )
    del /f /q "desktop_dongle\.dongle.lock" >nul 2>&1
)
if exist "%TEMP%\faltu_chibi.pid" (
    set /p CHIBI_PID=<"%TEMP%\faltu_chibi.pid"
    if defined CHIBI_PID (
        echo Terminating Chibi PID %CHIBI_PID%...
        taskkill /F /PID %CHIBI_PID% >nul 2>&1
    )
    del /f /q "%TEMP%\faltu_chibi.pid" >nul 2>&1
)
if exist "%TEMP%\faltu_chibi.lock" (
    del /f /q "%TEMP%\faltu_chibi.lock" >nul 2>&1
)

rem 2. Cleanly terminate any running chibi main.py or backend in workspace
powershell -NoProfile -Command "Get-Process python*, pythonw* -ErrorAction SilentlyContinue | ForEach-Object { try { if ($_.Path -like '*ai automation*') { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue; Write-Host 'Stopped PID:' $_.Id } } catch {} }"

echo Cleanup finished! Only launch start_dongle.bat once to run single instance.
ping -n 2 127.0.0.1 >nul

endlocal
exit /b 0

