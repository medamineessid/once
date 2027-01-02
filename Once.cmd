@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Once needs its Python environment in the .venv folder.
  echo Read the Quick start section in README.md to create it.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" app.py %*
