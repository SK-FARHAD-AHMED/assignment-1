"""Word-level timestamps for a voiceover.
Usage: python3 transcribe.py voiceover.mp3 PROJECT/words.json [--lang en] [--model small]
Prints segment lines and writes [{"w": word, "s": start, "e": end}, ...].
"""
import json, sys, subprocess, argparse
import numpy as np
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("audio"); ap.add_argument("out")
ap.add_argument("--lang", default=None); ap.add_argument("--model", default="small")
a = ap.parse_args()
m = WhisperModel(a.model, device="cpu", compute_type="int8")
# decode with ffmpeg directly (avoids PyAV version issues)
pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                   capture_output=True, check=True).stdout, np.float32)
segs, info = m.transcribe(pcm, word_timestamps=True, language=a.lang)
words = []
for s in segs:
    print(f"[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}")
    for w in s.words:
        words.append({"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)})
json.dump(words, open(a.out, "w"), indent=0)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.audio],
                           capture_output=True, text=True).stdout or 0)
print(f"\n{len(words)} words, audio {dur:.2f}s, language {info.language}")
print(" ".join(f"{w['w']}@{w['s']}" for w in words))
