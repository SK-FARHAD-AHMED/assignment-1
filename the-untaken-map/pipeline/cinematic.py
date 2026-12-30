"""Cinematic scenes on top of the GoMotion video (the owner's "cinematic-documentary" skill).

After GoMotion delivers video.mp4, this stage:
  1. transcribes the narration (word timings),
  2. picks the intro plus a few strong moments later in the video,
  3. lets Claude Code (on your Claude plan) build each scene with the skill in
     skills/cinematic-documentary: archival photos in polaroid frames, red typewriter
     tags, big years, glowing map explainers, film grain,
  4. lays those scenes over the GoMotion picture. The GoMotion voice stays untouched.

No GoMotion credits are used. If anything fails, the plain GoMotion video is kept,
so a video is never lost or paid twice. The original is saved as video_gomotion.mp4.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import requests

from .common import DATA, ROOT, Project, config, log, media_duration, read_json, write_json
from .llm import ClaudeError, ask, claude_exe, plan_env, plan_error

SKILL = ROOT / "skills" / "cinematic-documentary"
BORDERS = ROOT / "skills" / "complete-history-studio"   # moving historical borders
AIDOC = ROOT / "skills" / "ai-documentary"               # Pixel Lessons styles (vox, satellite map, vintage)
MAP_DIR = DATA / "cinematic_map"
MAP_FILES = ("ne_10m_land", "ne_50m_admin_0_countries")
MAP_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{}.geojson"

DEFAULTS = {
    "enabled": True,
    "intro_seconds": 75,     # the cold open is always cinematic (up to this long)
    "extra_scenes": 6,       # strong moments later in the video
    "extra_seconds": 45,     # max length of each later scene
    "model": "sonnet",       # Claude model that builds the scenes (on your plan)
    "procs": 2,              # CPU workers for rendering (2 is safe for a 2 GB server)
    "whisper_model": "base",
    "grade": True,           # one warm film look with grain over the WHOLE video
    "special_styles": ["vox", "satmap", "vintage"],   # extra looks for a few scenes
    "max_special": 2,        # at most this many scenes per video in those (slow) styles
}

STYLE_NAMES = {"classic": "cinematic archival", "border": "moving-border map", "vox": "Vox-style explainer",
               "satmap": "satellite map animation", "vintage": "vintage silent film"}


def available_styles() -> set:
    """special styles whose tools are installed on this machine"""
    ok = set()
    has_pw = shutil.which("node") and (AIDOC / "node_modules" / "playwright").exists()
    if has_pw:
        ok |= {"vox", "satmap"}
    if importlib.util.find_spec("cv2"):
        ok.add("vintage")
    return ok & set(settings()["special_styles"])

# warm documentary film look: slight sepia warmth, lifted contrast, soft vignette, fine grain
GRADE = ("lutyuv=y='clip((val-128)*1.06+128,16,235)':u='(val-128)*0.85+124':v='(val-128)*0.85+133',"
         "vignette=PI/7:eval=init,noise=c0s=6:c0f=t")   # YUV-only: fast on a 2-CPU server


def _ram_gb() -> float:
    try:
        return int(open("/proc/meminfo").read().split()[1]) / 1024 / 1024
    except Exception:
        return 0


def settings() -> dict:
    cfg = {**DEFAULTS, **(config().get("cinematic") or {})}
    cpus = os.cpu_count() or 1
    if cpus >= 4 and _ram_gb() >= 6:      # a bigger server: use more of it automatically
        cfg["procs"] = max(int(cfg["procs"]), cpus - 1)
    return cfg


# ---------------------------------------------------------------- setup

def ensure_setup() -> None:
    MAP_DIR.mkdir(parents=True, exist_ok=True)
    for f in MAP_FILES:
        dst = MAP_DIR / f"{f}.geojson"
        if dst.exists() and dst.stat().st_size > 1000:
            continue
        log(f"  downloading map data {f}...")
        r = requests.get(MAP_URL.format(f), timeout=300)
        r.raise_for_status()
        dst.write_bytes(r.content)
    for mod in ("numpy", "scipy", "shapely", "faster_whisper"):
        try:
            __import__(mod)
        except ImportError:
            raise RuntimeError(f"Python package '{mod}' missing. Send /update in Telegram.")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is missing on the server.")


# ---------------------------------------------------------------- transcript

def transcribe(p: Project) -> list[dict]:
    out = p.path("cinematic/words_full.json")
    words = read_json(out)
    if words:
        return words
    from faster_whisper import WhisperModel
    import numpy as np
    log("  transcribing the narration (word timings)...")
    pcm = np.frombuffer(subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(p.path("video.mp4")), "-vn", "-ac", "1", "-ar", "16000",
         "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    model = WhisperModel(settings()["whisper_model"], device="cpu", compute_type="int8")
    segs, _ = model.transcribe(pcm, word_timestamps=True, language="en")
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
             for s in segs for w in (s.words or [])]
    if not words:
        raise RuntimeError("Could not hear any narration in the video.")
    write_json(out, words)
    return words


def sentences(words: list[dict]) -> list[dict]:
    """Group words into sentences: {i0, i1 (inclusive), s, e, text}."""
    out, start = [], 0
    for i, w in enumerate(words):
        if re.search(r'[.!?]["\')\]]*$', w["w"]) or i == len(words) - 1:
            seg = words[start:i + 1]
            out.append({"i0": start, "i1": i, "s": seg[0]["s"], "e": seg[-1]["e"],
                        "text": " ".join(x["w"] for x in seg)})
            start = i + 1
    return out


# ---------------------------------------------------------------- choosing scenes

PICK_SCHEMA = {
    "type": "object",
    "properties": {"scenes": {"type": "array", "items": {
        "type": "object",
        "properties": {"first": {"type": "integer"}, "last": {"type": "integer"},
                       "why": {"type": "string"},
                       "style": {"type": "string",
                                 "enum": ["classic", "border", "vox", "satmap", "vintage"]}},
        "required": ["first", "last", "why", "style"], "additionalProperties": False}}},
    "required": ["scenes"], "additionalProperties": False,
}


def plan_scenes(p: Project, words: list[dict]) -> list[dict]:
    plan_file = p.path("cinematic/plan.json")
    plan = read_json(plan_file)
    if plan is not None:
        return plan
    cfg = settings()
    sents = sentences(words)

    # 1. the intro: whole sentences from the start, up to intro_seconds
    n = 0
    while n < len(sents) and sents[n]["e"] <= cfg["intro_seconds"]:
        n += 1
    n = max(n, 1)
    scenes = [{"first": 0, "last": n - 1, "why": "intro", "style": "classic"}]
    special = available_styles()
    style_help = "\n".join(x for x in [
        "- classic: archival photos, person cards, documents, number cards (the default)",
        "- border: borders or territory changing over the years (real historical border maps)",
        "- vox: an investigation/turning point told with documents, a treaty, a big year, a number "
        "or a striking statement on a dark evidence board" if "vox" in special else "",
        "- satmap: geography - where places are, a route, an invasion, distances, a region "
        "highlighted on a satellite-look globe" if "satmap" in special else "",
        "- vintage: one dramatic historical moment told like an old silent film (an assassination, "
        "a landing, a signing, a battle - non-graphic)" if "vintage" in special else ""] if x)

    # 2. later moments chosen by Claude
    if cfg["extra_scenes"] > 0 and len(sents) > n + 10:
        listing = "\n".join(f"[{k}] {s['s']:.0f}s: {s['text']}" for k, s in enumerate(sents) if k >= n)
        res = ask(
            f"""This is the narration of a 25-30 minute history documentary, one sentence per line
with its sentence number and start time. Most of the video uses animated maps.
Choose up to {cfg['extra_scenes']} passages that would look best as a cinematic archival
sequence: real people, a famous photo-able event, a dramatic turning point, a big year, a
journey across a map, or borders changing over time (shown with real historical border maps -
include at least one such passage if the story has one). Each passage is a run of whole consecutive sentences lasting
{max(15, cfg['extra_seconds'] // 2)}-{cfg['extra_seconds']} seconds. Spread them out
(at least 3 minutes apart) and never pick the final minute.
Give each passage the style that fits it best:
{style_help}
Use each of vox, satmap and vintage at most once.

SENTENCES:
{listing}""",
            effort="low", json_schema=PICK_SCHEMA, label="pick cinematic scenes", max_tokens=4000)
        last_end = sents[n - 1]["e"]
        for sc in sorted(res["scenes"], key=lambda x: x["first"]):
            a, b = sc["first"], sc["last"]
            if not (n <= a <= b < len(sents) - 2):
                continue
            while b > a and sents[b]["e"] - sents[a]["s"] > cfg["extra_seconds"]:
                b -= 1
            if sents[b]["e"] - sents[a]["s"] < 10 or sents[a]["s"] - last_end < 120:
                continue
            st = sc.get("style", "classic")
            used = [x["style"] for x in scenes]
            if st in ("vox", "satmap", "vintage") and (
                    st not in special or st in used
                    or sum(u in ("vox", "satmap", "vintage") for u in used) >= cfg["max_special"]):
                st = "classic"
            scenes.append({"first": a, "last": b, "why": sc["why"], "style": st})
            last_end = sents[b]["e"]
            if len(scenes) > cfg["extra_scenes"]:
                break

    # 3. turn sentence ranges into exact times (cut in the pauses between words)
    plan = []
    for k, sc in enumerate(scenes):
        i0, i1 = sents[sc["first"]]["i0"], sents[sc["last"]]["i1"]
        a = 0.0 if k == 0 else round((words[i0 - 1]["e"] + words[i0]["s"]) / 2, 2)
        b = round((words[i1]["e"] + words[i1 + 1]["s"]) / 2, 2) if i1 + 1 < len(words) \
            else round(words[i1]["e"] + 0.5, 2)
        plan.append({"n": k, "start": a, "end": b, "i0": i0, "i1": i1, "why": sc["why"],
                     "style": sc.get("style", "classic"), "text": " ".join(w["w"] for w in words[i0:i1 + 1])})
    write_json(plan_file, plan)
    log("  cinematic scenes: " + ", ".join(f"{s['start']:.0f}-{s['end']:.0f}s ({s['style']})" for s in plan))
    return plan


# ---------------------------------------------------------------- one scene

AGENT_PROMPT = """You are making ONE short cinematic scene for the YouTube documentary channel
"The Untaken Map" (map-first alternate-history geopolitics). The scene will be laid over part of
a longer video, so the voice is already final: you only make the PICTURE.

Video title: {title}
This scene is {kind}. Its narration (also in words.json, times in seconds from 0):
"{text}"

Follow the skill instructions in {skill}/SKILL.md and its references (read style-guide.md,
shot-schema.md and the example shots.json first), with these changes:
- Skip setup (step 1), transcription (step 2, words.json is ready), sound (step 8) and delivery.
- Always run the scripts with this Python, never plain python3:
    {py} {skill}/scripts/source_images.py ...
    {py} {skill}/scripts/docrender.py ...
- Work only inside the current folder.
- In shots.json set "duration": {dur}, "fade_in": {fade_in}, and "fade_out": [{no_fade}, 1.0]
  (no fade to black at the end - the video continues). The last shot must end at {dur}.
- Images: real archival photos from Wikimedia Commons of the actual subject. If an image
  search finds nothing usable for a beat, use a `map` shot instead (maps need no photos).
- Use these documentary card styles where the narration fits (all with existing skill features):
  * PERSON CARD when a key person is first named: a scrapbook portrait photo of them, plus a
    `tags` label with NAME in capitals and a second tag with role and years
    (e.g. "FIDEL CASTRO" / "PRIME MINISTER OF CUBA, 1959-76").
  * DOCUMENT REVEAL for a treaty, telegram, memo or letter: a photo of the real document
    (search Commons for it), a red `stamp` (TOP SECRET, EYES ONLY, CLASSIFIED or the year) and a
    `tags` line quoting its key words exactly.
  * NUMBER CARD for a striking figure (45 SQ MI, 2,000 DEAD, $4,085 A YEAR): a `headline` with
    the number on a dark background, size 180-200.
  * STATEMENT CARD for the line that answers a question or turns the story: a `headline` of
    3-7 words from the narration.
  * DATE TAG: whenever the story jumps to a new year or date, show it with `year` or a date tag.
  Keep the voice in control: every card appears exactly when its words are spoken.
- MOVING-BORDER MAP: if this passage is about borders or territory changing over time (an empire
  growing or shrinking, a country splitting, land changing hands, a treaty redrawing the map),
  make the WHOLE scene a moving-border map instead, with real historical borders:
    {py} {borders}/scripts/border_scene.py names YEAR [filter]   (exact state names for a year)
    write border.json (format: run the script with no arguments, or read its first lines)
    {py} {borders}/scripts/border_scene.py render border.json video_noaudio.mp4 --still T check.jpg
    {py} {borders}/scripts/border_scene.py render border.json video_noaudio.mp4
  Set "duration": {dur}. Time each border change, place, arrow and year to the moment its words are
  spoken (words.json). Snapshot years available: 1492 1500 1530 1600 1650 1700 1715 1783 1800 1815
  1878 1880 1900 1914 1920 1930 1938 1945 1960 1994 2000 2010 (earlier ones too). Look at 2-3
  stills (Read the jpg) and fix wrong areas, labels off-screen or a camera that misses the action.
  If the right states do not exist in the data, use the normal cinematic skill instead.
- Check every year, name and place you print on screen. Prefer map shots for places and journeys.
- Do the preview step and fix problems you see before rendering.
- Final step (not needed for a moving-border map - border_scene.py already wrote it): render the full scene to video_noaudio.mp4 in this folder with
    {py} {skill}/scripts/docrender.py shots.json video_noaudio.mp4
When video_noaudio.mp4 exists and is {dur} seconds long, reply with the single word DONE."""

# a few scenes per video use one of these looks instead (Pixel Lessons Documentary styles)
STYLE_COMMON = """You are making ONE short scene for the YouTube documentary channel "The Untaken Map"
(map-first alternate-history geopolitics). It is laid over part of a longer video: the voice is
already final, you only make the PICTURE, as a silent 1920x1080, 30 fps video.

Video title: {title}
This scene is a key moment ({why}). Its narration (also in words.json, times in seconds from 0):
"{text}"

Style for this scene: {style_name}. {style_rules}

Always:
- Work only inside the current folder. Skip setup, voiceover, timing, music, sound and assembly
  steps of the style (words.json already has every word's time; the voice and music are added later).
- The scene must be exactly {dur} seconds. Every element appears exactly when its words are spoken.
- Real photos only: find archival photos of the actual subject on Wikimedia Commons with
    {py} {skill}/scripts/source_images.py search "QUERY" ...
    {py} {skill}/scripts/source_images.py fetch . want.json     (saves img/<key>.jpg + credits.json)
  Never leave an "IMAGE NEEDED" placeholder: if no usable photo exists, use documents, year cards,
  statements, numbers or map elements instead. No "AI RECONSTRUCTION" tags (the photos are real).
- Check every year, name, number and place you print. Invented newspaper names only, no real logos.
  Keep violence non-graphic.
- Look at stills (Read the image files) and fix overlaps, cut-off text and marks that miss their
  words BEFORE the full render: the full render is slow (several minutes), so do it once.
When video_noaudio.mp4 exists and is {dur} seconds long, reply with the single word DONE."""

STYLE_RULES = {
    "vox": """Read {aidoc}/styles/vox-explainer/STYLE.md, its references/style-guide.md and
examples/demo/scene.json first, then write scene.json ("width": 1920, "height": 1080, "fps": 30,
"duration": {dur}) on the dark map board: pins on the real places, pinned photos and typed
documents, red circles and strings, a year card or timeline, a kinetic statement or a counter.
Check:  node {aidoc}/styles/vox-explainer/scripts/render.mjs scene.json sheet.jpg --contact --every 3
        node {aidoc}/styles/vox-explainer/scripts/render.mjs scene.json still.jpg --still T
Render: node {aidoc}/styles/vox-explainer/scripts/render.mjs scene.json video_noaudio.mp4 --workers {procs}""",
    "satmap": """Read {aidoc}/styles/map-animation/STYLE.md, its references/style-guide.md,
references/elements.md and examples/demo.json first. Write scene.json in 16:9 ("width": 1920,
"height": 1080, "fps": 30) on the built-in globe ("basemap": {{"style": "satellite"}}; no image
downloads). Follow the highlight rule: every place named lights up on its word; routes glow, pins pop,
numbers count. Shot times come from words.json; the last shot ends at exactly {dur}. In 16:9 keep
labels and captions inside the frame (captions near the bottom, y about 950).
Check:  node {aidoc}/styles/map-animation/scripts/render.mjs scene.json sheet.png --contact --scale 0.5
        node {aidoc}/styles/map-animation/scripts/render.mjs scene.json still.png --still T
Render: node {aidoc}/styles/map-animation/scripts/render.mjs scene.json video_noaudio.mp4 --workers {procs} --no-sfx""",
    "vintage": """Read {aidoc}/styles/documentary/STYLE.md, its references/style-guide.md and
references/engine-guide.md (the vintage_engine.py part). Read
{aidoc}/styles/documentary/scripts/vintage_engine.py and Write an edited copy named vintage_engine.py
in this folder. It is a worked example (Sarajevo 1914): keep the film machinery (sepia, grain,
scratches, flicker, gate weave, animation on twos, iris wipes, red-only accent) and redraw the
scenes for THIS story: a sepia map of the real place, a side-view scene with period figures,
vehicles or ships acting out the moment, and an intertitle card quoting a short line of the
narration. Set T0 = 0, T1 = {dur}, remove the hard-coded Sarajevo times (69.25 flash etc.), and make
__main__ render frames 0 to {frames} into video_noaudio.mp4 (not vintage.mp4).
Check:  {py} vintage_engine.py stills 2,8,15,...   (writes v_<t>.jpg; Read them)
Render: {py} vintage_engine.py full""",
}


def make_scene(p: Project, sc: dict, words: list[dict]) -> str | None:
    """Returns the scene video path, or None if this scene could not be made."""
    d = p.path(f"cinematic/scene{sc['n']}")
    final = d / "video_noaudio.mp4"
    dur = round(sc["end"] - sc["start"], 2)
    if final.exists() and abs(media_duration(final) - dur) < 0.6:
        return str(final)
    d.mkdir(parents=True, exist_ok=True)
    (d / "img").mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(sc["start"]), "-to", str(sc["end"]),
                    "-i", str(p.path("video.mp4")), "-vn", "-ac", "1", "-ar", "44100",
                    str(d / "voiceover.mp3")], check=True)
    write_json(d / "words.json", [{"w": w["w"], "s": round(max(0, w["s"] - sc["start"]), 2),
                                   "e": round(max(0, w["e"] - sc["start"]), 2)}
                                  for w in words[sc["i0"]:sc["i1"] + 1]])
    cfg = settings()
    py = sys.executable
    style = sc.get("style", "classic")
    if style in STYLE_RULES and style in available_styles():
        rules = STYLE_RULES[style].format(aidoc=AIDOC, py=py, dur=dur, procs=cfg["procs"],
                                          frames=int(round(dur * 30)))
        prompt = STYLE_COMMON.format(title=p.topic["title"], why=sc["why"], text=sc["text"],
                                     style_name=STYLE_NAMES[style], style_rules=rules,
                                     skill=SKILL, py=py, dur=dur)
    else:
        style = "classic"
        prompt = AGENT_PROMPT.format(
            title=p.topic["title"], kind="the opening hook" if sc["n"] == 0 else f"a key moment ({sc['why']})",
            text=sc["text"], skill=SKILL, borders=BORDERS, py=py, dur=dur, fade_in=0.6 if sc["n"] == 0 else 0,
            no_fade=dur + 5)
    tools = "Read,Write,Edit,Glob,Grep,Bash,WebSearch"
    allowed = ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch",
               f"Bash({py} {SKILL}/scripts/*)", f"Bash({py} {BORDERS}/scripts/*)",
               f"Bash(node {AIDOC}/styles/*)", f"Bash({py} vintage_engine.py *)",
               "Bash(ffprobe *)", "Bash(ls *)"]
    env = plan_env()
    env.update(DOC_MAP_DIR=str(MAP_DIR), PROCS=str(cfg["procs"]), NODE_PATH=str(AIDOC / "node_modules"))
    log(f"  scene {sc['n']} ({dur:.0f}s): Claude is building it as a {STYLE_NAMES[style]}...")
    try:
        r = subprocess.run(
            [claude_exe(), "-p", "--output-format", "json", "--no-session-persistence",
             "--model", cfg["model"], "--tools", tools, "--allowedTools", *allowed,
             "--add-dir", str(SKILL), "--add-dir", str(BORDERS), "--add-dir", str(AIDOC), "--strict-mcp-config"],
            input=prompt, capture_output=True, text=True, env=env, cwd=d, timeout=3 * 3600)
        out = json.loads(r.stdout or "{}")
        if out.get("is_error"):
            raise plan_error(str(out.get("result")))
    except subprocess.TimeoutExpired:
        log(f"  scene {sc['n']} took too long - skipped")
        return None
    except json.JSONDecodeError:
        log(f"  scene {sc['n']}: Claude gave no answer ({(r.stderr or '')[-300:]})")
        return None
    if not final.exists():
        log(f"  scene {sc['n']} was not rendered - skipped. Claude said: {str(out.get('result'))[-300:]}")
        return None
    got = media_duration(final)
    if abs(got - dur) > 0.6:
        log(f"  scene {sc['n']} is {got:.1f}s instead of {dur:.1f}s - skipped")
        return None
    return str(final)


# ---------------------------------------------------------------- put it together

def composite(p: Project, scenes: list[tuple[dict, str]]) -> None:
    src = p.path("video.mp4")
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "json", str(src)], capture_output=True, text=True, check=True).stdout)["streams"][0]
    w, h = probe["width"], probe["height"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src)]
    chain, last = [], "0:v"
    for k, (sc, path) in enumerate(scenes, start=1):
        cmd += ["-i", path]
        chain.append(f"[{k}:v]scale={w}:{h},setsar=1,setpts=PTS-STARTPTS+{sc['start']}/TB[s{k}]")
        chain.append(f"[{last}][s{k}]overlay=enable='between(t,{sc['start']},{sc['end']})'"
                     f":eof_action=pass[v{k}]")
        last = f"v{k}"
    if settings().get("grade", True):
        chain.append(f"[{last}]{GRADE}[graded]")
        last = "graded"
    if not chain:
        chain.append("[0:v]null[plain]")
        last = "plain"
    tmp = p.path("video_cinematic.part.mp4")
    cmd += ["-filter_complex", ";".join(chain), "-map", f"[{last}]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-threads", "2", "-x264-params", "rc-lookahead=10:ref=2",   # low memory (2 GB server)
            "-c:a", "copy", "-movflags", "+faststart", str(tmp)]
    log("  combining the cinematic scenes with the GoMotion video...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        tmp.unlink(missing_ok=True)
        why = "out of memory (killed)" if r.returncode in (-9, 137) else (r.stderr or "").strip()[-400:]
        raise RuntimeError(f"combining failed (code {r.returncode}): {why}")
    if abs(media_duration(tmp) - media_duration(src)) > 1.0:
        tmp.unlink()
        raise RuntimeError("Combined video has the wrong length - kept the GoMotion version.")
    src.rename(p.path("video_gomotion.mp4"))
    tmp.rename(src)


def run(p: Project) -> None:
    state_file = p.path("cinematic/state.json")
    state = read_json(state_file, {})
    if state.get("done") or not settings()["enabled"] or not p.path("video.mp4").exists():
        return
    if p.path("video_gomotion.mp4").exists():   # combined earlier but state not saved
        write_json(state_file, {**state, "done": True})
        return
    ensure_setup()
    words = transcribe(p)
    plan = plan_scenes(p, words)
    made = []
    for sc in plan:
        try:
            path = make_scene(p, sc, words)
        except ClaudeError:
            raise                      # plan limit / login: retry on the next automatic run
        except Exception as e:         # one bad scene never blocks the video
            log(f"  scene {sc['n']} failed: {e}")
            path = None
        if path:
            made.append((sc, path))
        elif sc["n"] == 0:
            log("  intro scene could not be made")
    if made or settings().get("grade", True):
        composite(p, made)
    write_json(state_file, {"done": True, "scenes": [s["n"] for s, _ in made]})
    log(f"Cinematic scenes added: {len(made)} of {len(plan)}")
