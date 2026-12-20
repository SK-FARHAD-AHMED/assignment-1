# Server setup (from a Windows laptop, no programming needed)

Do one step at a time. Each step says what you should see when it worked.

**Security rules for the whole guide**
- Your keys are only ever typed or pasted **into the server's own `.env` file**. Never into chat, email, screenshots, GitHub, or a document.
- The `.env` file is locked so that only the server's admin can read it, and it is never uploaded to GitHub (`.gitignore` blocks it).
- `python run.py check` only ever shows the **last 4 characters** of a key.

---

## Step 1: Create a login key for the server (on your laptop, 3 minutes)
This works like a house key for your server, and is much safer than a password.
1. Press the **Windows key**, type `Terminal`, and open **Terminal**.
2. Type this and press Enter:
   ```
   ssh-keygen -t ed25519 -C "untaken-map-server"
   ```
3. It asks three questions. Press **Enter** for the file location. Then type a passphrase you'll remember (nothing appears while you type; that's normal) and press Enter, then type it again.
4. Show the **public** half of the key, which is safe to share:
   ```
   type $env:USERPROFILE\.ssh\id_ed25519.pub
   ```
   Copy the whole line it prints (it starts with `ssh-ed25519`). You'll paste it into Hetzner in Step 2.
   ⚠️ Never share the file **without** `.pub`. That one is your private key.

**It worked if:** you see a line starting with `ssh-ed25519 AAAA...`

## Step 2: Buy the server (Hetzner, 5 minutes)
1. Sign up at **hetzner.com/cloud** and verify your account.
2. **Cloud Console → New project** → name it `untaken-map` → **Add Server**.
3. Choose:
   - **Location:** the closest to you
   - **Image:** Ubuntu 24.04
   - **Type:** Shared vCPU → **Cost-Optimized (CX)** with **2 vCPU / 4 GB RAM / 40 GB disk**. Check the price shown; it's around €5–8/month.
   - **SSH keys:** **Add SSH key** → paste the `ssh-ed25519 ...` line from Step 1 → name it `my-laptop`.
   - **Firewalls:** Create firewall → keep only the rule **SSH, port 22** → apply it to this server.
   - **Name:** `untaken-map`
4. Click **Create & Buy now**. After about 30 seconds you'll see your server's **IPv4 address** (for example `65.21.xx.xx`). Write it down.

**It worked if:** the server shows a green "Running" dot and an IP address.

## Step 3: Connect to the server (2 minutes)
In Terminal on your laptop (replace with your IP):
```
ssh root@65.21.xx.xx
```
- The first time it asks "Are you sure you want to continue connecting?". Type `yes` and press Enter.
- Type the passphrase from Step 1.

**It worked if:** the prompt changes to something like `root@untaken-map:~#`. You are now typing on the server. Type `exit` any time to leave.

## Step 4: Upload the program (5 minutes)
1. Download **WinSCP** (winscp.net, free) and install it.
2. **New Session** → File protocol **SFTP** → Host name = your IP → User name `root` → **Advanced → SSH → Authentication → Private key file** → pick `C:\Users\<you>\.ssh\id_ed25519`. WinSCP offers to convert it; click OK and save it. Then **Login**.
3. Drag the whole `the-untaken-map` folder from your laptop (left side) into `/root/` (right side).

**It worked if:** you see `/root/the-untaken-map/` on the right with `run.py` inside.

## Step 5: Install everything (10 minutes, automatic)
In the Terminal window connected to the server (Step 3):
```
cd /root/the-untaken-map
bash setup_server.sh
```
This installs Python and FFmpeg, turns on a firewall and automatic security updates, locks the key file, and schedules the automatic runs.

**It worked if:** the last lines say `Done.` and `Next: put your keys in .env`.
(If you see `$'\r': command not found`, run `sed -i 's/\r$//' setup_server.sh` and repeat.)

## Step 6: Put your keys in (securely, 5 minutes)
1. In the server Terminal:
   ```
   nano .env
   ```
   A simple text editor opens inside the Terminal.
2. Move with the **arrow keys** to the end of the line `GOMOTION_API_KEY=` and paste your GoMotion key with a **right-click** (or Ctrl+Shift+V). It should look like `GOMOTION_API_KEY=gmk_live_...`, with no spaces or quotes.
3. Do the same on the line `ANTHROPIC_API_KEY=` with your Claude API key (from console.anthropic.com → API Keys; it starts with `sk-ant-`).
4. Leave `GOMOTION_MCP_URL=https://gomotionai.com/mcp` as it is. That's the official address.
5. Save: press **Ctrl+O**, then **Enter**. Exit: press **Ctrl+X**.
6. Test (this never shows your full keys):
   ```
   .venv/bin/python run.py check
   ```

**It worked if:** you see
```
Claude key   ...xxxx  OK
GoMotion key ...xxxx  OK - 4538 credits
YouTube login NOT YET
```
The YouTube line is the next step. If a line says FAIL, it tells you why; fix it with `nano .env` again.

💡 If a key ever leaks, delete it in GoMotion (API & MCP) or the Anthropic console, create a new one, and repeat Step 6. Nothing else needs to change.

## Step 7: YouTube login (once, done on the server)
1. Google Cloud setup: follow README.md step 5 to download the OAuth file (**Desktop app**). Then on the **OAuth consent screen**, click **Publish app → In production**. Otherwise the login expires every 7 days.
2. On your laptop, send the file to the server (use your own path):
   ```
   scp "C:\Users\YOU\Downloads\client_secret_XXXX.json" root@YOUR_IP:/root/the-untaken-map/secrets/client_secret.json
   ```
3. Connect with a login tunnel:
   ```
   ssh -L 8765:localhost:8765 root@YOUR_IP
   cd the-untaken-map && .venv/bin/python run.py youtube-login
   ```
   Copy the long link it prints, open it in your laptop browser, and log in with the Google account that owns the channel. You'll see an "unverified app" warning; that's normal for your own private tool. Click **Advanced → Continue**, then allow access. The page says "Done!".
4. Run `.venv/bin/python run.py check`. All three lines should say OK. The login file never leaves the server.

---

## Step 8: Approve from your phone (Telegram, optional but recommended)
1. In Telegram, open **@BotFather** → send `/newbot` → give it a name (`Untaken Map Studio`) and a username ending in `bot`. BotFather replies with a **token**. It's secret: don't screenshot or share it.
2. On the server: `nano .env`, and at the bottom add `TELEGRAM_BOT_TOKEN=` followed by the token. Save with Ctrl+O, Enter, Ctrl+X.
3. Run `.venv/bin/python run.py telegram-link`, then tap **START** on your bot in Telegram. It says "Linked".
4. Run `bash setup_server.sh` again. This starts the bot as a service that runs all the time.
5. In Telegram, send `/check`. All lines should say OK.

From now on the bot messages you with buttons at every step. Commands: `/status`, `/find`, `/topics`, `/competitors`, `/credits`, `/check`.

---

## Your weekly routine (with Telegram: all from your phone)
- **Monday morning:** 10 topic ideas arrive, based on what works on your competitors' channels right now. Tap **Approve** on one (or send `/find` any time).
- **About 30 minutes later:** the script and the fact-check arrive as files. Read them, then tap **Approve** or **Ask for changes** and type what to change.
- **About 1–1.5 hours later:** the thumbnails arrive. Tap **Upload**. You get a YouTube Studio link: watch the video once and press **Publish**.
- **Daily:** new comments arrive with a drafted reply. Tap **Post**, **Edit** or **Skip**.
- **Every 7 days:** the bot reminds you to redo the 1-minute YouTube login (until the Google app is published).

Without Telegram, the same steps work with commands on the server:
```
cd /root/the-untaken-map && source .venv/bin/activate
python run.py find-topics ; python run.py topics ; python run.py approve 4
python run.py list ; python run.py approve-script <name> ; python run.py upload <name>
```

Logs are in `logs/`. If something failed, run the same command again. Finished steps are never repeated or paid twice.

## Claude plan and cinematic scenes

- Scripts are written with your **Claude subscription** through Claude Code (no API bills).
  Log in once on the server: `~/.local/bin/claude auth login --claudeai`
  (the login lasts about a month; run the same line again when `/check` says it expired).
- After GoMotion finishes a video, the **cinematic-documentary** skill (in `skills/`) builds
  the opening (~75 s) and up to 3 key moments as archival-photo / map scenes and lays them over
  the GoMotion picture. The voice is unchanged, no GoMotion credits are used, and the original
  is kept as `video_gomotion.mp4`. Turn it off with `cinematic: enabled: false` in config.yaml.
