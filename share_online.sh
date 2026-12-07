#!/bin/bash
# Udostępnia grę Atak Organów! w Internecie (publiczny link HTTPS / WWW).
# Użycie: ./share_online.sh [PORT]
set -e

PORT="${1:-8000}"
DIR="$(cd "$(dirname "$0")" && pwd)"
SERVER_PID=""

cleanup() {
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# Uruchom serwer automatycznie, jeśli jeszcze nie działa na tym porcie
if ! curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
  echo "Uruchamiam serwer gry na porcie ${PORT}..."
  python3 "${DIR}/server.py" "${PORT}" &
  SERVER_PID=$!
  sleep 1
fi

echo "============================================================"
echo " Tworzenie publicznego linku WWW dla portu ${PORT}..."
echo " Wyślij znajomym link https://... który pojawi się poniżej."
echo " Zatrzymaj kombinacją Ctrl+C."
echo "============================================================"

if command -v cloudflared >/dev/null 2>&1; then
  exec cloudflared tunnel --url "http://localhost:${PORT}"
elif command -v ngrok >/dev/null 2>&1; then
  exec ngrok http "${PORT}"
else
  # Działa od razu na macOS bez instalowania dodatkowych programów (localhost.run)
  exec ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R "80:localhost:${PORT}" nokey@localhost.run
fi
