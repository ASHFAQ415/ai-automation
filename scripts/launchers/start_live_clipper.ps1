param (
    [string]$Channel = "",
    [switch]$Vertical,
    [switch]$Karaoke,
    [int]$Duration = 0
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$PythonExe = Join-Path $ScriptDir "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Python venv executable not found at: $PythonExe"
    exit 1
}

if (-not $Channel) {
    Write-Host "=======================================================" -ForegroundColor Cyan
    Write-Host " [FALTU] Autonomous Live Stream AI Clipper (Twitch) " -ForegroundColor Yellow
    Write-Host "=======================================================" -ForegroundColor Cyan
    $Channel = Read-Host "Enter Twitch Channel or URL (e.g. https://www.twitch.tv/ohnepixel)"
}

if (-not $Channel) {
    Write-Host "No channel provided. Exiting." -ForegroundColor Red
    exit 1
}

$env:PYTHONPATH = "backend"

$cliArgs = @("backend\app\services\video_engine\live_stream_clipper\run_clipper.py", $Channel)

if ($Duration -gt 0) {
    $cliArgs += "--duration"
    $cliArgs += $Duration
}
if ($Vertical) {
    $cliArgs += "--vertical"
}
if ($Karaoke) {
    $cliArgs += "--karaoke"
}

Write-Host "Starting AI Clipper for: $Channel" -ForegroundColor Green
& $PythonExe $cliArgs
