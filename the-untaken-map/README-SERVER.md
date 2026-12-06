# Server setup (from a Windows laptop)

**Why a cheap server is enough:** GoMotion renders the videos on its own computers. Your server only does the research and scripts (through Claude), orders the videos, makes thumbnails and uploads to YouTube. That needs very little power.

## What to buy
**Hetzner Cloud → "Cost-Optimized" CX line, the 2 vCPU / 4 GB RAM / 40 GB disk size, Ubuntu 24.04.** Roughly €5–8/month; check the exact price on the order page, because Hetzner raised prices in 2026.
- If Hetzner has no servers available, **DigitalOcean → Droplet → Basic → Regular, 2 GB / 1 CPU**, Ubuntu 24.04 (about $12/month) works the same way.
- You do **not** need a GPU or a Windows server. Linux is cheaper and is what this program is built for.
- Later, if you switch to the `local` engine (our own animated maps), resize to 4–8 CPUs. Resizing takes one click.

## Step by step

**1. Create the server**
Hetzner → Cloud → New project → Add server → choose a location near you → image **Ubuntu 24.04** → type **CX (2 vCPU, 4 GB)** → Create. You'll receive the **IP address** and **root password** by email (or set an SSH key if you know how).

**2. Install two free Windows tools**
- **Windows Terminal** (already on Windows 11) for typing commands on the server.
- **WinSCP** (winscp.net) for drag-and-drop files and opening scripts in Notepad.

**3. Upload the program**
Open WinSCP → New session → Host = your server IP, User = `root`, Password → Login. Drag the whole `the-untaken-map` folder into `/root/`.

**4. Run the setup**
In Windows Terminal:
```
ssh root@YOUR_SERVER_IP
cd /root/the-untaken-map
bash setup_server.sh
```

**5. Fill in your keys**
```
nano .env
```
- `ANTHROPIC_API_KEY`: from console.anthropic.com (add ~$10 credit)
- `GOMOTION_MCP_URL` and `GOMOTION_API_KEY`: in the GoMotion web app, look under Settings → API / MCP. If you can't find them, ask GoMotion support for "MCP server URL and an API key".

Save with `Ctrl+O`, `Enter`, then exit with `Ctrl+X`. Check it works with `.venv/bin/python run.py costs`, which should show your GoMotion credits.

**6. YouTube login (once, on your laptop)**
The server has no browser, so you log in on your Windows laptop and copy the login file over:
1. Do the Google Cloud steps in README.md step 5. On the OAuth consent screen, click **"Publish app" → In production**. Otherwise the login expires every 7 days. Google will show an "unverified app" warning when you log in; that's normal for a personal tool. Click Advanced → Continue.
2. On your laptop: install Python, open the folder in a terminal, then run `pip install -r requirements.txt` and `python run.py youtube-login`. A browser opens; log in with your channel's Google account.
3. With WinSCP, upload `secrets/token.json` from your laptop to `/root/the-untaken-map/secrets/` on the server.

## Your weekly routine (about 1 hour per video)
```
ssh root@YOUR_SERVER_IP
cd /root/the-untaken-map && source .venv/bin/activate
python run.py find-topics        # once a week
python run.py topics             # read the ideas
python run.py approve 4          # pick one; the server writes the script within 2 hours
python run.py list               # see what's waiting for you
```
- **Review the script:** in WinSCP open `projects/<name>/script.md` and `factcheck.md`. Double-click to edit and fix problems, then run `python run.py approve-script <name>`.
- The server then orders the GoMotion video, waits for it (about 1 hour), and makes the thumbnails. Then run `python run.py upload <name>`. The video goes up as **private**; watch it in YouTube Studio and publish.
- **Comments:** each morning the server drafts replies into `data/comment_drafts.json`. Open it in WinSCP, set `"approved": true` on the good ones, then run `python run.py comments-post`.

Logs are in `logs/`. If something failed, run the same command again; finished steps are never repeated or paid twice.
