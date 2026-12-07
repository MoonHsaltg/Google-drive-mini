#!/bin/bash
# Chạy server: ./run.sh   rồi mở http://localhost:8000
cd "$(dirname "$0")/server" || exit 1
if [ ! -d .venv ]; then
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
fi
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
