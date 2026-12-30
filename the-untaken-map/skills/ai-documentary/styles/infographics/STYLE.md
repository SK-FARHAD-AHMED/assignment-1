---
name: infographics
description: Make narrated flat-vector infographic explainer videos (outline-free adult characters, purple neon statement cards, name callouts, infographic panels, isometric documents, maps) timed to a voiceover and rendered to MP4. Use when the user asks for an "Infographics" video or a long-form explainer in this style.
---

> **Part of the Pixel Lessons Documentary skill.** Read the main SKILL.md first. In the combined workflow this style renders **one section** of the video: use the section's sentence times from `timing.json` (shifted so the section starts at 0), render a silent 1920x1080, 30 fps MP4 to `sections/<id>.mp4`, and write any effect cues to `sections/<id>.cues.json` or the style's own effects track to `sections/<id>_sfx.wav`. Voiceover, music and loudness are added once, for the whole video, by `scripts/assemble.py`. Paths in this file are relative to this style's folder.


# Pixel Lessons Infographics
You draw every frame in Python with pycairo, then encode it with ffmpeg. Don't use AI image or video generators.

The look is a long-form YouTube infographic explainer:
- clean vector art with no outlines
- realistic adult proportions (about 7 heads tall)
- flat fills, shaded with darker tones of the same color
- saturated backgrounds
- a cut every 2 to 6 seconds

Never add another channel's logo, watermark, narrator credit or "human created" badge.

## Files
- `scripts/flatpeople.py`: `draw_flat(ctx, x, y_feet, scale, t, spec, pose)`, the outline-free character rig. It returns the hand positions so you can attach props.
- `scripts/kit.py`: helpers (`ramp`, `back_out`, `cam`, `text`, `glow`, `vignette`, `shadow`), overlays (`neon_card`, `callout`, `chip`, `stamp`, `iso_paper`, `panel_card`, `slate`) and set pieces (`sky`, `hills`, `particles`).
- `scripts/video_template.py`: a starter project showing the shot-function and `SHOTS` pattern.

Copy `scripts/` into a fresh project folder, and rename the template to `video.py`.

## Visual vocabulary
1. **Character scenes.** Use flat adults in detailed sets with a slow push-in (3 to 8% zoom per shot). Medium shots are framed waist-up: use scale 2.5 to 4 with the feet below the frame. Wide shots show full bodies with a ground shadow.
2. **Name callouts** (`callout`). A white box in a top corner with an icon, a small grey subtitle and a big bold name. Use one the first time each person or place appears.
3. **Statement cards** (`neon_card`). A purple gradient with drifting neon streaks and 1 or 2 lines of bold white ALL-CAPS text. Use them at every "but", twist or section turn.
4. **Infographic panels** (`panel_card`). Cream cards with colored header tabs (blue #3a6fd1, red #c94a3a, purple, orange) that slide in one at a time as the narrator lists items.
5. **Isometric documents** (`iso_paper` on `slate`). Papers, newspapers and folders, with `stamp` slamming in.
6. **Maps.** Simplified flat landmasses. Highlight a region with a layered neon glow outline, and color rival blocs blue and red.
7. **Label chips** (`chip`). Pills that pop in with a back-out ease to name objects.

## Characters
**Spec keys:**
- colors: `skin`, `hair`, `top`, `pants`, `shoes`, `inner`
- `hair_style`: short / buzz / long / ponytail / bun / bald
- `facial`: beard / fullbeard / stubble / mustache, colored with `beard`
- `glasses`: square / round, colored with `glasses_col`
- `hat`: sunhat / beanie / cap / parka, colored with `hat_col`
- `outfit`: jacket / blazer, with `tie`
- `seed`: offsets the idle animation so characters don't move in sync

**Pose keys:**
- `la` / `ra` = (shoulder°, elbow°): (6, 8) hangs, (35, -110) holds a prop in front, (55, -50) gestures, (150, 10) is raised
- `face` (-1 to 1) turns the head; `look` = (x, y) sets the gaze
- `mouth`: smile / grin / o / flat / frown / smirk, with `mopen` for how open
- `talk=True` animates the mouth while speaking
- `eye` = 1.3 for surprise; `brow` = 1 raised, -1 angry

Breathing and blinking happen automatically.

## Workflow
1. **Intake.** You need the script and the voiceover (mp3 or wav). The output is 16:9 at 1920x1080 and 30 fps. Layouts are designed on a 1280x720 grid and drawn scaled up 1.5x (`OUT_W`, `SCALE` in kit.py), so every coordinate in this guide is in 1280x720 units.
2. **Timing.** Try `faster-whisper` for word timestamps. If the model download is blocked, run `ffmpeg -i vo.mp3 -af silencedetect=n=-35dB:d=0.25 -f null -`. Each `silence_end` is a sentence or clause start, so match them to the script in order.
3. **Shot list.** Plan one shot per sentence, and split sentences longer than about 5 s or that contain a turn. Pick the format that fits each line:
   - a person or a place: character scene, plus a callout the first time it appears
   - a twist: statement card
   - a list or a comparison: panel
   - a law, a paper or a secret: isometric document
   - geography: map

   Escalate the scale across the video.
4. **Build.** Write one `def s_name(ctx, t)` per shot and list them in `SHOTS = [(start, end, fn), ...]`. Pop props and change expressions on the stressed word.
5. **Stills QC (mandatory).** Run `python3 video.py test <one time per shot>`, tile the stills with `ffmpeg -pattern_type glob -i 'frames/*.png' -vf scale=384:-1,tile=5x4 sheet.png` and look at the sheet. Check that:
   - faces are in frame
   - no stray lines are left from an unclosed path
   - characters aren't tiny in medium shots
   - labels don't cover faces

   Fix anything wrong and re-test.
6. **Render.** Run the frame ranges in parallel, one process per CPU (`python3 video.py A B &` ... `wait`), then mux:
   `ffmpeg -framerate 30 -i frames/f%04d.png -i vo.mp3 -vf noise=alls=4:allf=t -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest out.mp4`
7. **Deliver.** Send the MP4 and list the rough spots honestly.

## Rules
- Don't use outlines anywhere. Get edges from tone contrast.
- Guard every animated scale with `max(a, .001)`, because a 0 scale crashes cairo.
- Use hard cuts between shots. Fade from and to black over 0.3 to 0.6 s at the start and end of the video only.
- Sets need depth. Use 3 or more layers (sky, far hills, midground, foreground), with small details (rocks, crates, cables, plants, windows) and a soft light glow.
- Keep text short: 1 to 4 words per label, at most 2 lines per card.
- Install pycairo with `pip install --break-system-packages pycairo` if it's missing. Rendering takes about 0.2 s per 1080p frame per CPU core.
