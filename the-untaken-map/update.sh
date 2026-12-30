#!/usr/bin/env bash
# Download the newest version of the program from GitHub and install it.
# Keeps your keys (.env), YouTube login (secrets/), ideas (data/), videos (projects/) and logs.
# Run on the server:  bash update.sh      (or send /update to the Telegram bot)
# Everything is inside main() so bash reads the whole script before it replaces itself.
main() {
set -euo pipefail
export HOME="${HOME:-$(getent passwd "$(id -u)" | cut -d: -f6)}"   # the bot service has no HOME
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

echo "== Backing up everything first"
BACKUP="/root/untaken-backups/backup-$(date +%Y-%m-%d-%H%M%S).tar.gz"
mkdir -p /root/untaken-backups && chmod 700 /root/untaken-backups
ls -1t /root/untaken-backups/backup-*.tar.gz 2>/dev/null | tail -n +5 | xargs -r rm -f   # keep the newest 4
# videos, audio and pictures are left out: the update never touches them, and they would fill the disk
tar -czf "$BACKUP" --exclude=.venv --exclude=node_modules --exclude='*.mp4' --exclude='*.mp3' --exclude='*.wav' \
  --exclude='*.m4a' --exclude='*.jpg' --exclude='*.jpeg' --exclude='*.png' --exclude='*.webp' \
  --exclude='*.part' --exclude='*.tar.gz' -C "$(dirname "$DIR")" "$(basename "$DIR")" \
  || { rm -f "$BACKUP"; echo "Backup failed (disk full?) - nothing changed."; exit 1; }
chmod 600 "$BACKUP"   # it contains your keys
echo "   saved: $BACKUP"

# Your settings are never replaced. The newest default settings are saved next to them for reference.
if [ -f config.yaml ]; then
  cp "$SRC/config.yaml" config.yaml.new
  rm -f "$SRC/config.yaml"
  echo "   your config.yaml was kept (newest defaults saved as config.yaml.new)"
fi
# .env, secrets/, data/*.json, projects/*/ and logs/ are not in the download, so they stay untouched.
cp -r "$SRC"/. "$DIR"/
sed -i 's/\r$//' ./*.sh

echo "== Installing libraries"
# system libraries the border-map drawing engine needs (small; only installed once)
if ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
  (apt-get install -y -q libegl1 libgl1 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgl1 >/dev/null 2>&1)) || echo "   (could not install libegl1 - border maps will be skipped)"
fi
# Node.js + a hidden Chrome for the Vox-explainer and satellite-map scenes (about 500 MB, once)
STY="$DIR/skills/ai-documentary"
if ! command -v node >/dev/null; then
  echo "   installing Node.js..."
  (apt-get install -y -q nodejs npm >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q nodejs npm >/dev/null 2>&1)) || echo "   (Node.js install failed - Vox and satellite-map scenes will be skipped)"
fi
if command -v npm >/dev/null && [ ! -f "$STY/node_modules/.installed" ]; then
  echo "   installing the scene renderer (Playwright + Chromium, 5-15 minutes)..."
  rm -rf "$STY/node_modules"
  # 1.59 still works with the Node.js 18 that Ubuntu 24.04 ships
  if (cd "$STY" && npm install --no-save --no-audit --no-fund -q playwright@1.59.1 \
        && npx --yes playwright install --with-deps chromium) >"$TMP/pw.log" 2>&1; then
    touch "$STY/node_modules/.installed"
  else
    tail -n 6 "$TMP/pw.log"; rm -rf "$STY/node_modules"
    echo "   (renderer install failed - Vox and satellite-map scenes will be skipped)"
  fi
fi
# fonts the vintage silent-film engine uses
if ! fc-list 2>/dev/null | grep -qi caladea; then
  apt-get install -y -q fonts-freefont-ttf fonts-crosextra-caladea >/dev/null 2>&1 || true
fi
tell() { .venv/bin/python -c "import sys; from pipeline import telegram; telegram.send(sys.argv[1])" "$1" || true; }
PIPLOG="$(mktemp)"
if ! .venv/bin/pip install --no-cache-dir -q -r requirements.txt >"$PIPLOG" 2>&1; then
  cat "$PIPLOG"
  echo "Some libraries failed - installing the rest one by one"
  grep -vE '^\s*(#|$)' requirements.txt | while read -r req; do
    .venv/bin/pip install --no-cache-dir -q "$req" >>"$PIPLOG" 2>&1 || echo "   FAILED: $req"
  done | tee -a "$PIPLOG"
  tell "⚠️ Some libraries did not install (the cinematic scenes may be skipped until fixed):
$(grep -E 'FAILED|rror' "$PIPLOG" | tail -n 8)"
fi
rm -f "$PIPLOG"
# Claude Code app: lets the program use your Claude plan instead of paid API credits
if ! command -v claude >/dev/null && [ ! -x "$HOME/.local/bin/claude" ]; then
  echo "Installing Claude Code..."
  curl -fsSL https://claude.ai/install.sh | bash || echo "Claude Code install failed - tell Claude."
fi
mkdir -p logs
if systemctl is-enabled untaken-bot >/dev/null 2>&1; then
  .venv/bin/python -c "from pipeline import telegram; telegram.send('✅ Program updated. Restarting the bot...')" || true
  systemctl restart untaken-bot
fi
echo "Updated. Test with:  .venv/bin/python run.py check"
}
{ main "$@"; exit $?; }   # one line: bash reads it fully before the file is replaced
