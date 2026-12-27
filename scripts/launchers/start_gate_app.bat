@echo off
cd /d "%~dp0..\.."
echo Starting GATE 2027 CS Study Studio on http://localhost:3027 ...
echo (Serving verified static export gate_2027_app\out — instant load, ~15 MB RAM)
if exist "backend\.venv\Scripts\python.exe" (
    "backend\.venv\Scripts\python.exe" -m http.server 3027 -d "gate_2027_app\out"
) else (
    python -m http.server 3027 -d "gate_2027_app\out"
)
