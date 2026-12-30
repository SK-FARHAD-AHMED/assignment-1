# Vox Explainer style guide

## 1. The look

Studied from a 40-second reference edit about the history of AI (Turing, the Dartmouth proposal, the perceptron, Hinton). The skill copies the visual grammar only; it contains no frames, footage or artwork from that edit.

- **World.** A dark teal-grey board (#141c1b to #1c2726) with a world map in flat land shapes (#2c3c3a) and faint coastlines. Country names in wide-tracked mono caps at low opacity.
- **Depth.** Everything lives at a depth `z`: the map at -0.25, photos and papers from 0 to 0.2. The camera has a focus depth, and anything away from it is blurred. Nearer layers move faster (parallax). This is what makes the board feel like a real table filmed with a long lens.
- **Atmosphere.** Floating dust, a heavy vignette, fine film grain, a slow handheld drift. Occasional warm orange light leaks between eras.
- **Evidence.** Black-and-white photos in white paper frames with typewriter captions, sometimes a paperclip. Typewritten documents on cream paper. Newspaper clippings with torn edges. Red hand-drawn circles, underlines, strike-throughs and ink stamps (FAILED, CLASSIFIED) land on the key words.
- **Places.** Red pins with a soft glow, mono labels that type themselves, a red wash around the place being discussed, dashed red threads linking pins and cards.
- **People.** Black name tags with white mono caps (GEOFFREY HINTON).
- **Time.** A thin timeline along the bottom with decade ticks and a red marker for the current year. Big year cards in thin, wide-spaced serif (1950) with red rules either side and digits that roll in.
- **Statements.** One idea in mono caps, then a word struck out in red, then the answer in large serif with a red full stop. ("DON'T ~~PROGRAM IT~~. TRAIN IT.")
- **Data.** On a near-black field: counters (small mono label, big mono number), a neural network (columns of nodes, faint edges, red pulses), particle streams that grow along a curve toward a red target, halftone dot portraits with a red mark.
- **HUD.** Camera brackets in the corners, a blinking red REC dot, a running timecode.

Fonts: IBM Plex Mono (labels, tags, statements), Cormorant Garamond (years, big statements), Special Elite (typewriter), Old Standard TT (newspapers).

## 2. Shot recipes

| Recipe | Use it for | Elements |
| --- | --- | --- |
| Map open | Where the story happens | map + labels + glowing pin with `wash`, camera pushes in |
| Pinned evidence | A person or event at a place | photo (drop in) + nametag + thread to the pin |
| Document zoom | What a paper said | doc, camera pushes in, `circle` or `underline` mark on the key line |
| Headline | Public reaction | news clipping + underline, then a `stamp` (FAILED) |
| Year card | Jumping in time | `year` overlay + timeline marker moves |
| Statement | The turn of the argument | `statement` overlay with a `strike` and a serif answer |
| Counter | Scale or growth | `counter` (with `cover: true`) |
| Network | How a system works inside | `network` (cover) |
| Stream | Growth, data, many examples | `stream` with a `target` |
| Halftone | A person becoming data / an icon | `halftone` with a red `mark` |

Pacing: a new element every 1.5 to 3 seconds. Marks land on the spoken word. Hold each card readable for at least 2 seconds.

## 3. Camera

`camera` is a list of keys `{t, x, y, zoom, focus, ease}`. `x, y` are world pixels (the map origin is 0,0). `zoom` 0.5 shows a region, 1 is normal, 1.5 to 2 reads a document. `focus` is the depth in sharp focus (set it to the `z` of the card being discussed; -0.25 for the map). Ease is `slow` (default), `io`, `out`, `in` or `lin`. A gentle drift is added automatically (`"drift": 0` turns it off). `dof` (default 9) sets how strong the blur is.

## 4. Scene JSON

```json
{
  "width": 1920, "height": 1080, "fps": 30, "duration": 30,
  "map": { "origin": [lon, lat], "scale": 70, "z": -0.25,
           "highlight": [ { "name": "Nepal", "t0": 1, "t1": 12, "alpha": 0.25 } ] },
  "dof": 9, "drift": 1, "dust": true,
  "hud": { "rec": true, "timecode": true },
  "timeline": { "from": 1800, "to": 2025, "step": 25, "marks": [ { "t": 0, "year": 1800 }, { "t": 3, "year": 1814 } ] },
  "camera": [ { "t": 0, "x": 0, "y": 0, "zoom": 0.6, "focus": -0.25 } ],
  "items": [ ... ], "overlays": [ ... ], "leaks": [ { "t": 18, "dur": 1.4 } ]
}
```

`map.scale` is pixels per degree of longitude (Mercator). Country names for `highlight` follow Natural Earth (Nepal, India, United Kingdom, United States of America...). Set `"map": false` for a board without a map.

Every item and overlay has `t0` (appears) and optional `t1` (fades out), `fadeIn`, `fadeOut`.

### Items (on the board, in world space)
- `label` - `lonlat` or `x,y`, `text`, `size`, `alpha`, `spacing`
- `pin` - `lonlat`, `label`, `sub`, `glow`, `wash` (red light on the area), `ring` (crosshair)
- `photo` - `x, y, z, w, h, src, caption, clip, rot, enter` (`drop`, `left`, `right`, `up`), `color: true` keeps colour, `fx, fy` crop focus, `need` (file name shown on the placeholder)
- `doc` - `title` (lines), `byline`, `lines` (typewritten paragraphs), `w, h, textSize`, `filler: false`
- `news` - `masthead` (invented), `date`, `headline` (lines), `sub` (lines)
- `nametag` - `on` (item id) with `dx, dy`, or `x, y`; `text`, `size`, `leader`
- `thread` - `from`, `to` (item ids, or `[x, y]`), `dur`, `dashed`
- `marks` (inside photo/doc/news) - `{kind: circle|underline|strike|stamp, rect: [x, y, w, h] in card pixels, line: n (doc paragraph), t0, dur, text}`

### Overlays (screen space)
- `year` - `text`, `sub`, `size`, `dim`
- `statement` - `lines: [{text, style: mono|serif, t0, size, strike: {from, to, t0}, dimAt, redTail}]`, `dim`
- `counter` - `label, from, to, t0, t1, x, y, prefix, suffix, decimals, log, red, cover`
- `network` - `layers` (nodes per column), `x, y, w, h, pulses, cover`
- `stream` - `curve` (4 points), `count, spread, fan, grow, target, axis, cover`
- `halftone` - `src, x, y, w, h, cell, cut, mark: [x, y], cover`

## 5. Sound

`render.mjs` writes `<out>.cues.json`: whooshes on card entrances and long camera moves, typing on labels and tags, scratches on marks, thuds on stamps and year cards, ticks under counters. The combined skill's `sound_bed.py` turns it into a dark drone and effects bed.
