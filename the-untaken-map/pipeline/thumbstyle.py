"""The channel's ONE thumbnail look, used for every video (so the channel looks consistent).

Formula (learned from the top map-history channels, re-made as our own):
  - illustrated 3D relief map: parchment-gold land with tiny trees/mountains, dark navy textured sea
  - the place the story is about glows crimson with a bright outline, plus one red curved arrow
  - 2-5 small serif place labels on the map
  - right side: black-and-white chest-up portrait of the key leader in front of a big grungy red circle
  - dark grunge torn-paper edges, high contrast
  - bottom-left: two lines of huge condensed capitals on dark-red banners
    (line 1 white, line 2 white / yellow / red) - added here, not by the AI, so it is always sharp
"""
from __future__ import annotations

import os
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .common import ROOT

W, H = 1280, 720
FONT = ROOT / "skills" / "cinematic-documentary" / "assets" / "fonts" / "Oswald.ttf"
BANNER = (150, 14, 20)
LINE2_COLORS = {"white": (255, 255, 255), "yellow": (255, 224, 64), "red": (232, 30, 36)}

# The master prompt. {fields} are filled per video. Under 600 characters once filled.
MASTER = ("Epic illustrated 3D relief map of {region}: parchment-gold land with tiny trees and "
          "mountains, dark navy sea. {highlight} glows fiery crimson with a bright outline; one bold "
          "red curved arrow {arrow}. Only these small serif map labels: {labels}. Right side: large "
          "black-and-white close-up portrait of {leader}, intense expression, before a grungy red "
          "circle. Dark grunge torn-paper edges, high contrast. Bottom-left third empty. No text, "
          "letters or numbers anywhere except the map labels.")

SPEC_SCHEMA = {
    "type": "object",
    "properties": {
        "region": {"type": "string"},
        "highlight": {"type": "string"},
        "arrow": {"type": "string"},
        "labels": {"type": "array", "items": {"type": "string"}},
        "leader": {"type": "string"},
        "text_options": {"type": "array", "items": {
            "type": "object",
            "properties": {"line1": {"type": "string"}, "line2": {"type": "string"},
                           "line2_color": {"type": "string", "enum": ["white", "yellow", "red"]}},
            "required": ["line1", "line2", "line2_color"], "additionalProperties": False}},
    },
    "required": ["region", "highlight", "arrow", "labels", "leader", "text_options"],
    "additionalProperties": False,
}

SPEC_RULES = """Plan the thumbnail in the channel's fixed style.
- region: the map area to show, e.g. "Cuba and the Caribbean".
- highlight: the one place the story is about, e.g. "the Guantanamo Bay area of eastern Cuba".
- arrow: where the red arrow points, e.g. "from Florida toward Guantanamo".
- labels: 2-5 place names in CAPITALS to print on the map (short).
- leader: the one historical leader most tied to the story, by full name and era,
  e.g. "Fidel Castro in the 1960s". Must be a face most viewers recognise instantly (Mao, Stalin,
  Churchill, Truman, Hitler, Napoleon, Castro...), with famous public photos.
- text_options: 3 options, SHORT like our best thumbnails ("HE STOPPED", "HE NEVER CAME",
  "NEVER TAKEN", "WHY NOT GREENLAND?"). 2-4 words in total, max 12 characters per line; line1 may
  be "" when the whole text fits on one line. It must add mystery to the title, never repeat it.
  Option 1: a 2-word punch about the leader (HE STOPPED, HE BLINKED, HE REFUSED). Option 2: the
  place + a twist (NEVER TAKEN, SO CLOSE). Option 3: a short question (WHY NOT CUBA?).
  line2_color: yellow or red for the surprising word, else white."""


def prompt(spec: dict) -> str:
    text = MASTER.format(region=spec["region"], highlight=spec["highlight"], arrow=spec["arrow"],
                         labels=", ".join(spec["labels"][:5]), leader=spec["leader"])
    return text[:600]


def variant(desc: str) -> str:
    """Second artwork: same style, closer zoom on the glowing place, leader turned the other way."""
    return desc.replace("Epic illustrated 3D relief map", "Close-up, low-angle epic illustrated 3D relief map", 1)[:600]


def full_prompt(spec: dict, opt: dict) -> str:
    """The same look for other image apps (ChatGPT, Gemini, Midjourney), with the text included."""
    return (prompt(spec).split(" Bottom-left third empty.")[0]
            + f' YouTube thumbnail 16:9 1280x720. Bottom-left: two lines of huge bold condensed '
              f'white capitals on dark red banner boxes: "{opt["line1"].upper()}" and '
              f'"{opt["line2"].upper()}" (second line {opt["line2_color"]}). No other text.')


def _font(size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


def add_text(art: Image.Image, line1: str, line2: str, color2: str = "white",
             width: float = 0.62) -> Image.Image:
    """Two-line headline on dark-red banners, bottom-left - identical on every thumbnail."""
    img = art.convert("RGB").resize((W, H))
    # darken the bottom-left a little so the banners pop
    shade = Image.new("L", (W, H))
    sd = ImageDraw.Draw(shade)
    for y in range(H):
        sd.line([(0, y), (W, y)], fill=int(150 * max(0, (y - H * 0.45) / (H * 0.55))))
    img.paste((0, 0, 0), mask=shade.filter(ImageFilter.GaussianBlur(30)))

    lines = [re.sub(r"\s+", " ", line1.upper().strip()), re.sub(r"\s+", " ", line2.upper().strip())]
    lines = [x for x in lines if x]
    max_w = int(W * width)
    size = 150
    while size > 60:
        f = _font(size)
        if all(f.getbbox(t)[2] <= max_w for t in lines):
            break
        size -= 4
    f = _font(size)
    pad_x, pad_y, gap = int(size * 0.14), int(size * 0.02), int(size * 0.06)
    heights = [f.getbbox(t)[3] - f.getbbox(t)[1] for t in lines]
    y = H - 34 - sum(h + 2 * pad_y for h in heights) - gap * (len(lines) - 1)
    block_w = max(f.getbbox(t)[2] - f.getbbox(t)[0] for t in lines) + 2 * pad_x + 30 + 40
    top_y = y - 24
    back = Image.new("L", (W, H), 0)
    ImageDraw.Draw(back).rectangle([0, top_y, block_w, H], fill=235)
    img.paste((8, 6, 6), mask=back.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    for i, t in enumerate(lines):
        x0, top, x1, bottom = f.getbbox(t)
        bw, bh = x1 - x0 + 2 * pad_x, heights[i] + 2 * pad_y
        bx = 30
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rectangle([bx + 8, y + 8, bx + bw + 8, y + bh + 8], fill=(0, 0, 0, 170))
        img.paste(shadow, (0, 0), shadow.filter(ImageFilter.GaussianBlur(6)))
        d.rectangle([bx, y, bx + bw, y + bh], fill=BANNER)
        last = i == len(lines) - 1 and (len(lines) > 1 or not line1.strip())
        col = LINE2_COLORS.get(color2, (255, 255, 255)) if last else (255, 255, 255)
        d.text((bx + pad_x - x0, y + pad_y - top), t, font=f, fill=col,
               stroke_width=max(3, size // 30), stroke_fill=(0, 0, 0))
        y += bh + gap
    return img


if __name__ == "__main__":   # quick look: python -m pipeline.thumbstyle art.jpg out.jpg "WHY GITMO" "STAYED AMERICAN" yellow
    import sys
    add_text(Image.open(sys.argv[1]), sys.argv[3], sys.argv[4],
             sys.argv[5] if len(sys.argv) > 5 else "white").save(sys.argv[2], quality=92)
    print("saved", os.path.abspath(sys.argv[2]))
