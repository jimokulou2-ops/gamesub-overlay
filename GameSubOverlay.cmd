@echo off
rem Start GameSub Overlay (tray app). First time: run "uv sync" and scripts/build_native.ps1, see README.
if not exist "%~dp0.venv\Scripts\gamesub-overlay-gui.exe" (
  echo Please run "uv sync" in %~dp0 first.
  pause
  exit /b 1
)
start "" "%~dp0.venv\Scripts\gamesub-overlay-gui.exe" %*
