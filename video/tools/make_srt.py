#!/usr/bin/env python3
"""Write subtitles (.srt) and YouTube chapters from src/beats.json, using the same timing as Documentary.tsx.

    python3 make_srt.py VIDEO_DIR OUT_DIR
"""
import json, math, os, re, sys

FPS, LEAD, TAIL = 24, 0.3, 0.45
MAX_CHARS = 84

# Script section -> chapter title (from scripts/untaken-map-operation-unthinkable-package.md)
CHAPTERS = {
    "COLD OPEN": "The file Britain buried",
    "PART ONE: AN ALLIANCE OF NECESSITY": "Why Churchill never trusted Stalin",
    "PART TWO: THE POLISH QUESTION": "Poland: the question nobody solved",
    "PART THREE: MAY 1945": "May 1945: the iron curtain",
    "PART FOUR: THE ORDER": "Churchill gives the order",
    "PART FIVE: THE PLAN": "The plan: attack on 1 July",
    "PART SIX: THE ARITHMETIC": "The arithmetic of a new war",
    'PART SEVEN: "FANTASTIC"': "\"Fantastic\": Brooke's verdict",
    "PART EIGHT: THE AMERICAN PROBLEM": "America's war with Japan",
    "PART NINE: UNTHINKABLE IN REVERSE": "Unthinkable in reverse",
    "PART TEN: THE BALLOT BOX AND THE BOMB": "The ballot box and the bomb",
    "PART ELEVEN: THE UNTAKEN MAP": "What if it had happened?",
    "PART TWELVE: THE COLD WAR THAT FOLLOWED": "The Cold War that followed",
    "THE PAYOFF": "Why it never happened",
}


def ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def chunks(text):
    out = []
    for sent in re.split(r"(?<=[.?!])\s+", text):
        words, cur = sent.split(), ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > MAX_CHARS:
                out.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        if cur:
            out.append(cur)
    return out


def main():
    video_dir, out_dir = sys.argv[1:3]
    beats = json.load(open(os.path.join(video_dir, "src", "beats.json"), encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    t, n, srt, chapters, seen = 0.0, 0, [], [], set()
    for b in beats:
        frames = math.ceil((b["seconds"] + (LEAD + TAIL if b["audio"] else 0)) * FPS)
        if b["section"] in CHAPTERS and b["section"] not in seen and b["section"] != "THE TURN":
            seen.add(b["section"])
            chapters.append((t, CHAPTERS[b["section"]]))
        if b["audio"]:
            parts = chunks(b["text"])
            total = sum(len(p) for p in parts)
            start = t + LEAD
            for p in parts:
                dur = b["seconds"] * len(p) / total
                n += 1
                srt.append(f"{n}\n{ts(start)} --> {ts(start + dur)}\n{p}\n")
                start += dur
        t += frames / FPS
    open(os.path.join(out_dir, "operation-unthinkable.srt"), "w", encoding="utf-8").write("\n".join(srt))
    lines = []
    for sec, title in chapters:
        m, s = divmod(int(sec), 60)
        lines.append(f"{m:02d}:{s:02d} {title}")
    open(os.path.join(out_dir, "chapters.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"runtime {int(t // 60)}:{int(t % 60):02d}, {n} subtitle lines")


if __name__ == "__main__":
    main()
