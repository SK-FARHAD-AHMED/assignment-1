---
name: cartoon-explainer
description: Cartoon Explainer- make 'Explained Like You're 5' style narrated cartoon explainer videos (hand-drawn round-head characters, muted sets, typewriter captions, evidence boards) about companies, people or scandals.
---

> **Part of the Pixel Lessons Documentary skill.** Read the main SKILL.md first. In the combined workflow this style renders **one section** of the video: use the section's sentence times from `timing.json` (shifted so the section starts at 0), render a silent 1920x1080, 30 fps MP4 to `sections/<id>.mp4`, and write any effect cues to `sections/<id>.cues.json` or the style's own effects track to `sections/<id>_sfx.wav`. Voiceover, music and loudness are added once, for the whole video, by `scripts/assemble.py`. Paths in this file are relative to this style's folder.


# Cartoon Explainer 

Style learned from two reference videos ("The Rise of Anthropic Explained Like You're 5", 17:50; "Jensen Huang Scandal Explained Like You're 5", 14:30). 1920x1080, 30 fps, long-form (12-18 min) storytelling documentary for business/tech topics.

Starter code: `scripts/kit.py` (Pillow drawing helpers + a demo render). Run `python3 scripts/kit.py out.mp4` to check the setup.

## Visual style
- **Characters**: white round heads, dot/oval eyes with simple brows, small mouth; thin black stick limbs; clothed torsos (suits, sweaters, lab coats). Identity carried by hair shape/colour, glasses, beard, clothing colour, tie colour. Real people = simplified caricature by hairstyle + glasses + signature outfit. Background extras are grey faceless silhouettes.
- **Line & colour**: hand-drawn black outline (~3-4px, slightly wobbly), flat fills + one soft shade layer, desaturated muted palette (slate blues, warm browns, olive, greys). One accent colour per brand. Vignette/darkened edges on many shots.
- **Sets**: one-point perspective offices, classrooms with chalkboards, boardrooms, server rooms, city skylines at dusk, period streets. Spotlight cones for interrogation/drama shots.
- **Text**: hand-lettered italic marker font (e.g. Caveat / Patrick Hand / Kalam). Uses: rounded white speech bubbles; floating italic labels with a curved arrow pointing at the subject ("around 60 executives ->"); location/date stamps top-right ("1980s, San Francisco"); large italic name captions top-left.
- **Recurring shot types**:
  1. Character in a set reacting (workhorse, ~60% of shots)
  2. Top-down desk/corkboard: documents, polaroids, sticky notes, red string, stamps (BANNED, RESIGNED, PAID IN ADVANCE) - the investigation board
  3. Fake UI screens: chat app, profile page, quarterly report bar charts, revenue table with a highlighted row
  4. Simple diagrams: cycles with arrows, maps with dashed routes and pins, big counters ("1,500,000")
  5. Black title cards with one white italic line ("And it gets better.", "Until...") for pacing beats
  6. Opening hook: zoomed headline text on halftone paper with a highlighted phrase
  7. Big-number/scale gags (endless rows of people, a sea of chips)
- **Comedy**: literal visual jokes on the narration (cobwebs on the No. 2 desk, an empty "Succession Plan" form), deadpan reactions.

## Motion
- Mostly static illustrations with slow camera push-in or lateral drift (~2-5% over the shot).
- Bubble and label text types on letter by letter in sync with narration.
- Small acting changes: blink, eye shift, mouth swap, head tilt, arm raise; objects pop or slide in (stamps slam with a small scale bounce, arrows draw on).
- Hard cuts; average shot ~3-6 s; occasional rapid 1 s cuts for punchlines. No transitions besides cuts and cut-to-black.

## Script & structure
- Narrator: casual, simple, short sentences, setup -> twist -> punchline. Explains with everyday analogies (toaster, lemonade stand, a shop that only sells potato chips).
- Arc: cold-open hook (shocking headline) -> origin/backstory -> rise -> conflict/scandal -> investigation (follow the money) -> consequences -> open-question ending.
- Mark beats with black title cards every 2-4 minutes.

## Production pipeline (all drawn in code, no AI image generators)
1. **Script**: write or take the user's script; split into beats of 1-3 sentences.
2. **Voiceover**: user supplies audio, or TTS if a tool is available. Get word timestamps (faster-whisper if the model can be downloaded; else the user's SRT; else estimate ~2.6 words/s).
3. **Shot list** (JSON): per shot - start/end, type, set, characters + expressions, bubble/label text, camera move.
4. **Asset kit** (start from `scripts/kit.py`): heads, bodies, bubbles, label arrows, sets, corkboard, UI templates, stamps, maps. Wobble lines by jittering points +/-1px. Render backgrounds once and cache.
5. **Stills QC**: one frame per shot into a contact sheet (`ffmpeg ... -vf tile=5x6`) and review before full render.
6. **Render**: per frame apply camera transform + typewriter reveal + acting keyframes; pipe raw frames to ffmpeg (`-c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p`).
7. **Mux**: voiceover, optional soft piano/lo-fi bed at about -24 dB ducked under voice, small SFX (pop, stamp thud, typewriter tick).

## Checklist
- Every narration sentence has a matching literal visual.
- On-screen text is short (<= 8 words) and handwritten-style.
- Palette stays muted; one saturated accent per shot.
- Real people only as simplified caricatures; brand names as plain text, never traced logos.
