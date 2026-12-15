#!/usr/bin/env bash
# One-time setup on a fresh Ubuntu 24.04 server.
# Run from inside the uploaded folder:   bash setup_server.sh
set -euo pipefail
cd "$(dirname "$0")"
DIR="$(pwd)"

echo "== 1/4 Installing system packages (Python, FFmpeg, fonts)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q python3 python3-venv python3-pip ffmpeg fonts-dejavu-core util-linux cron \
  ufw unattended-upgrades
systemctl enable --now cron 2>/dev/null || service cron start 2>/dev/null || true

echo "== Security: firewall (only SSH allowed in) + automatic security updates"
ufw allow OpenSSH >/dev/null 2>&1 && ufw --force enable >/dev/null 2>&1 || echo "   (firewall skipped)"
dpkg-reconfigure -f noninteractive unattended-upgrades >/dev/null 2>&1 || true

# Small servers (1-2 GB RAM): add 2 GB of swap so installs and downloads never run out of memory.
MEM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$MEM_MB" -lt 3000 ] && [ -z "$(swapon --show --noheadings 2>/dev/null)" ]; then
  echo "== Small server (${MEM_MB} MB RAM): adding 2 GB swap"
  { fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile \
    && { grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab; }; } \
    || echo "   (swap skipped)"
fi

echo "== 2/4 Creating Python environment"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

echo "== 3/4 Checking files"
[ -f .env ] || { cp .env.example .env; echo "   Created .env - fill in your keys: nano .env"; }
mkdir -p secrets data projects logs
# Only this user may read the keys and the YouTube login.
chmod 600 .env
chmod 700 secrets
[ -f secrets/token.json ] || echo "   Missing secrets/token.json - do the YouTube login (README-SERVER step 7)"

echo "== 4/4 Scheduling automatic runs"
# flock stops two runs from overlapping (a GoMotion render can take over an hour).
CRON_AUTO="0 */2 * * * cd $DIR && flock -n /tmp/untaken-auto.lock .venv/bin/python run.py auto >> logs/auto.log 2>&1"
CRON_COMMENTS="15 9,21 * * * cd $DIR && .venv/bin/python run.py comments-draft >> logs/comments.log 2>&1"
CRON_CLEAN="30 4 * * 0 cd $DIR && .venv/bin/python run.py cleanup >> logs/cleanup.log 2>&1"
# Weekly topic ideas (Monday 07:40), sent to your phone if Telegram is set up.
CRON_TOPICS="40 7 * * 1 cd $DIR && flock -n /tmp/untaken-topics.lock .venv/bin/python run.py find-topics >> logs/topics.log 2>&1"
( crontab -l 2>/dev/null | grep -v "untaken-auto.lock\|comments-draft\|run.py cleanup\|untaken-topics.lock" || true
  echo "$CRON_AUTO"; echo "$CRON_COMMENTS"; echo "$CRON_CLEAN"; echo "$CRON_TOPICS" ) | crontab -

# Telegram bot: runs all the time, restarts itself, starts on boot.
if grep -q '^TELEGRAM_CHAT_ID=.\+' .env 2>/dev/null && command -v systemctl >/dev/null; then
  cat > /etc/systemd/system/untaken-bot.service <<UNIT
[Unit]
Description=The Untaken Map Telegram bot
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=$DIR
ExecStart=$DIR/.venv/bin/python run.py bot
Restart=always
RestartSec=30
StandardOutput=append:$DIR/logs/bot.log
StandardError=append:$DIR/logs/bot.log

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload && systemctl enable untaken-bot >/dev/null 2>&1 && systemctl restart untaken-bot \
    && echo "== Telegram bot is running (service: untaken-bot)" || echo "   (could not start the Telegram bot)"
else
  echo "   Telegram not linked yet - optional, see README-SERVER step 8"
fi

echo
echo "Done. Scheduled: 'auto' every 2 hours, comment drafts twice a day, topic ideas Mondays, cleanup Sundays."
echo "Next: put your keys in .env (nano .env), then test with:  .venv/bin/python run.py check"
