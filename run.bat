@echo off
REM Smart Food Ordering System - one-click launcher (Windows)
REM Sets up .venv on first run, then serves the app and opens the browser.
setlocal
cd /d "%~dp0"

set "PY=.venv\Scripts\python.exe"
set "URL=http://127.0.0.1:8000"

if not exist "%PY%" (
    echo [setup] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto fail
    echo [setup] Installing dependencies...
    "%PY%" -m pip install --quiet --upgrade pip
    "%PY%" -m pip install --quiet -r requirements.txt
    if errorlevel 1 goto fail
)

echo [run] Serving %URL%  ^(Ctrl+C to stop^)
start "" /b "%PY%" -c "import time,webbrowser; time.sleep(3); webbrowser.open('%URL%')"
"%PY%" -m uvicorn app.main:app --port 8000
goto end

:fail
echo [error] Setup failed. Install Python 3.11+ and make sure it is on PATH.
pause

:end
