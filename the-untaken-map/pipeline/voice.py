"""STAGE 4 - Voiceover with ElevenLabs.

Splits the approved script into chunks, sends each to ElevenLabs with the
neighbouring text for natural flow, joins the audio, and keeps word timings
(used later to sync pictures, captions and YouTube chapters).

Outputs: narration.mp3, timeline.json
"""
from __future__ import annotations

import base64
import os

import requests

from .common import Project, config, log, media_duration, read_json, record_cost, run_ffmpeg, write_json

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps"


def parse_script(script: str) -> list[dict]:
    """-> [{'kind': 'chapter'|'para', 'text': ...}] in order."""
    blocks, buf = [], []

    def flush():
        if buf:
            blocks.append({"kind": "para", "text": " ".join(buf).strip()})
            buf.clear()

    for line in script.splitlines():
        s = line.strip()
        if s.startswith("## "):
            flush()
            blocks.append({"kind": "chapter", "text": s[3:].strip()})
        elif not s:
            flush()
        else:
            buf.append(s)
    flush()
    return blocks


def make_chunks(paras: list[str], limit: int) -> list[list[int]]:
    """Group paragraph indexes into chunks under `limit` characters."""
    chunks, cur, size = [], [], 0
    for i, p in enumerate(paras):
        if cur and size + len(p) + 2 > limit:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(i)
        size += len(p) + 2
    if cur:
        chunks.append(cur)
    return chunks


def tts_chunk(text: str, prev_text: str, next_text: str) -> tuple[bytes, dict]:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("ELEVENLABS_API_KEY missing in .env")
    v = config()["voice"]
    r = requests.post(
        API.format(voice=v["voice_id"]),
        headers={"xi-api-key": key, "Content-Type": "application/json"},
        params={"output_format": "mp3_44100_128"},
        json={
            "text": text,
            "model_id": v["model_id"],
            "previous_text": prev_text[-1000:] or None,
            "next_text": next_text[:1000] or None,
            "voice_settings": {
                "stability": v["stability"],
                "similarity_boost": v["similarity_boost"],
                "style": v["style"],
            },
        },
        timeout=300,
    )
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs error {r.status_code}: {r.text[:500]}")
    data = r.json()
    return base64.b64decode(data["audio_base64"]), data.get("alignment") or {}


def run(p: Project) -> None:
    if p.path("timeline.json").exists() and p.path("narration.mp3").exists():
        log("Voiceover already done.")
        return
    if not p.status.get("script_approved"):
        raise SystemExit(f"Script not approved yet. Run: python run.py approve-script {p.slug}")

    blocks = parse_script(p.path("script.md").read_text(encoding="utf-8"))
    paras = [b["text"] for b in blocks if b["kind"] == "para"]
    chunks = make_chunks(paras, config()["voice"]["chunk_chars"])
    chunk_dir = p.path("audio_chunks")
    chunk_dir.mkdir(exist_ok=True)
    total_chars = sum(len(x) for x in paras)
    log(f"Voiceover: {len(paras)} paragraphs, {total_chars:,} characters, {len(chunks)} requests")

    para_times: list[dict] = [{} for _ in paras]
    offset = 0.0
    files = []
    for ci, idxs in enumerate(chunks):
        mp3 = chunk_dir / f"{ci:03d}.mp3"
        align_file = chunk_dir / f"{ci:03d}.json"
        text = "\n\n".join(paras[i] for i in idxs)
        if not mp3.exists():  # resume-safe: never pay twice for a chunk
            prev_text = " ".join(paras[i] for i in chunks[ci - 1]) if ci else ""
            next_text = " ".join(paras[i] for i in chunks[ci + 1]) if ci + 1 < len(chunks) else ""
            audio, alignment = tts_chunk(text, prev_text, next_text)
            mp3.write_bytes(audio)
            write_json(align_file, alignment)
            log(f"  chunk {ci + 1}/{len(chunks)} done")
        alignment = read_json(align_file, {})
        dur = media_duration(mp3)

        # Map each paragraph to its start/end time using character timings.
        starts = alignment.get("character_start_times_seconds") or []
        ends = alignment.get("character_end_times_seconds") or []
        pos = 0
        for i in idxs:
            a, b = pos, pos + len(paras[i]) - 1
            if starts and b < len(starts):
                para_times[i] = {"start": offset + starts[a], "end": offset + ends[b]}
            else:  # no timings returned: estimate by share of characters
                share = len(paras[i]) / max(len(text), 1)
                st = offset + dur * (pos / max(len(text), 1))
                para_times[i] = {"start": st, "end": st + dur * share}
            pos += len(paras[i]) + 2
        offset += dur
        files.append(mp3)

    lst = chunk_dir / "list.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(p.path("narration.mp3"))])

    # Build the timeline: paragraphs with times, chapters attached to the next paragraph.
    timeline, pi, pending_chapter = [], 0, None
    for b in blocks:
        if b["kind"] == "chapter":
            pending_chapter = b["text"]
            continue
        timeline.append({"index": pi, "text": b["text"], **para_times[pi], "chapter": pending_chapter})
        pending_chapter = None
        pi += 1
    # Close gaps so pictures never go black between paragraphs.
    for a, b in zip(timeline, timeline[1:]):
        a["end"] = b["start"]
    timeline[-1]["end"] = offset
    write_json(p.path("timeline.json"), {"duration": offset, "paragraphs": timeline})

    # ElevenLabs bills by credits in your plan, not dollars - log characters used.
    record_cost("elevenlabs", "voiceover", 0.0, f"{total_chars} characters (plan credits)")
    log(f"Voiceover done: {offset / 60:.1f} minutes")
