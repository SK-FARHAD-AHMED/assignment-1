"""Generate cinematic music bed + SFX from shots.json, then mix with voiceover.
Usage: python3 sound.py PROJECT/shots.json voiceover.mp3 PROJECT/video_noaudio.mp4 PROJECT/final.mp4
Writes music.wav and sfx.wav next to shots.json. Optional keys in shots.json:
  "music": {"chords": [[sec, "Dm"], ...], "pulse": [[start, end], ...]}, "music_db": -13, "sfx_db": -13
Chords available: Dm, Bb, F, C, Gm, A.
"""
import os
import json, sys, subprocess, math
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
cfg = json.load(open(sys.argv[1])); DUR = cfg["duration"]
N = int(DUR * SR) + SR
rng = np.random.default_rng(1)
t_all = np.arange(N) / SR

def note(name):
    names = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
    n, o = name[:-1], int(name[-1])
    return 440 * 2 ** ((names[n] + 12 * (o + 1) - 69) / 12)

CHORDS = {"Dm": ["D2", "A2", "D3", "F3", "A3"], "Bb": ["Bb1", "F2", "Bb2", "D3", "F3"], "F": ["F2", "C3", "F3", "A3", "C4"],
          "C": ["C2", "G2", "C3", "E3", "G3"], "Gm": ["G1", "D2", "G2", "Bb2", "D3"], "A": ["A1", "E2", "A2", "C#3", "E3"]}

def pad_tone(freq, n, t0):
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for det in (-0.004, 0.0, 0.0035):
        f = freq * (1 + det)
        for h in range(1, 9):
            if f * h > 4000: break
            out += (np.sin(2 * np.pi * f * h * t + rng.random() * 6.28) / h ** 1.6).astype(np.float32)
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * (t + t0) + freq)
    return out * lfo / 3

def music():
    prog = cfg.get("music", {}).get("chords") or [[0, "Dm"], [9.4, "Bb"], [15.4, "F"], [19.4, "C"], [22.9, "Dm"], [27.4, "Bb"],
                                                   [30.1, "F"], [32.85, "Dm"], [38.4, "Bb"], [42.6, "Gm"], [46.0, "Dm"]]
    out = np.zeros(N, np.float32)
    for i, (st, ch) in enumerate(prog):
        en = prog[i + 1][0] if i + 1 < len(prog) else DUR + 1
        a, b = int(max(0, st - 0.8) * SR), min(N, int((en + 1.2) * SR))
        n = b - a
        seg = sum(pad_tone(note(x), n, st) * (1.3 if j == 0 else 0.8) for j, x in enumerate(CHORDS[ch]))
        env = np.ones(n, np.float32)
        fi = int(1.6 * SR); fo = int(2.0 * SR)
        env[:fi] = np.linspace(0, 1, fi) ** 2
        env[-fo:] *= np.linspace(1, 0, fo) ** 2
        out[a:b] += seg * env
    sos = butter(2, 1800, "low", fs=SR, output="sos")
    out = sosfilt(sos, out).astype(np.float32)
    # shimmer
    sh = 0.05 * np.sin(2 * np.pi * note("A5") * t_all) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t_all))
    out += sh.astype(np.float32) * np.clip((t_all - 2) / 4, 0, 1)
    # heartbeat pulse during tension sections
    for a, b in cfg.get("music", {}).get("pulse", [[22.9, 27.2], [38.4, 47.5]]):
        tt = a
        while tt < b:
            i0 = int(tt * SR); n = int(0.35 * SR); tl = np.arange(n) / SR
            k = (np.sin(2 * np.pi * (55 - 20 * tl) * tl) * np.exp(-tl * 14)).astype(np.float32)
            out[i0:i0 + n] += 1.6 * k[: len(out[i0:i0 + n])]
            tt += 0.92
    return out / (np.abs(out).max() + 1e-6) * 0.8

def noise(n): return rng.normal(0, 1, n).astype(np.float32)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x).astype(np.float32)
def hp(x, f): return sosfilt(butter(2, f, "high", fs=SR, output="sos"), x).astype(np.float32)
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x).astype(np.float32)

sfx = np.zeros(N, np.float32)
def add(at, sig, gain=1.0):
    i = int(at * SR)
    if i < 0: sig = sig[-i:]; i = 0
    m = min(len(sig), N - i)
    if m > 0: sfx[i:i + m] += sig[:m] * gain

def whoosh(d=0.8):
    n = int(d * SR); tl = np.linspace(0, 1, n)
    env = np.sin(np.pi * tl) ** 2
    x = noise(n)
    lo = lp(x, 900) * (1 - tl) + hp(x, 1500) * tl * 0.6
    return lo * env * 0.6

def click():
    n = int(0.03 * SR); tl = np.arange(n) / SR
    return (hp(noise(n), 2500) * np.exp(-tl * 260) + 0.4 * np.sin(2 * np.pi * 1800 * tl) * np.exp(-tl * 400)) * 0.35

def thud():
    n = int(0.25 * SR); tl = np.arange(n) / SR
    return (np.sin(2 * np.pi * 95 * tl) * np.exp(-tl * 22) + lp(noise(n), 3000) * np.exp(-tl * 40) * 0.5) * 0.7

def boom(d=2.2):
    n = int(d * SR); tl = np.arange(n) / SR
    s = np.sin(2 * np.pi * (70 * np.exp(-tl * 1.2) + 30) * tl) * np.exp(-tl * 1.8)
    return (s + lp(noise(n), 400) * np.exp(-tl * 3) * 0.6) * 1.0

def riser(d=1.1):
    n = int(d * SR); tl = np.linspace(0, 1, n)
    return hp(noise(n), 3000) * tl ** 3 * 0.5 + np.sin(2 * np.pi * (200 + 800 * tl ** 2) * tl * d) * tl ** 3 * 0.15

def glitch(d=0.5):
    n = int(d * SR); out = np.zeros(n, np.float32)
    i = 0
    while i < n:
        L = int(rng.uniform(0.01, 0.05) * SR)
        if rng.random() < 0.6:
            f = rng.uniform(200, 2000); tl = np.arange(min(L, n - i)) / SR
            out[i:i + L] = np.sign(np.sin(2 * np.pi * f * tl)) * 0.25
        i += L + int(rng.uniform(0, 0.02) * SR)
    return hp(out, 300)

def crackle(d=1.2):
    n = int(d * SR); x = np.zeros(n, np.float32)
    idx = rng.integers(0, n, int(d * 300)); x[idx] = rng.uniform(-1, 1, len(idx))
    return hp(x, 1200) * 1.2 + hp(noise(n), 4000) * 0.05 * np.exp(-np.linspace(0, 3, n))

def zap():
    n = int(0.35 * SR); tl = np.arange(n) / SR
    return np.sin(2 * np.pi * (300 + 2600 * tl) * tl) * np.exp(-tl * 9) * 0.12

def typing(at, text, cps):
    last = -1
    for i, ch in enumerate(text):
        tt = at + i / cps
        if ch.strip() and tt - last > 0.055:
            add(tt + rng.uniform(-0.005, 0.005), click(), rng.uniform(0.7, 1.0)); last = tt

shots = cfg["shots"]
for i, s in enumerate(shots):
    if i > 0:
        tr = s.get("trans", "blur")
        add(s["start"] - 0.45, whoosh(), 0.8)
        if tr == "glitch": add(s["start"] - 0.2, glitch(), 0.7)
        if tr == "flash": add(s["start"] - 1.0, riser(1.0), 0.9)
    for p in s.get("photos", []):
        add(p["at"] + 0.08, whoosh(0.5), 0.35)
        add(p["at"] + 0.55, thud(), 0.6)
    for tg in s.get("tags", []):
        typing(tg["at"] + 0.08, tg["text"], 32)
    if s.get("year"): typing(s["year"]["at"], s["year"]["text"], 11)
    if s.get("date"): typing(s["date"]["at"] + 0.35, s["date"]["text"], 11)
    for lb in [p for p in s.get("photos", []) if p.get("label")]:
        typing(lb["at"] + 0.45, lb["label"], 30)
    if s.get("stamp"): add(s["stamp"]["at"], boom(1.2), 0.8)
    if s.get("headline"):
        add(s["headline"]["at"] - 1.0, riser(1.0), 0.8 if s["headline"].get("size", 128) > 160 else 0.4)
        add(s["headline"]["at"], boom(), 1.0 if s["headline"].get("size", 128) > 160 else 0.5)
    for a in s.get("arcs", []):
        for j, _ in enumerate(a["to"]): add(a["at"] + j * a.get("stagger", 0.25), zap(), 1.0)
    for fp in s.get("focus", []): add(fp["at"], zap(), 1.5)
    if s["type"] == "hero" and "spark" in s.get("img", ""):
        add(s["start"], crackle(s["end"] - s["start"]), 0.5)
    if s.get("frame"): add(s["frame"]["at"], glitch(0.25), 0.5)

# reverb on music + sfx
ir_n = int(2.4 * SR); ir = noise(ir_n) * np.exp(-np.linspace(0, 7, ir_n)); ir /= np.abs(ir).sum() ** 0.5 * 30
mus = music()
mus = mus * 0.8 + fftconvolve(mus, ir)[:N].astype(np.float32) * 0.5
sfx = sfx * 0.85 + fftconvolve(sfx, ir)[:N].astype(np.float32) * 0.25
# end fade
fo = cfg.get("fade_out", [DUR - 1.5, 1.5])
env = np.clip(1 - (t_all - fo[0]) / (fo[1] + 0.5), 0, 1)
mus *= env; sfx *= env

def wav(path, x):
    x = np.clip(x / max(1e-6, np.abs(x).max()) * 0.9, -1, 1)
    st = np.stack([x, x], 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path], input=st.astype(np.float32).tobytes(), check=True)

PD = os.path.dirname(os.path.abspath(sys.argv[1]))
MW, SW = os.path.join(PD, "music.wav"), os.path.join(PD, "sfx.wav")
wav(MW, mus[: int(DUR * SR)]); wav(SW, sfx[: int(DUR * SR)])
vo, vid, out = sys.argv[2], sys.argv[3], sys.argv[4]
mv = cfg.get("music_db", -13); sv = cfg.get("sfx_db", -13)
fc = (f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,apad,volume=1.0,asplit=2[vo][sc];"
      f"[2:a]volume={mv}dB[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=30:release=600[md];"
      f"[3:a]volume={sv}dB[s];[vo][md][s]amix=inputs=3:normalize=0:duration=first,"
      f"atrim=0:{DUR},loudnorm=I=-14:TP=-1.5:LRA=11[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", vo, "-i", MW, "-i", SW, "-filter_complex", fc,
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str(DUR), out], check=True)
print("wrote", out)
