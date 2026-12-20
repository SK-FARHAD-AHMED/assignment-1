# Style guide: what makes it look like the references

The look blends two documentary styles: a **vintage scrapbook** (archival black-and-white photos
in white polaroid frames on dark or blurred backgrounds, red typewriter tags, big year numbers)
and a **map explainer** (grey land on black sea, drifting clouds, glowing yellow outlines,
orange arcs and dates). Film grain, dust, scratches, vignette and flicker tie them together.

## Picking the shot type for each line
| narration talks about… | shot |
|---|---|
| a person, an invention, an object, an event, a feeling | `scrapbook` (1–2 photos) |
| a name reveal / title moment ("His name was…") | `scrapbook`, `bg:"dark"`, big `headline` size ~200 + a dates tag, `trans:"glitch"` or `flash` |
| a rivalry or comparison | `scrapbook` with two photos sliding in from left and right + `stamp` "VS" |
| a place, a city, a country, a journey, a war, "across the world" | `map` |
| one spectacular wide photo (lab, battle, skyline) | `hero` with a slow push, `trans:"flash"` |
| the ending / emotional close | `scrapbook` with one large photo, tags stacking word by word, `push 0.05`, fade out |

## Pacing
- One shot per sentence or clause: **3–6 s each**, never under 2.5 s, never over 7.5 s.
- Cut points sit on the first word of the new idea (its start time in `words.json`).
- Inside a shot, something new appears every 0.7–1.5 s: a photo slides in, a tag types, a year types, a stamp hits. Time each one to **the start of the word it illustrates**.
- Tags quote or compress the narration's key nouns ("EVERY LIGHT", "UNFINISHED DREAMS"), in all caps, at most 3 per shot.
- Vary transitions: mostly `blur`; `glitch` into and out of every map and into the title; `flash` for electric or explosive moments. Don't use the same non-blur transition twice in a row unless it involves a map.
- Alternate backgrounds (`dark` → `blur:photo` → map …) so consecutive shots never look the same.

## Layout rules (1920×1080)
- Keep 100 px safe margins. Tags live bottom-left (`tag_pos ≈ [120, 800–840]`) or mid-left beside a photo.
- Two photos: a large one (w 760–860) and a smaller one (w 380–560) overlapping a little, rotated in opposite directions (-5…+6°).
- One photo plus text: the photo on the right half (x≈1180–1360), with the year or headline and tags on the left.
- Portraits: `aspect 0.75–0.85`, `fy 0.2`. Landscapes: `aspect 1.2–1.4`. Wide strips (bulbs, panoramas): up to 1.8.
- Years sit above or beside the photo they belong to, never over a face.
- Maps: the date goes bottom-left or bottom-right, the framed photo in the upper-left or upper-right corner, and labels away from where arcs travel.

## Accuracy rules (documentary credibility)
- Every year, date, place and label must be factually right. Check anything you aren't sure of with a web search.
- A label must match what the photo actually shows. If a photo is from a later era (cars, modern buildings), don't caption it with an older year; describe the place instead.
- Prefer real archival photos of the actual subject. Use symbolic stand-ins (an old street, a bulb, a crowd) only for abstract lines.
- Never use AI-generated images for real people.

## Colour and fonts (built into the renderer)
- Photos are graded to neutral black-and-white with autocontrast. Accents: red `#C62F2A` for tags and stamps, orange `#F08A24` for dates, arcs and frames, yellow `#FFCE3A` for the map glow.
- Oswald (bold condensed) for years and headlines, Courier Prime Bold for tags, labels and dates, Montserrat ExtraBold for map labels.

## Sound
A generated cinematic pad (D-minor family), a heartbeat pulse in tense sections, and automatic SFX.
Choose chord changes at shot boundaries: Dm for mystery and sadness, Bb or F for wonder, C for rising action, Gm for loss.
The voice must always sit on top: music ≈ 12–17 dB under the voice, ducked further while he or she speaks.
