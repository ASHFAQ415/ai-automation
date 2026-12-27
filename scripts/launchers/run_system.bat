@echo off
setlocal
title FALTU Engine - Autonomous AI Project Engine and Brain

echo =========================================================
echo  [FALTU ENGINE] - AUTONOMOUS AI AGENT and BUILDER PLATFORM
echo   Owner: Mohd Ashfaq
echo   Multi-Model: Ollama (qwen3:4b) + Groq + OpenRouter + Nvidia
echo =========================================================
echo.

rem -------------------------------------------------------------
rem Pre-flight checks
rem -------------------------------------------------------------
set "ROOT=%~dp0..\..\"
set "BACKEND=%ROOT%backend"
set "PYTHON=%BACKEND%\.venv\Scripts\python.exe"
set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"

echo [1/6] Checking Python venv...
if not exist "%PYTHON%" goto :no_venv
echo        OK
goto :venv_ok

:no_venv
echo [ERROR] Python venv not found at "%PYTHON%"
echo         Please create virtual environment and install requirements.
pause
exit /b 1

:venv_ok

echo [2/6] Running FALTU setup doctor...
"%PYTHON%" "%BACKEND%\scripts\faltu_setup_check.py" --quiet 2>nul
if errorlevel 1 echo [WARN]  Some optional capabilities are not configured. Continuing...

rem -------------------------------------------------------------
rem Start Ollama
rem -------------------------------------------------------------
echo [3/6] Starting Ollama local LLM server...
if not exist "%OLLAMA%" goto :no_ollama
start "Ollama" /b "" "%OLLAMA%" serve >nul 2>&1
timeout /t 2 /nobreak >nul
echo        Ollama started.
goto :ollama_done

:no_ollama
echo [WARN]  Ollama not found at default path. Cloud fallback cascade will be used.

:ollama_done

rem -------------------------------------------------------------
rem Start FastAPI backend
rem -------------------------------------------------------------
echo [4/6] Starting FALTU FastAPI backend...
start "FALTU-Backend" /d "%BACKEND%" "%PYTHON%" run_server.py
echo        Backend starting on http://localhost:8000

rem -------------------------------------------------------------
rem Wait for readiness
rem -------------------------------------------------------------
echo        Waiting for backend to become ready...
timeout /t 3 /nobreak >nul

rem -------------------------------------------------------------
rem Launch 3D Chibi Desktop Companion
rem -------------------------------------------------------------
echo [5/6] Launching FALTU 3D Chibi Desktop Companion...
start "FALTU-Chibi" "%PYTHON%" "%ROOT%desktop_dongle\chibi\main.py"

rem -------------------------------------------------------------
rem Start Hermes Agent Console
rem -------------------------------------------------------------
set "HERMES_DIR=%ROOT%hermes"
set "HERMES_PYTHON=%HERMES_DIR%\.venv\Scripts\python.exe"

echo [6/6] Checking Hermes Agent Console...
if not exist "%HERMES_PYTHON%" goto :no_hermes
start "FALTU-Hermes-Agent" /d "%HERMES_DIR%" cmd /k ""%HERMES_PYTHON%" cli.py"
echo        Hermes Agent Console launched.
goto :hermes_done

:no_hermes
echo [INFO] Web and Brain Hub assistant is active.

:hermes_done

echo.
echo =========================================================
echo  FALTU is running.
echo  Brain Hub     : http://localhost:8000/brain
echo  F.A.L.T.U 3D  : http://localhost:8000/orbital
echo  Pitch Page    : http://localhost:8000
echo  API Docs      : http://localhost:8000/docs
echo  Health        : http://localhost:8000/api/health/ready
echo.
echo  To stop: close the FALTU windows or press Ctrl+C there.
echo =========================================================
echo.
pause
