# The Untaken Map: Video Pipeline

Turns a topic into a finished 25–30 minute documentary: research → script → fact-check → AI voice → historical images → edited video → thumbnails → YouTube upload → comment replies.

**You stay in control at 3 points** (about 1 hour per video). These are also what keeps the channel monetizable under YouTube's "inauthentic content" policy:

| # | You do this | How long |
|---|---|---|
| 1 | Pick or edit a topic | 2 min |
| 2 | Read the script + fact-check report, fix anything wrong, add your own thoughts | 30–45 min |
| 3 | Watch the private upload in YouTube Studio and press Publish | 10–15 min |

---

## Monthly budget

### Now: GoMotion engine (`engine: "gomotion"` in config.yaml)
| Item | $/month |
|---|---|
| GoMotion (voice, footage, animated maps, subtitles, music) | your existing credits: ~210 per 28-min video, so 4,538 credits ≈ 21 videos |
| Claude API (topics, research, script, fact-check, titles, comments) | ~$5–12 (about $1–3 per video) |
| Server (Hetzner CX, 2 vCPU / 4 GB), see README-SERVER.md | ~€5–8 |
| **Total new spending** | **~$15–20** |

### Later: `local` engine with our own animated maps
ElevenLabs (~$22–99), Claude (~$20–30), a bigger server (~$15–30), optional music and AI images. **Total: ~$60–200**, depending on how many videos per week.

Run `python run.py costs` to see your Claude spend this month.

---

## Setup (one time, ~1 hour)

> **Running on a server?** Follow **README-SERVER.md** instead. It covers everything below for a cloud server, managed from Windows.
> With `engine: "gomotion"`, skip steps 4 and 6 (ElevenLabs voice and music). Instead, put `GOMOTION_MCP_URL` and `GOMOTION_API_KEY` in `.env`, and choose a voice in `config.yaml` → `gomotion.voice`.

**1. Install Python 3.11+ and FFmpeg**
- Windows: install Python from python.org (tick "Add to PATH"), then in a terminal: `winget install ffmpeg`
- Mac: `brew install python ffmpeg`

**2. Download this folder and install the libraries**
```
cd the-untaken-map
python -m venv .venv
.venv\Scripts\activate        (Windows)   |   source .venv/bin/activate   (Mac)
pip install -r requirements.txt
```

**3. API keys**: copy `.env.example` to `.env` and fill in:
- `ANTHROPIC_API_KEY` from https://console.anthropic.com → API Keys (add ~$10 credit to start)
- `ELEVENLABS_API_KEY` from https://elevenlabs.io → Profile → API Keys

**4. Pick a voice**: in ElevenLabs → Voice Library, choose a calm, deep documentary narrator. Add it to "My Voices", copy its **Voice ID**, and paste it into `config.yaml` → `voice.voice_id`.

**5. YouTube access** (for uploads and comments)
1. Go to https://console.cloud.google.com → create a project named "Untaken Map".
2. APIs & Services → Library → enable **YouTube Data API v3**.
3. OAuth consent screen → External → add your own Gmail as a **Test user**.
4. Credentials → Create credentials → OAuth client ID → **Desktop app** → Download JSON.
5. Save the file as `secrets/client_secret.json`.
6. The first upload opens a browser window to log in. After that it remembers you. If it stops working after a week, delete `secrets/token.json` and log in again.

**6. Music (optional)**: download a few calm orchestral or ambient tracks from YouTube Studio → Audio Library into `assets/music/`.

**7. Phone-verify your YouTube channel** (youtube.com/verify). Custom thumbnails need this.

---

## Making a video

```
python run.py find-topics                # Claude researches 10 ideas (~$0.50-1)
python run.py topics                     # read them
python run.py approve 3                  # pick idea #3  (add --title "..." to change the title)
python run.py write <slug>               # research + script + fact-check (~10 min, ~$1-2)
   -> open projects/<slug>/script.md and factcheck.md, fix problems, add your own angle
python run.py approve-script <slug>
python run.py produce <slug>             # voice + images + editing + thumbnails (30-90 min on a laptop)
python run.py upload <slug>              # uploads as PRIVATE
   -> watch it in YouTube Studio, then publish or schedule it
python run.py comments-draft             # Claude drafts replies to new comments
   -> in data/comment_drafts.json set "approved": true on the good ones
python run.py comments-post
```

`python run.py list` shows every video and what it is waiting for.
`python run.py auto` does every step that needs no approval. Schedule it (below) and it writes scripts and renders videos while you sleep.

**If something fails**, just run the same command again. Every finished step is saved, so you never pay twice for the same work.

### Run it automatically
- **Windows:** Task Scheduler → Create Basic Task → Daily, 2:00 AM → Program: `C:\path\the-untaken-map\.venv\Scripts\python.exe`, Arguments: `run.py auto`, Start in: `C:\path\the-untaken-map`
- **Mac/Linux:** `crontab -e` → `0 2 * * * cd ~/the-untaken-map && .venv/bin/python run.py auto`

---

## What's in each video folder (`projects/<slug>/`)
| File | What it is |
|---|---|
| `research.md` | Sourced research dossier |
| `script.md` | Narration. `## ` lines are chapter titles (not spoken). **You can edit this.** |
| `factcheck.md` | Claims to double-check. **Read before approving.** |
| `narration.mp3`, `timeline.json` | Voiceover and word timings |
| `shot_plan.json`, `frames/`, `credits.json` | Pictures and their licenses |
| `video.mp4`, `captions.srt` | The finished video and its captions |
| `thumbnail_1-3.jpg` | Use all three in YouTube Studio's **Test & Compare** |
| `metadata.json` | Title, description with chapters, sources and credits, tags, pinned comment |

---

## Roadmap (next upgrades)
1. **Animated maps**: real borders, arrows and highlighted territories drawn from historical map data. This becomes the channel's signature look (replaces the plain "map cards").
2. **AI-generated scenes** for moments with no photos (Flux or Midjourney), clearly styled as illustrations.
3. **Telegram approvals**: approve topics and scripts from your phone.
4. **Cloud server** (Hetzner or DigitalOcean) so it runs 24/7 without your laptop.
5. **Analytics loop**: read each video's click-through rate and retention, then steer future topics and titles toward what works.
