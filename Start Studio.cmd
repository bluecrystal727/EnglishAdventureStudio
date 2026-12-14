@echo off
cd /d "%~dp0"
set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe"
if exist ".venv\Scripts\pythonw.exe" set "PY=%~dp0.venv\Scripts\pythonw.exe"
if exist "%PY%" (
  start "" "%PY%" "%~dp0Studio.pyw"
) else (
  pyw -3.12 "%~dp0Studio.pyw"
)
