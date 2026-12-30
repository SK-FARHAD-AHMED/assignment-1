#!/usr/bin/env bash
# Pixel Lessons Vox Explainer setup (macOS / Linux)
set -e
cd "$(dirname "$0")"
command -v node >/dev/null || { echo "Node.js 18+ is missing. Install it from https://nodejs.org (or: brew install node)"; exit 1; }
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing. Install it (macOS: brew install ffmpeg)"; exit 1; }
npm install
npx playwright install chromium
echo "Ready. Try: node scripts/render.mjs examples/demo/scene.json demo.jpg --contact"
