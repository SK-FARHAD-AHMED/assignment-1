---
name: detailed-animation
description: Make narrated "life story / lore" 2D animated videos in a detailed cel-vector style (thick dark outlines, flat two-tone shading, moody lit sets, slow camera push-ins, cinematic chapter cards, evidence-board props, maps). Use when the user asks for Detailed Animation style, a "born in lore" style biography video, or a dark cartoon character-backstory video.
---

> **Part of the Pixel Lessons Documentary skill.** Read the main SKILL.md first. In the combined workflow this style renders **one section** of the video: use the section's sentence times from `timing.json` (shifted so the section starts at 0), render a silent 1920x1080, 30 fps MP4 to `sections/<id>.mp4`, and write any effect cues to `sections/<id>.cues.json` or the style's own effects track to `sections/<id>_sfx.wav`. Voiceover, music and loudness are added once, for the whole video, by `scripts/assemble.py`. Paths in this file are relative to this style's folder.


# Detailed Animation

A 16:9 (1920x1080, 30 fps) narrated biography/backstory video, 10–15 minutes, told chapter by chapter from a character's birth to the present. Every frame is drawn in code (Python + Pillow, supersampled), then encoded with ffmpeg. No AI image or video generators. Characters are always **original** — never draw existing game, film or brand characters, logos or channel names.

Reference analysis of the two source videos is in `references/style-breakdown.md`. A working starter renderer is in `scripts/render_kit.py`.

## 1. The look (non-negotiable)

**Line & fill**
- Every shape has a near-black outline (`#1a1410`), 4–6 px at 1080p for characters, 2–3 px for background props. Rounded joins.
- Flat fills with exactly one shadow tone (fill darkened ~25%, hue shifted slightly toward the scene's ambient color). Optional single highlight on hair/leather.
- No gradients on characters. Gradients only on skies, windows, light cones and vignettes.

**Two character styles, used on purpose**
- *Chibi* (childhood, flashbacks, comic beats): big round head ≈ 40% of body height, dot eyes with white catch-light, small body, stubby limbs, blue pajamas/simple clothes.
- *Realistic-toon* (adult, drama): proportioned bust shots, square jaw, defined nose line, cheekbone shading, narrowed eyes, rendered from chest up, centered or on a third.
- Switching from chibi to realistic-toon is the visual signal that the character has "grown up".

**Lighting & color grade per scene** (the biggest part of the mood)
- Warm interiors: amber/brown wallpaper with a repeating small pattern, practical lamps, `#c89a5a` → `#6b4524`.
- Night exteriors: deep navy `#121a2e`, sodium-orange street lamps, lit yellow windows.
- Tension: near-black with a single top-down light cone or rim light (orange or red rim on a silhouette).
- Flashback/memory: sepia overlay (desaturate + `#d8b98a` multiply) with a faded ghost of the character.
- Exotic/sunset locations: purple-to-orange gradient sky, silhouetted palms/cacti.
- Always a soft vignette and a light film grain (±4 luma noise).

**Composition**
- Deep one-point-perspective rooms: back wall, two angled side walls, floor with rug. Furniture props tell the era (CRT TV, record player, Christmas tree).
- Hero shots: character bust in the lower 2/3, background softly blurred (gaussian 6–10 px) for depth.
- Silhouette crowds/foreground heads in pure dark shapes for over-the-shoulder shots.

## 2. Recurring shot types (build a function for each)
1. **Bust close-up** — character chest-up, blurred set behind, slow push-in.
2. **Wide set** — full room/street with small full-body characters.
3. **Insert / prop** — top-down table: envelope with handwritten name, newspaper ("The ___ Post"/"Daily News") tilted 10–20°, polaroids pinned with red "DECEASED" stamp, case folder with wax seal, cash stacks, a glass on a coaster.
4. **Map** — parchment map, dotted route line, red pin, polaroid photo clipped on, place names in spaced serif caps.
5. **Chapter card** — black screen, small emblem, `CHAPTER VI` in tracked small serif caps, title in a blackletter/old-style serif ("What Was Left"), fades in/out.
6. **Location tag** — tiny boxed label top-right, tracked caps: `STORY · THE COMIC · CITY`.
7. **Silhouette** — figure fully black against fire/light, rim-lit edge.
8. **Hands** — close-up hands doing an action (wiping a press roller, sliding a paper).
9. **Typography slam** — giant number/date (`1 · 11 · 15`), place sign ("BIENVENIDOS A ___"), venue marquee.
10. **Engagement card** — mid-video parchment "subscribe" scroll and end-screen poll/checklist panel (use the user's own channel name or a neutral placeholder).

## 3. Motion rules (from frame-by-frame sampling)
- Cuts land on narration phrases; average shot 3–6 s.
- Every shot has motion: slow push-in 100%→106% (ease in-out), or a gentle pan of 40–80 px. Never fully static.
- Characters are cut-out puppets: idle bob 2–4 px on a ~2 s sine, blinks every 3–5 s (2 frames), mouth flaps between 3 shapes while their line plays, head tilt ±3°.
- Walks: 4-frame limb cycle while the whole figure slides across.
- Transitions: mostly hard cuts; dip-to-black (8–12 frames) between chapters; cross-dissolve (15 frames) into flashbacks; brief white flash + scale-pop on explosions/impacts.
- FX: flat cartoon fire (layered orange/yellow tongues, flickering per frame), explosion puff with radiating speed lines, steam wisps, rain streaks, snake/props drawn as flat shapes.
- Watermark: small handle bottom-right or top corner at ~35% opacity (user's own handle).

## 4. Pipeline
1. **Intake**: get the script or voiceover. If only a topic, write a chaptered script (cold open → birth/childhood → turning point → 5–7 chapters → present day → CTA).
2. **Timing**: transcribe voiceover with Whisper (`pip install openai-whisper --break-system-packages`) for word timestamps; otherwise estimate 2.6 words/s.
3. **Shot list**: a JSON list `{start, end, type, scene, characters, text, camera}` — one shot per 3–6 s phrase, from the shot types above.
4. **Character sheets**: define each original character once (skin, hair shape, outfit colors, chibi + adult variant) in code so they stay consistent.
5. **Stills QC**: render the middle frame of every shot into a contact sheet and look at it before the full render. Fix outlines, overlaps, off-palette colors.
6. **Render**: frames via `scripts/render_kit.py` pattern (draw at 2x, downsample with LANCZOS), pipe raw frames to ffmpeg: `-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p`.
7. **Audio**: mux voiceover; add low dark ambient/music bed ducked −18 dB under voice, small SFX on fire, impacts, doors.
8. Deliver the MP4 and the contact sheet.

## 5. Quality checklist
- Outline present on every shape; one shadow tone; scene graded to its mood palette.
- No static shots; push-ins eased.
- Chapter cards between acts; at least one map and one evidence-prop insert per chapter-heavy section.
- Characters consistent across shots; chibi for childhood, realistic-toon for adulthood.
- No copyrighted characters, logos or other creators' handles.
