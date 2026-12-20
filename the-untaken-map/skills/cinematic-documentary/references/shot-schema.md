# shots.json reference

One JSON file drives the whole video. Times are **absolute seconds on the voiceover clock**
(take them from `words.json`). Canvas is 1920×1080; every `x`, `y`, `pos` is in those pixels.
A working 50-second example lives in `references/example-tesla/shots.json`.

## Top level

| key | meaning | default |
|---|---|---|
| `duration` | total length in seconds = last spoken word + ~1.6 s | required |
| `fade_in` | fade from black at the start | 0.6 |
| `fade_out` | `[start, length]` fade to black at the end | `[duration-1.5, 1.5]` |
| `trans_dur` | length of every transition, centred on the cut | 0.6 |
| `grain` | film-grain strength (8 subtle … 16 heavy) | 11 |
| `img_dir` | folder of `<key>.jpg` photos | `<project>/img` |
| `music` | `{"chords": [[sec,"Dm"],…], "pulse": [[a,b],…]}`, chords from Dm Bb F C Gm A | built-in progression |
| `music_db`, `sfx_db` | bed and SFX level under the voice | -13, -13 |
| `shots` | list of shots, back to back, no gaps | required |

## Every shot

| key | meaning |
|---|---|
| `id` | unique integer |
| `type` | `scrapbook`, `hero` or `map` |
| `start`, `end` | seconds; `end` of one shot = `start` of the next |
| `trans` | transition *into* this shot: `blur` (default), `glitch`, `flash`, `fade`, `cut` |

## `scrapbook`: archival photos in polaroid frames (the main look)

```json
{"id":4,"type":"scrapbook","start":15.4,"end":19.4,"bg":"blur:adams","bg_dark":0.45,"trans":"blur","push":0.03,
 "photos":[{"img":"motor","x":560,"y":430,"w":620,"aspect":1.3,"rot":-4,"frm":"left","at":15.45,"label":"AC INDUCTION MOTOR"}],
 "year":{"text":"1888","at":15.56,"pos":[1290,90]},
 "headline":{"lines":["NIKOLA","TESLA"],"at":28.5,"pos":[120,250],"size":200},
 "tags":[{"text":"ALTERNATING CURRENT","at":15.94}],"tag_pos":[120,820],
 "stamp":{"text":"VS","at":20.56,"pos":[960,470]},
 "labels":[{"text":"LOOSE LABEL","at":16.0,"pos":[900,950],"rot":-2}]}
```

- `bg`: `"dark"` (charcoal paper, film strip, torn kraft corner) or `"blur:<key>"` (that photo enlarged, blurred, darkened by `bg_dark`, 0.3 = very dark … 0.6 = light).
- `push`: slow whole-frame zoom over the shot (0.03 default, 0.05 for endings).
- `photos[]`: `img` key · `x,y` centre · `w` outer width px · `aspect` w/h of the window (photo is cover-cropped) · `fy` vertical crop focus 0 = top … 1 = bottom (0.2 for portraits so heads aren't cut) · `rot` degrees · `frm` slide-in side `left/right/bottom/top` · `at` entry time · `tape` true/false · `label` kraft caption under the frame · `dim_at` darkens the photo from that time · `mode` `bw` (default) or `sepia`.
  The frame's height is about `w/aspect`; keep it inside the 1080 px canvas.
- `year`: big Oswald number typed digit by digit (≈150 px tall, about 75 px per digit).
- `headline`: big split-word Oswald lines (`size` 128–200), lines slide in 0.12 s apart.
- `tags[]`: red typewriter boxes stacked 68 px apart from `tag_pos`, typed at 32 chars/s. Each `at` = the word's start time. Keep them under ~24 characters.
- `stamp`: red rubber-stamp word that slams in (VS, CLASSIFIED, 1929…).

## `hero`: one full-frame photo with a Ken Burns move

```json
{"id":8,"type":"hero","start":30.1,"end":32.85,"img":"lab_sparks","fy":0.5,"z0":1.0,"z1":1.12,"px0":0,"px1":-80,"py0":0,"py1":0,
 "reveal":[30.1,1.2],"grad_left":0.8,"trans":"flash",
 "tags":[{"text":"COLORADO SPRINGS · 1899","at":30.3}],"tag_pos":[120,840],
 "title":{"text":"TITLE","at":31.0,"pos":[120,560],"sub":"subtitle typed under it"}}
```
Use it only for landscape photos at least 1600 px wide (portraits look soft full-frame, so put them in a scrapbook). `z0→z1` zoom, `px/py` pan in px, `reveal` = `[start, seconds]` fade up from near-black, `grad_left` darkens the left side for text.

## `map`: greyscale map explainer (places, routes, journeys)

```json
{"id":9,"type":"map","start":32.85,"end":38.4,"trans":"glitch",
 "cam":[[32.6,-74.3,40.95,3.2],[37.2,-73.99,40.76,0.55]],
 "focus":[{"lon":-73.97,"lat":40.78,"at":36.9},{"country":"Iran","at":34.0}],
 "dots":[{"lon":-73.9937,"lat":40.7527,"label":"HOTEL NEW YORKER","sub":"ROOM 3327","at":37.25,"dx":24,"dy":-80}],
 "arcs":[{"from":[-72.87,40.95],"to":[[-0.13,51.5],[2.35,48.86]],"at":24.1,"stagger":0.2,"dur":1.6,"lift":0.25}],
 "frame":{"img":"tesla_36","pos":[150,170],"w":380,"ratio":1.15,"fy":0.2,"at":33.0,"label":"NIKOLA TESLA","out":36.0,
          "dim_at":34.74,"label2":"ALMOST FORGOTTEN","label2_at":34.74},
 "date":{"text":"1934 — 1943","at":33.1,"pos":[1060,880],"out":38.0},
 "cloud":0.7}
```
- `cam`: keyframes `[time, centre_lon, centre_lat, span]`, where span is the degrees of longitude across the screen (140 = most of the world, 30 = a region, 4 = a city area, 0.5 = a borough). The camera eases between keys, and the zoom is log-interpolated. When pulling out from a coast, add a middle key over land so the frame isn't empty ocean.
- `focus[]`: glowing yellow outline traced on at `at`. Use `country` (Natural Earth name or ISO3) or `lon/lat` (the landmass/island containing the point).
- `dots[]`: white dot, bold label and underline, optional `sub`; `dx,dy` offset the label.
- `arcs[]`: orange missile/route arcs drawn from `from` to each `to` with a glowing head and a pulse ring.
- `frame`: orange-bordered photo in screen pixels with a label bar. `dim_at` and `label2` switch it to a "faded / forgotten" state; `out` fades it away.
- `date`: big orange typewriter text whose digits scramble and then settle; `out` fades it.
- Clouds appear automatically when zoomed out (`cloud` scales them; 0 turns them off).

## SFX are automatic
`sound.py` reads the same file: whoosh on every transition, a glitch burst for `glitch`, a riser before `flash`, a slide and thud for each photo, typewriter clicks for tags, years, dates and labels, booms for stamps and headlines (bigger for `size` > 160), zaps for arcs and focus outlines, crackle for a `hero` whose img key contains "spark".
