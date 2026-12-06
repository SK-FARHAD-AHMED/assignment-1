"""STAGE 6 - Edit the video.

Each picture gets a slow documentary-style move (zoom in, zoom out, pan),
timed to the narration. Then narration + background music are mixed in.
Captions are written as an .srt file (uploaded to YouTube as real captions,
which is better for search than burned-in text).

Outputs: video.mp4, captions.srt
"""
from __future__ import annotations

import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .common import ROOT, Project, config, log, read_json, run_ffmpeg

MOVES = [
    # zoom in, zoom out, pan right, pan left, slow push to upper area
    ("min(1+0.12*on/{n},1.12)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    ("1.12-0.12*on/{n}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    ("1.12", "(iw-iw/zoom)*on/{n}", "ih/2-(ih/zoom/2)"),
    ("1.12", "(iw-iw/zoom)*(1-on/{n})", "ih/2-(ih/zoom/2)"),
    ("min(1+0.10*on/{n},1.10)", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*0.25"),
]


def render_shot(img: Path, frames: int, move: int, out: Path) -> Path:
    if out.exists():
        return out
    v = config()["video"]
    n = max(frames - 1, 1)
    z, x, y = (s.format(n=n) for s in MOVES[move % len(MOVES)])
    vf = (f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={v['width']}x{v['height']}:fps={v['fps']},"
          f"format=yuv420p")
    tmp = out.with_suffix(".tmp.mp4")
    run_ffmpeg(["-i", str(img), "-vf", vf, "-frames:v", str(frames), "-r", str(v["fps"]),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(tmp)])
    tmp.rename(out)
    return out


def write_srt(p: Project) -> None:
    tl = read_json(p.path("timeline.json"))

    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    cues = []
    for para in tl["paragraphs"]:
        # split into caption-sized pieces (~12 words), timed by share of characters
        words = para["text"].split()
        pieces, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 12 or re.search(r"[.!?]$", w) and len(cur) >= 5:
                pieces.append(" ".join(cur))
                cur = []
        if cur:
            pieces.append(" ".join(cur))
        total = sum(len(x) for x in pieces) or 1
        t = para["start"]
        span = para["end"] - para["start"]
        for piece in pieces:
            d = span * len(piece) / total
            cues.append((t, t + d, piece))
            t += d
    lines = [f"{i}\n{ts(a)} --> {ts(b)}\n{text}\n" for i, (a, b, text) in enumerate(cues, 1)]
    p.path("captions.srt").write_text("\n".join(lines), encoding="utf-8")


def run(p: Project) -> None:
    if p.path("video.mp4").exists():
        log("Video already assembled.")
        return
    v = config()["video"]
    fps = v["fps"]
    shots = read_json(p.path("shots.json"))
    duration = read_json(p.path("timeline.json"))["duration"]
    seg_dir = p.path("segments")
    seg_dir.mkdir(exist_ok=True)

    # Frame-exact boundaries so the pictures never drift away from the voice.
    bounds = [0.0] + [s["start"] for s in shots[1:]] + [duration]
    jobs = []
    rng = random.Random(p.slug)
    last_move = -1
    for k, s in enumerate(shots):
        f = round(bounds[k + 1] * fps) - round(bounds[k] * fps)
        if f <= 0:
            continue
        move = rng.choice([m for m in range(len(MOVES)) if m != last_move])
        last_move = move
        jobs.append((p.dir / s["image"], f, move, seg_dir / f"{k:05d}.mp4"))

    log(f"Rendering {len(jobs)} shots ({duration / 60:.1f} min)... this is the slow part")
    workers = max(1, (os.cpu_count() or 2) // 2)
    done = 0
    with ThreadPoolExecutor(workers) as pool:
        for _ in pool.map(lambda j: render_shot(*j), jobs):
            done += 1
            if done % 25 == 0 or done == len(jobs):
                log(f"  {done}/{len(jobs)} shots")

    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{j[3].name}'\n" for j in jobs), encoding="utf-8")

    music_files = sorted((ROOT / v["music_dir"]).glob("*.mp3"))
    args = ["-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(p.path("narration.mp3"))]
    if music_files:
        music = rng.choice(music_files)
        log(f"  music: {music.name}")
        args += ["-stream_loop", "-1", "-i", str(music),
                 "-filter_complex",
                 f"[2:a]volume={v['music_volume']},afade=t=in:d=3[m];"
                 f"[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                 "-map", "0:v", "-map", "[a]"]
    else:
        log("  no music in assets/music - narration only")
        args += ["-map", "0:v", "-map", "1:a"]
    args += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
             "-movflags", "+faststart", str(p.path("video.mp4"))]
    run_ffmpeg(args)
    write_srt(p)
    log(f"Video ready: {p.path('video.mp4')}")
