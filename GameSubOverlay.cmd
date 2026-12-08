@echo off
rem Start GameSub Overlay without any console window. First time: run "uv sync" and scripts/build_native.ps1, see README.
set "VENV=%~dp0.venv"
if not exist "%VENV%\pyvenv.cfg" (
  echo Please run "uv sync" in %~dp0 first.
  pause
  exit /b 1
)
for /f "usebackq tokens=1,* delims== " %%a in ("%VENV%\pyvenv.cfg") do if /i "%%a"=="home" set "PYHOME=%%b"
rem Run the real pythonw.exe as the virtual environment (uv's own pythonw.exe starts a console python.exe).
set "__PYVENV_LAUNCHER__=%VENV%\Scripts\pythonw.exe"
start "" "%PYHOME%\pythonw.exe" -m gamesub_overlay %*
