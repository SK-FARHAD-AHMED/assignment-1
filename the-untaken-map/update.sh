#!/usr/bin/env bash
# Download the newest version of the program from GitHub and install it.
# Keeps your keys (.env), YouTube login (secrets/), ideas (data/), videos (projects/) and logs.
# Run on the server:  bash update.sh      (or send /update to the Telegram bot)
set -euo pipefail
cd "$(dirname "$0")"
DIR="$(pwd)"
URL="https://github.com/sk-farhad-ahmed/assignment-1/archive/refs/heads/ccr-94788759-01lpbq.zip"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "== Downloading the newest version"
curl -fsSL -o "$TMP/update.zip" "$URL"
python3 -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$TMP/update.zip" "$TMP/x"
SRC="$(find "$TMP/x" -mindepth 2 -maxdepth 2 -type d -name the-untaken-map | head -1)"
[ -n "$SRC" ] || { echo "Download looked wrong - nothing changed."; exit 1; }

[ -f config.yaml ] && ! cmp -s config.yaml "$SRC/config.yaml" && cp config.yaml config.yaml.bak \
  && echo "   your old settings were saved as config.yaml.bak"
# .env, secrets/, data/*.json, projects/*/ and logs/ are not in the download, so they stay untouched.
cp -r "$SRC"/. "$DIR"/
sed -i 's/\r$//' ./*.sh

echo "== Installing libraries"
.venv/bin/pip install -q -r requirements.txt
mkdir -p logs
if systemctl is-enabled untaken-bot >/dev/null 2>&1; then
  .venv/bin/python -c "from pipeline import telegram; telegram.send('✅ Program updated. Restarting the bot...')" || true
  systemctl restart untaken-bot
fi
echo "Updated. Test with:  .venv/bin/python run.py check"
