#!/bin/bash
# AI кілтін .env файлына жазу (macOS). Записать ключ AI в .env.
cd "$(dirname "$0")" || exit 1
if [ -x venv/bin/python3 ]; then PY=venv/bin/python3; else PY=python3; fi
"$PY" tools/set_ai_key.py
read -r -p "Enter басыңыз / нажмите Enter..."
