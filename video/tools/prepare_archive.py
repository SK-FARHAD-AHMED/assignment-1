#!/usr/bin/env python3
"""Convert downloaded archive clips to H.264 and write src/archive.json for the composition.

    python3 prepare_archive.py VIDEO_DIR
"""
import json, os, re, subprocess, sys

# Short on-screen credit per source, by Commons file-title pattern.
SOURCES = [
    (r"\b(TR|D|BU|HU|A|H|EA)\s?\d{3,6}\b", "Imperial War Museums"),
    (r"NARA|Photograph of President|Truman", "U.S. National Archives"),
    (r"SFP 186", "Schweizer Filmwochenschau"),
    (r"Trinity", "U.S. Department of Energy"),
    (r"Berlin airlift", "U.S. Air Force"),
    (r"Warsaw Uprising", "Warsaw Uprising Museum archive"),
    (r"Yalta|Tehran|Potsdam|Corsairs|Katyn", "U.S. Government"),
    (r"Molotov", "German Federal Archives"),
]


def source(title):
    for pat, name in SOURCES:
        if re.search(pat, title):
            return name
    return "Wikimedia Commons"


def main():
    video_dir = sys.argv[1]
    adir = os.path.join(video_dir, "public", "archive")
    credits = json.load(open(os.path.join(adir, "credits.json")))
    out = {}
    for key, c in credits.items():
        path = os.path.join(adir, c["file"])
        if not os.path.exists(path):
            continue
        entry = {"credit": source(c["title"])}
        if c["file"].endswith(".webm"):
            mp4 = os.path.join(adir, key + ".mp4")
            if not os.path.exists(mp4):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-an", "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                                "-vf", "scale=-2:1080,fps=24", "-pix_fmt", "yuv420p", mp4], check=True)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                       capture_output=True, text=True, check=True).stdout)
            entry.update(file=f"archive/{key}.mp4", kind="video", seconds=round(dur, 2))
        else:
            entry.update(file=f"archive/{c['file']}", kind="photo")
        out[key] = entry
        print(f"{key:14} {entry['kind']:5} {entry.get('seconds', ''):>7}  {entry['credit']}")
    json.dump(out, open(os.path.join(video_dir, "src", "archive.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
