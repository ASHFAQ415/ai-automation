@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%~dp0backend\.venv\Scripts\python.exe"

if "%~1"=="" (
    echo =======================================================
    echo  [FALTU] Autonomous Live Stream AI Clipper (Twitch)
    echo =======================================================
    echo.
    set /p "TARGET=Enter Twitch Channel or URL (e.g. https://www.twitch.tv/ohnepixel): "
) else (
    set "TARGET=%~1"
)

if "%TARGET%"=="" (
    echo No channel provided.
    pause
    exit /b 1
)

set "PYTHONPATH=backend"
echo Starting AI Clipper for %TARGET%...
"%PYTHON%" "backend\app\services\video_engine\live_stream_clipper\run_clipper.py" %TARGET% %2 %3 %4
pause
