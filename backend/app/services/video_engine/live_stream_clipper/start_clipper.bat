@echo off
setlocal
cd /d "%~dp0..\..\..\.."
set "PYTHON=backend\.venv\Scripts\python.exe"

if "%~1"=="" (
    echo Usage: start_clipper.bat [channel_or_url] [--vertical] [--karaoke]
    echo Example: start_clipper.bat https://www.twitch.tv/ohnepixel --vertical
    set /p "TARGET=Enter Twitch URL or channel: "
) else (
    set "TARGET=%~1"
)

if "%TARGET%"=="" (
    echo No channel provided. Exiting.
    exit /b 1
)

set "PYTHONPATH=backend"
echo [FALTU CLIPPER] Starting Live AI Clipper for %TARGET%...
"%PYTHON%" "backend\app\services\video_engine\live_stream_clipper\run_clipper.py" %TARGET% %2 %3 %4
pause
