#!/usr/bin/env python3
"""Generate the narration for the Operation Unthinkable video with Kokoro TTS.

Splits the script into beats (one per [ON SCREEN: ...] note), fixes pronunciation,
writes public/vo/NN.wav per beat and src/beats.json with each beat's duration.

    python make_voiceover.py SCRIPT.md MODEL.onnx VOICES.bin VIDEO_DIR [--voice bm_george] [--speed 0.92]
"""
import json, os, re, sys

import soundfile as sf
from kokoro_onnx import Kokoro

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

# Names the phonemizer gets wrong, respelled for the voice only (on-screen text keeps the real spelling).
RESPELL = {"Trieste": "Tree-esta", "Neisse": "Nysuh"}

HOLD_SECONDS = 3.0  # beats with no narration (title cards, silent holds)


def two_digits(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])


def year_words(m):
    y = int(m.group(0))
    hi, lo = divmod(y, 100)
    if lo == 0:
        return two_digits(hi) + " hundred"
    if lo < 10:
        return two_digits(hi) + " oh " + ONES[lo]
    return two_digits(hi) + " " + two_digits(lo)


def speakable(text):
    text = re.sub(r"\b1[0-9]{3}\b", year_words, text)
    for k, v in RESPELL.items():
        text = text.replace(k, v)
    return text


def parse_beats(path):
    beats, cur, section = [], None, ""
    for line in open(path, encoding="utf-8").read().splitlines():
        s = line.strip()
        if not s or s == "---" or s.startswith("Long version") or s.startswith("# "):
            continue
        if s.startswith("## "):
            section = s[3:]
            continue
        if s.startswith("[ON SCREEN"):
            cur = {"section": section, "note": s[len("[ON SCREEN:"):].rstrip("]").strip(), "text": []}
            beats.append(cur)
        else:
            if cur is None:
                cur = {"section": section, "note": "", "text": []}
                beats.append(cur)
            cur["text"].append(s)
    return beats


def main():
    a = sys.argv[1:]
    script, model, voices, video_dir = a[:4]
    voice = a[a.index("--voice") + 1] if "--voice" in a else "bm_george"
    speed = float(a[a.index("--speed") + 1]) if "--speed" in a else 0.92

    k = Kokoro(model, voices)
    out_dir = os.path.join(video_dir, "public", "vo")
    os.makedirs(out_dir, exist_ok=True)
    beats = parse_beats(script)
    meta = []
    for i, b in enumerate(beats):
        text = " ".join(b["text"])
        entry = {"id": i, "section": b["section"], "note": b["note"], "text": text}
        if text:
            audio, sr = k.create(speakable(text), voice=voice, speed=speed, lang="en-gb")
            name = f"{i:03d}.wav"
            sf.write(os.path.join(out_dir, name), audio, sr)
            entry.update(audio=f"vo/{name}", seconds=round(len(audio) / sr, 3))
        else:
            entry.update(audio=None, seconds=HOLD_SECONDS)
        meta.append(entry)
        print(f"{i:3d} {entry['seconds']:7.2f}s  {b['section'][:40]}", flush=True)
    with open(os.path.join(video_dir, "src", "beats.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    print(f"total {sum(m['seconds'] for m in meta) / 60:.1f} min")


if __name__ == "__main__":
    main()
