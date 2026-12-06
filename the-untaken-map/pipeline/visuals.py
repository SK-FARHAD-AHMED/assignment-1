"""STAGE 5 - Pictures for every moment of the narration.

1. Claude reads the timed script and plans a visual for each paragraph.
2. Real historical images are pulled from Wikimedia Commons (public domain /
   Creative Commons only) and credited automatically.
3. Where no good image exists, a styled "map card" or "text card" is drawn.
   (Animated maps are the next upgrade - see README "Roadmap".)

Outputs: shots.json, frames/*.jpg, credits.json
"""
from __future__ import annotations

import html
import math
import re
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .common import Project, config, log, read_json, write_json
from .llm import ask

COMMONS = "https://commons.wikimedia.org/w/api.php"
# Wikimedia asks automated tools to identify themselves.
HEADERS = {"User-Agent": "TheUntakenMapPipeline/0.1 (personal documentary project)"}
FREE_LICENSES = ("public domain", "pd", "cc0", "cc by", "cc-by")
FRAME_W, FRAME_H = 2880, 1620  # 1.5x of 1080p so slow zooms stay sharp

SHOT_SCHEMA = {
    "type": "object",
    "properties": {
        "shots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "visual": {"type": "string", "enum": ["archival", "map", "text_card"]},
                    "queries": {"type": "array", "items": {"type": "string"}},
                    "card_text": {"type": "string"},
                },
                "required": ["index", "visual", "queries", "card_text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["shots"],
    "additionalProperties": False,
}


# ---------------- fonts ----------------

FONT_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/impact.ttf",
    "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]


def font(size: int) -> ImageFont.FreeTypeFont:
    custom = config()["thumbnail"].get("font_path")
    for path in ([custom] if custom else []) + FONT_CANDIDATES:
        if path and Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------- drawn cards ----------------

def draw_card(text: str, out: Path, kind: str = "text_card") -> Path:
    """Dark old-map style card with a graticule grid; gold text."""
    gold = config()["thumbnail"]["accent_color"]
    img = Image.new("RGB", (FRAME_W, FRAME_H), "#0f1a24")
    d = ImageDraw.Draw(img)
    for y in range(FRAME_H):  # vertical gradient
        c = int(15 + 18 * y / FRAME_H)
        d.line([(0, y), (FRAME_W, y)], fill=(c, c + 10, c + 22))
    step = 180
    for x in range(0, FRAME_W, step):  # map grid
        d.line([(x, 0), (x, FRAME_H)], fill=(40, 58, 72), width=2)
    for y in range(0, FRAME_H, step):
        d.line([(0, y), (FRAME_W, y)], fill=(40, 58, 72), width=2)
    if kind == "map":
        cx, cy = FRAME_W // 2, FRAME_H // 2
        for r in (90, 180, 280):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=4)
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=gold)
    fnt = font(130 if kind == "map" else 110)
    lines = wrap(d, text, fnt, int(FRAME_W * 0.75))[:4]
    lh = int(fnt.size * 1.25)
    y0 = (FRAME_H - lh * len(lines)) // 2 + (360 if kind == "map" else 0)
    for i, line in enumerate(lines):
        w = d.textlength(line, font=fnt)
        d.text(((FRAME_W - w) / 2, y0 + i * lh), line, font=fnt, fill=gold,
               stroke_width=3, stroke_fill="#000000")
    img.save(out, quality=92)
    return out


def fit_frame(src: Image.Image, out: Path) -> Path:
    """Fit any image into 16:9 with a blurred copy behind it (no cut-off heads)."""
    src = src.convert("RGB")
    bg = src.copy()
    scale = max(FRAME_W / bg.width, FRAME_H / bg.height)
    bg = bg.resize((int(bg.width * scale) + 1, int(bg.height * scale) + 1))
    left, top = (bg.width - FRAME_W) // 2, (bg.height - FRAME_H) // 2
    bg = bg.crop((left, top, left + FRAME_W, top + FRAME_H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    scale = min(FRAME_W / src.width, FRAME_H / src.height)
    fg = src.resize((int(src.width * scale), int(src.height * scale)), Image.LANCZOS)
    bg.paste(fg, ((FRAME_W - fg.width) // 2, (FRAME_H - fg.height) // 2))
    bg.save(out, quality=92)
    return out


# ---------------- Wikimedia Commons ----------------

def _clean(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons_search(query: str, limit: int = 8) -> list[dict]:
    try:
        r = requests.get(COMMONS, headers=HEADERS, timeout=30, params={
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
            "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 2400,
        })
        r.raise_for_status()
    except requests.RequestException as e:
        log(f"  Commons search failed for '{query}': {e}")
        return []
    results = []
    for page in (r.json().get("query", {}).get("pages", {}) or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = _clean(meta.get("LicenseShortName", {}).get("value", "")).lower()
        if not any(lic.startswith(f) for f in FREE_LICENSES):
            continue
        if info.get("width", 0) < 700:
            continue
        results.append({
            "title": page["title"],
            "url": info.get("thumburl") or info.get("url"),
            "page": info.get("descriptionurl"),
            "license": _clean(meta.get("LicenseShortName", {}).get("value", "")),
            "artist": _clean(meta.get("Artist", {}).get("value", ""))[:120],
        })
    return results


def download(url: str) -> Image.Image | None:
    try:
        r = requests.get(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        return Image.open(BytesIO(r.content))
    except Exception as e:  # bad file, network error, unsupported format
        log(f"  download failed: {e}")
        return None


# ---------------- main ----------------

def plan_shots(p: Project, paras: list[dict]) -> list[dict]:
    plan_file = p.path("shot_plan.json")
    if plan_file.exists():
        return read_json(plan_file)
    log("Planning visuals...")
    listing = "\n".join(f"[{x['index']}] ({x['end'] - x['start']:.0f}s) {x['text']}" for x in paras)
    plan = ask(
        f"""You are the picture editor for a history documentary about "{p.topic['title']}".
For EVERY numbered paragraph below, choose one visual:
- "archival": a real historical photo, painting, document or period map. Give 3 short
  English search queries for Wikimedia Commons, most specific first
  (e.g. "Guantanamo Bay naval base 1960s", "Fidel Castro 1959", "Cuba map 1960").
- "map": the paragraph is mainly about geography/borders/movement. Give queries for a
  historical map on Commons AND a 2-5 word card_text naming the place (e.g. "Oriente Province, Cuba").
- "text_card": a key date, number or quote that works best as text. card_text = max 8 words.
Every item needs queries (can be empty for text_card) and card_text (can be empty for archival).
Vary visuals; avoid more than 3 text cards in a row.

PARAGRAPHS:
{listing}""",
        effort=config()["claude"]["effort_light"],
        json_schema=SHOT_SCHEMA,
        max_tokens=48000,
        label="shot plan",
    )["shots"]
    write_json(plan_file, plan)
    return plan


def run(p: Project) -> None:
    if p.path("shots.json").exists():
        log("Visuals already done.")
        return
    tl = read_json(p.path("timeline.json"))
    paras = tl["paragraphs"]
    plan = {s["index"]: s for s in plan_shots(p, paras)}
    frames = p.path("frames")
    frames.mkdir(exist_ok=True)
    max_shot = config()["video"]["max_shot_seconds"]

    cache: dict[str, list[dict]] = {}
    used: set[str] = set()
    credits: dict[str, dict] = {}
    shots = []

    for para in paras:
        i = para["index"]
        sp = plan.get(i, {"visual": "text_card", "queries": [], "card_text": ""})
        dur = max(para["end"] - para["start"], 0.5)
        n = max(1, math.ceil(dur / max_shot))
        images: list[Path] = []
        is_map = sp["visual"] == "map" and bool(sp["card_text"])
        if is_map:  # the map card opens the paragraph; real images fill the rest
            images.append(draw_card(sp["card_text"], frames / f"{i:04d}_map.jpg", "map"))
        need = n - len(images)

        if sp["visual"] in ("archival", "map") and need > 0:
            candidates = []
            for q in sp["queries"]:
                if q not in cache:
                    cache[q] = commons_search(q)
                candidates += [c for c in cache[q] if c["title"] not in used]
                if len(candidates) >= need:
                    break
            for c in candidates:
                if len(images) >= n:
                    break
                out = frames / f"{i:04d}_{len(images)}.jpg"
                if not out.exists():
                    img = download(c["url"])
                    if img is None:
                        continue
                    fit_frame(img, out)
                images.append(out)
                used.add(c["title"])
                credits[c["title"]] = {k: c[k] for k in ("artist", "license", "page")}

        if not images:
            text = sp["card_text"] or (para["chapter"] or p.topic["title"])
            images.append(draw_card(text, frames / f"{i:04d}_card.jpg"))

        seg = dur / n
        for k in range(n):
            shots.append({
                "start": para["start"] + k * seg,
                "duration": seg,
                "image": str(images[k % len(images)].relative_to(p.dir)),
                "paragraph": i,
            })

    write_json(p.path("shots.json"), shots)
    write_json(p.path("credits.json"), credits)
    real = sum(1 for s in shots if "_card" not in s["image"] and "_map" not in s["image"])
    log(f"Visuals: {len(shots)} shots ({real} real images, {len(shots) - real} drawn cards)")
