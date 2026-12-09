#!/bin/bash
# IncluLearn AI — екі рет басып іске қосу (macOS). Двойной щелчок для запуска.
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-5050}"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 табылмады. https://www.python.org/downloads/ сайтынан орнатыңыз."; read -r -p "Enter..."; exit 1
fi
if [ ! -d venv ]; then
  echo "▶ Бірінші іске қосу: орта жасалуда (1–2 минут)..."
  python3 -m venv venv || { echo "venv жасалмады"; read -r -p "Enter..."; exit 1; }
fi
source venv/bin/activate
if [ ! -f venv/.installed ] || [ requirements.txt -nt venv/.installed ]; then
  echo "▶ Кітапханалар орнатылуда..."
  pip install -q --disable-pip-version-check -r requirements.txt && touch venv/.installed
fi
# if the port is busy (e.g. an older copy is still running) pick the next one
while lsof -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; do PORT=$((PORT+1)); done
( sleep 3; open "http://127.0.0.1:$PORT" ) &
echo "▶ IncluLearn AI: http://127.0.0.1:$PORT   (тоқтату: Ctrl+C)"
PORT="$PORT" python3 app.py
