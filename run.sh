#!/usr/bin/env bash
# Smart Food Ordering System - one-click launcher (Linux)
# Sets up .venv on first run, then serves the app and opens the browser.
set -euo pipefail

cd "$(dirname "$0")"

PY=".venv/bin/python"
URL="http://127.0.0.1:8000"

if [ ! -x "$PY" ]; then
    echo "[setup] Creating virtual environment..."
    python3 -m venv .venv
    echo "[setup] Installing dependencies..."
    "$PY" -m pip install --quiet --upgrade pip
    "$PY" -m pip install --quiet -r requirements.txt
fi

echo "[run] Serving $URL  (Ctrl+C to stop)"
"$PY" -c "import time,webbrowser; time.sleep(3); webbrowser.open('$URL')" >/dev/null 2>&1 &
exec "$PY" -m uvicorn app.main:app --port 8000
