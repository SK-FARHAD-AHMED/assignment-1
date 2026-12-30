"""Cartoon Explainer by Pixel Lessons - starter drawing kit + demo render.
Usage: python3 kit.py out.mp4   (needs Pillow and ffmpeg)
"""
import random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont


_FONT_CACHE = {}
def FONT(name):
    """Find a font file by name: $PL_FONTS, a fonts/ folder next to this file or up to 4 levels above it, then the system font folders (Linux, macOS, Windows)."""
    import os, glob
    if name in _FONT_CACHE:
        return _FONT_CACHE[name]
    here = os.path.dirname(os.path.abspath(__file__))
    roots = [os.environ.get("PL_FONTS", "")] + [os.path.join(here, *([".."] * k), "fonts") for k in range(5)] + [
        "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.local/share/fonts"), os.path.expanduser("~/.fonts"),
        "/Library/Fonts", os.path.expanduser("~/Library/Fonts"), "/System/Library/Fonts",
        os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"), os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts")]
    for r in roots:
        if r and os.path.isdir(r):
            hit = glob.glob(os.path.join(r, "**", name), recursive=True)
            if hit:
                _FONT_CACHE[name] = hit[0]
                return hit[0]
    raise FileNotFoundError(f"Font {name} not found. Run the skill's setup, or set PL_FONTS to its fonts folder.")

W, H, FPS = 1920, 1080, 30
INK = (25, 25, 28)
PALETTE = dict(wall=(150, 160, 170), floor=(95, 100, 110), desk=(110, 80, 60),
               suit=(55, 65, 90), skin=(250, 250, 248), accent=(118, 185, 0))


def font(size):
    for p in [FONT("DejaVuSans-Oblique.ttf")]:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def wobble(pts, amt=1.2, seed=0):
    r = random.Random(seed)
    return [(x + r.uniform(-amt, amt), y + r.uniform(-amt, amt)) for x, y in pts]


def set_office(d):
    d.rectangle([0, 0, W, H * 0.68], fill=PALETTE["wall"])
    d.polygon([(0, H * 0.68), (W, H * 0.68), (W, H), (0, H)], fill=PALETTE["floor"])
    d.line([(0, H * 0.68), (W, H * 0.68)], fill=INK, width=4)
    d.rectangle([1150, 180, 1700, 520], fill=(60, 75, 70), outline=INK, width=4)  # board


def character(d, x, y, s=1.0, hair=(60, 45, 35), glasses=False, blink=False, mouth="flat"):
    # body
    d.polygon(wobble([(x - 70*s, y + 110*s), (x + 70*s, y + 110*s), (x + 80*s, y + 320*s), (x - 80*s, y + 320*s)]),
              fill=PALETTE["suit"], outline=INK, width=4)
    for lx in (-30, 30):
        d.line([(x + lx*s, y + 320*s), (x + lx*s, y + 480*s)], fill=INK, width=5)
    # head
    r = 95 * s
    d.ellipse([x - r, y - r, x + r, y + r], fill=PALETTE["skin"], outline=INK, width=4)
    d.chord([x - r, y - r - 8, x + r, y + r * 0.2], 180, 360, fill=hair, outline=INK, width=4)
    ey = y + 10*s
    for ex in (-32, 32):
        if blink:
            d.line([(x + ex*s - 10, ey), (x + ex*s + 10, ey)], fill=INK, width=4)
        else:
            d.ellipse([x + ex*s - 7, ey - 9, x + ex*s + 7, ey + 9], fill=INK)
        if glasses:
            d.ellipse([x + ex*s - 26, ey - 22, x + ex*s + 26, ey + 22], outline=INK, width=3)
    my = y + 50*s
    if mouth == "smile":
        d.arc([x - 22*s, my - 15*s, x + 22*s, my + 10*s], 20, 160, fill=INK, width=4)
    else:
        d.line([(x - 14*s, my), (x + 14*s, my)], fill=INK, width=4)


def bubble(d, x, y, text, reveal=1.0, size=44):
    shown = text[: int(len(text) * reveal)]
    f = font(size)
    w = d.textlength(text, font=f) + 60
    d.rounded_rectangle([x, y, x + w, y + size + 50], radius=22, fill="white", outline=INK, width=4)
    d.polygon([(x + 50, y + size + 48), (x + 30, y + size + 95), (x + 90, y + size + 48)], fill="white", outline=INK)
    d.line([(x + 52, y + size + 48), (x + 88, y + size + 48)], fill="white", width=6)
    d.text((x + 30, y + 22), shown, font=f, fill=INK)


def title_card(text):
    im = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(im)
    f = font(72)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, H / 2 - 40), text, font=f, fill="white")
    return im


def push_in(im, t, amount=0.04):
    z = 1 + amount * t
    cw, ch = int(W / z), int(H / z)
    l, tp = (W - cw) // 2, (H - ch) // 2
    return im.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.LANCZOS)


def demo(out):
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = FPS * 4
    for i in range(n):
        t = i / n
        im = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(im)
        set_office(d)
        character(d, 700, 420, glasses=True, blink=(i % 75) < 4, mouth="smile" if t > 0.6 else "flat")
        bubble(d, 820, 160, "Look at number two.", reveal=min(1, t * 2))
        p.stdin.write(push_in(im, t).tobytes())
    card = title_card("And it gets better.").tobytes()
    for _ in range(FPS * 2):
        p.stdin.write(card)
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    demo(sys.argv[1] if len(sys.argv) > 1 else "demo.mp4")
