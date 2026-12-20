---
name: cinematic-documentary
description: Turn a voiceover into a finished cinematic documentary video (archival photos in polaroid scrapbook frames, red typewriter tags, big years, greyscale map explainers with glowing outlines and arcs, film grain, music and SFX), with real images sourced from the internet. Use when someone gives a narration/voiceover and asks for a documentary, history or biography video in this style.
---

# Cinematic Documentary Video

Input: one voiceover audio file (any length; 10 s to a few minutes).
Output: a 1920×1080, 30 fps MP4 with the voiceover, generated music and SFX, plus `credits.json` for the video description.

The whole video is driven by one file, `shots.json`. Read `references/style-guide.md` before planning and `references/shot-schema.md` before writing shots. `references/example-tesla/shots.json` is a complete, approved 50-second example: copy its rhythm.

Scripts are in `scripts/` next to this file (call it `$SKILL`). Work in a project folder (call it `$P`) and keep everything there: `words.json`, `img/`, `shots.json`, renders.

## Workflow

Set up a task list with these steps and work through them without stopping for approval unless a step says so.

### 1. Setup (once per machine)
```bash
bash $SKILL/scripts/setup.sh
```
This installs numpy, scipy, pillow, shapely and faster-whisper, checks for ffmpeg, and downloads Natural Earth map data into `$SKILL/assets/map` (set `DOC_MAP_DIR` to put it elsewhere if the skill folder is read-only).

### 2. Timestamp the voiceover
```bash
python3 $SKILL/scripts/transcribe.py voiceover.mp3 $P/words.json
```
Read the printed transcript and the `word@time` line. Fix obvious name misspellings by meaning (Whisper may write "Tesler"); the timings stay valid. Note the audio duration.

### 3. Plan the story and the shot list
Split the narration into beats (one sentence or clause = one shot, 3–6 s). For every beat decide:
the shot type (style guide table), what images it needs, the 1–3 tag words, any year or date, and the transition.
Map beats need real coordinates; look them up rather than guessing. Check every fact you plan to print on screen (years, places, names) with a web search if you aren't certain.

### 4. Source the images from the internet
```bash
cd $P
python3 $SKILL/scripts/source_images.py search "Nikola Tesla portrait" "Wardenclyffe Tower" "New York street 1890s"
```
Pick results that show the actual subject: prefer **Public domain / CC0**, then CC BY or CC BY-SA (credit needed), with a resolution of at least 900 px (1600+ for `hero`). Write `want.json` as `{"key": "Exact File Title.jpg"}` with short snake_case keys, then:
```bash
python3 $SKILL/scripts/source_images.py fetch $P want.json
python3 $SKILL/scripts/source_images.py sheet $P      # then look at $P/sources_sheet.jpg
```
Look at the contact sheet. Replace anything wrong: a map instead of a photo, the wrong person, modern colour photos for a historical claim, watermarks. Typical need is 1–2 images per scrapbook shot and about 12–15 images per minute. Search one subject per query. Wikimedia rate-limits, so batch your queries and let the script's sleeps run. If no request gets through at all, this shell has no network route to wikimedia.org; run the script from a shell that has one.
If the user supplies their own images, put them in `$P/img/<key>.jpg` and skip the search.

### 5. Write `$P/shots.json`
Follow the schema exactly. Rules that matter most:
- Shots are contiguous: each `end` equals the next `start`, the first starts at 0, `duration` = last word end + ~1.6 s, and `fade_out` starts ~1.5 s before `duration`.
- Every `at` comes from `words.json` (the start of the word it illustrates). Photos enter at or just after the shot start.
- Keep layouts inside the canvas: frame height ≈ `w / aspect`, tags stack downward 68 px each.

### 6. Preview, fix, preview
```bash
python3 $SKILL/scripts/docrender.py $P/shots.json $P/preview.jpg --preview 1.0,4.5,8.0,12.0,...
```
Choose 2 times per shot (just after its elements land, and near its end) plus a few transition midpoints. Look at the sheet and fix overlaps, text running off-screen, faces cut by crops (`fy`), empty map frames (add a camera key over land), unreadable tags, and wrong labels. Repeat until clean. This step is fast, so do it thoroughly.

### 7. Render
```bash
python3 $SKILL/scripts/docrender.py $P/shots.json $P/video_noaudio.mp4
```
About 3 minutes per 50 s of video on 2 CPU cores (it uses every core; `START`/`END` env vars render a slice for checks). Run long renders in the background and poll the log.

### 8. Sound and mix
```bash
python3 $SKILL/scripts/sound.py $P/shots.json voiceover.mp3 $P/video_noaudio.mp4 $P/mix.mp4
ffmpeg -v error -y -i $P/mix.mp4 -c:v libx264 -preset medium -crf 28 -pix_fmt yuv420p -c:a copy -movflags +faststart "$P/<Title>.mp4"
```
The second command shrinks the file, because heavy grain makes the raw render huge; CRF 28 still looks clean. Optionally set `music.chords` in shots.json to follow the story's mood (see the style guide).

### 9. QC before delivering
- Sample frames at 2 fps into contact sheets (`ffmpeg -i final.mp4 -vf "fps=2,scale=384:-2" q_%03d.jpg`) and look at all of them.
- Check levels: `volumedetect` on a gap between sentences should read about -26 to -32 dB mean, and a spoken passage about -17 dB. Raise or lower `music_db` if needed.
- Confirm the duration matches the voiceover.

### 10. Deliver
Send the final MP4, then give a short summary of what's in it, list the image credits from `credits.json` (required for any CC BY or BY-SA image, good practice for all), and ask what to change. Changes are edits to `shots.json` followed by a re-render.

## Customising per channel
- Aspect ratio: the renderer is fixed at 1920×1080 (16:9).
- Colour accents and fonts are constants at the top of `scripts/docrender.py` (`RED`, `ORANGE`, `YELLOW`, `F_*`).
- Grain strength: `grain` in shots.json.
