# Styles: what each one is for and how to route the script

Each style folder has a `STYLE.md` with its full workflow. This page is the quick guide for step 3 of the main skill: matching script lines to styles.

## Routing cues

| The script line is about... | First choice | Also good |
| --- | --- | --- |
| A country, border, region, route, march, invasion, spread | Map animation | Evidence board (map board) |
| A place on Earth seen from above, terrain, a city's layout | Map animation (satellite screenshot as basemap) | Low-poly 3D |
| A specific year, a jump in time | Vox explainer (year card) | Vintage film (intertitle) |
| A document, letter, treaty, headline, quote | Vox explainer (document zoom + red circle) | Evidence board |
| A number, statistic, growth, scale | Vox explainer (counter, stream) | Infographics, Low-poly 3D |
| How a system works inside | Vox explainer (network) | Infographics |
| The turn of the argument ("not X, but Y") | Vox explainer (statement) | Infographics (neon card) |
| Several people and how they connect | Evidence board | Vox explainer |
| A dramatic historical moment (a battle, an assassination, an escape) | Vintage silent film | Detailed 2D |
| One character's life, feelings, a backstory | Detailed 2D | Cutout tales, Cartoon explainer |
| A company, founder, scandal, simple explanation | Cartoon explainer | Infographics |
| Everyday life, "what if you were born as..." | Cutout tales | Pixel story |
| A process, comparison, list, pros and cons | Infographics | Vox explainer |
| Space, size, distance, what-if scenarios | Low-poly 3D | Map animation |
| A light or playful beat | Pixel story | Cutout tales |

Good documentaries keep one "home" style (usually Evidence board, Map or Vox) and cut away to the others for specific moments. With three or more styles picked, aim for the home style in about half the sections.

## The styles

### Evidence board - `styles/documentary` (board_engine.py)
One continuous camera over a dark teal map board with pinned archival photos, red circles and strings, typed name tags, stamps, year and thesis cards, a glitch end title. Python + OpenCV + Pillow. Needs: photos of people and events (user). Draws: map, notes, stamps, labels. Speed: fast (CPU, parallel chunks).

### Vintage silent film - `styles/documentary` (vintage_engine.py)
Sepia side-view 2D scenes with boiling lines on twos, grain, scratches, flicker, gate weave, iris wipes and an intertitle card. Usually 6 to 15 seconds for a key moment. Draws everything itself. Keep violence to flashes, smoke and intertitles.

### Map animation - `styles/map-animation`
Scene JSON rendered in headless Chromium: real country, state and province borders, colour highlights, glowing paths, pins, icons, keyword captions, blueprint cut-aways; on a built-in globe or on a user's map or satellite screenshot (auto-aligned). **Set `"width": 1920, "height": 1080`.** A user's vintage map image can be the basemap for every map section (georeference it with `scripts/georef.mjs`).

### Vox explainer - `styles/vox-explainer`
Scene JSON rendered in headless Chromium: a depth-of-field map board, photos, typewritten documents and clippings with red marks, a timeline scrubber, year cards, kinetic statements, counters, neural networks, particle streams, halftone portraits. Photos from the user. Speed: about 4 to 8 seconds of video per minute per worker.

### Detailed 2D - `styles/detailed-animation`
Python + Pillow, supersampled: thick dark outlines, flat two-tone shading, moody lit sets, slow push-ins, chapter cards, chibi flashbacks. Draws every character and set. Slowest of the 2D styles; render sections in parallel.

### Cartoon explainer - `styles/cartoon-explainer`
Python + Pillow: round white-head characters with stick limbs, muted one-point-perspective sets, typewriter captions, speech bubbles, evidence boards. Real people only as simple caricatures by hair, glasses and outfit.

### Cutout tales - `styles/cutout-tales`
Python + pycairo: flat puppet rigs that barely move while the camera and overlays carry the energy; name tags, stamps, star ratings, speech bubbles; dusk sets, westerns, modern rooms. Has its own `sfx.py` (use its track as the section's `audio`).

### Infographics - `styles/infographics`
Python + pycairo: outline-free adult characters, saturated backgrounds, purple neon statement cards, name callouts, panels, isometric documents, maps. Designed on a 1280x720 grid and drawn at 1920x1080.

### Low-poly 3D - `styles/3d-lowpoly`
three.js filmed in headless Chromium: blocky people, flat-shaded sets (outdoor, indoor, space), corner HUD counters, italic captions, info and title cards. Good for "what if", scale and journeys. Node packages come from the skill's setup.

### Pixel story - `styles/pixel-story-video`
Python + Pillow on a 384x216 pixel canvas scaled x5: banded skies, chunky outlined sprites, grassy pop-in tags, big outlined captions, feelings as little creatures, chiptune music (use it quietly as the section's `audio`, or turn the drone bed off for that section). Character design approval first.

## Section contract (every style)

- Input: the section's sentences with times relative to the section start (subtract the section's `start` from `timing.json`).
- Output: `sections/<id>.mp4`, silent, 1920x1080, 30 fps, at least `end - start` seconds long. Optional `sections/<id>.cues.json` (sound_bed keys: whoosh, type, thud, shot, scratch, tension, film, engine, tick, pop) or `sections/<id>_sfx.wav`.
- Never mix the voiceover into a section: assemble.py adds it once for the whole video.
