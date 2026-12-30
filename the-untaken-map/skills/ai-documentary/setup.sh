#!/usr/bin/env bash
# Pixel Lessons Documentary: one-time setup for macOS and Linux.
# Installs the Python and Node packages every style needs, Chromium for the browser-rendered styles,
# and the bundled fonts into your user font folder. Safe to run again.
set -e
cd "$(dirname "$0")"
OS=$(uname)
command -v ffmpeg >/dev/null || { if [ "$OS" = Darwin ]; then echo "Installing ffmpeg with Homebrew"; brew install ffmpeg; else echo "Please install ffmpeg (e.g. sudo apt install ffmpeg) and run this again"; exit 1; fi; }
command -v node >/dev/null || { if [ "$OS" = Darwin ]; then brew install node; else echo "Please install Node.js 18+ from nodejs.org and run this again"; exit 1; fi; }
PY=$(command -v python3 || command -v python)
if [ "$OS" = Darwin ]; then brew list cairo >/dev/null 2>&1 || brew install cairo pkg-config || true; fi
"$PY" -m pip install --user -r requirements.txt 2>/dev/null || "$PY" -m pip install --break-system-packages -r requirements.txt
npm install
npx playwright install chromium
if [ "$OS" = Darwin ]; then FD="$HOME/Library/Fonts"; else FD="$HOME/.local/share/fonts"; fi
mkdir -p "$FD" && cp fonts/*.ttf "$FD"/ && (command -v fc-cache >/dev/null && fc-cache -f "$FD" >/dev/null || true)
"$PY" scripts/doctor.py
