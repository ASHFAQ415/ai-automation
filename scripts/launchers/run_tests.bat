@echo off
chcp 65001 >nul
title FALTU Engine - Verification Test Runner
echo =========================================================
echo [FALTU ENGINE] - EXECUTING VERIFICATION TEST SUITE
echo =========================================================
cd /d "%~dp0..\..\backend"
rem Keep mock providers and sandbox payment routes isolated to the test process.
set "TEST_MODE=true"
".venv\Scripts\python.exe" -m pytest %*
pause
