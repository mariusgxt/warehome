#!/usr/bin/env sh
# Creates a local virtual environment on first run, then starts Warehome.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
    python3 -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt
fi
exec .venv/bin/python -m warehome "$@"
