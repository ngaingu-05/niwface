#!/usr/bin/env bash
set -e

SERVICE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ROOT="$(cd "$SERVICE_DIR/../.." && pwd)"
cd "$SERVICE_DIR"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt

export PYTHONPATH="$SERVICE_DIR:${PYTHONPATH:-}"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
