"""STAGE 7 - Title, description, chapters, tags and thumbnails.

Outputs: metadata.json, thumbnail_1.jpg ... thumbnail_3.jpg
(Upload the 3 thumbnails to YouTube Studio's "Test & Compare" - YouTube picks the winner.)
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageEnhance

from .common import Project, config, fmt_timestamp, log, read_json, run_ffmpeg, write_json
from .llm import ask
from .prompts import channel_brief
from .visuals import commons_search, download, font, wrap

META_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "alt_titles": {"type": "array", "items": {"type": "string"}},
        "description_intro": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "thumbnail_texts": {"type": "array", "items": {"type": "string"}},
        "thumbnail_image_queries": {"type": "array", "items": {"type": "string"}},
        "pinned_comment": {"type": "string"},
    },
    "required": ["title", "alt_titles", "description_intro", "tags", "thumbnail_texts",
                 "thumbnail_image_queries", "pinned_comment"],
    "additionalProperties": False,
}


def chapters(p: Project) -> list[tuple[float, str]]:
    tl = read_json(p.path("timeline.json"))["paragraphs"]
    out = [(0.0, "Introduction")]
    for para in tl:
        if para.get("chapter") and para["start"] - out[-1][0] >= 15:
            out.append((para["start"], para["chapter"]))
    return out if len(out) >= 3 else []  # YouTube needs at least 3 chapters


def make_metadata(p: Project) -> dict:
    out = p.path("metadata.json")
    if out.exists():
        return read_json(out)
    script = p.path("script.md").read_text(encoding="utf-8")
    fc = p.path("factcheck.md").read_text(encoding="utf-8") if p.path("factcheck.md").exists() else ""
    meta = ask(
        f"""{channel_brief()}

Write YouTube packaging for this documentary.
- title: under 70 characters, curiosity-driven, honest, the main title idea was "{p.topic['title']}".
- alt_titles: 3 other strong options.
- description_intro: 2 short paragraphs (what the video answers + why it matters). No hashtags spam.
- tags: 15 search phrases people actually type.
- thumbnail_texts: 3 options, each 2-4 BIG words (not repeating the title), e.g. "NEVER TAKEN", "HE BLINKED".
- thumbnail_image_queries: 3 Wikimedia Commons searches for a dramatic main image (a face or a map).
- pinned_comment: a question that invites viewers to argue/share their view (1-2 sentences).

SCRIPT:
{script[:12000]}

FACT-CHECK NOTES (for sources):
{fc[-4000:]}""",
        effort=config()["claude"]["effort_light"],
        json_schema=META_SCHEMA,
        max_tokens=8000,
        label="metadata",
    )

    lines = [meta["description_intro"].strip(), ""]
    ch = chapters(p)
    if ch:
        lines += ["CHAPTERS"] + [f"{fmt_timestamp(t)} {name}" for t, name in ch] + [""]
    sources = fc.split("## Verified highlights")[-1].strip() if "## Verified highlights" in fc else ""
    if sources:
        lines += ["SOURCES", sources, ""]
    credits = read_json(p.path("credits.json"), {})
    if credits:
        lines += ["IMAGE CREDITS (Wikimedia Commons)"]
        lines += [f"- {c['artist'] or 'Unknown'} - {c['license']} - {c['page']}" for c in credits.values()]
        lines += [""]
    if config()["engine"] == "gomotion":
        lines += ["Footage and music via GoMotion. Narration voice is AI-generated."]
    else:
        lines += ["Narration voice is AI-generated."]
    lines += ["Script researched and fact-checked by the channel."]
    meta["description"] = "\n".join(lines)[:4900]  # YouTube limit is 5000
    meta["tags"] = _fit_tags(meta["tags"])
    write_json(out, meta)
    return meta


def _fit_tags(tags: list[str]) -> list[str]:
    out, size = [], 0
    for t in tags:
        if size + len(t) + 1 > 480:  # YouTube tag limit is 500 characters total
            break
        out.append(t)
        size += len(t) + 1
    return out


def make_thumbnails(p: Project, meta: dict) -> None:
    if p.path("thumbnail_1.jpg").exists():
        return
    cfg = config()["thumbnail"]
    base = None
    for q in meta["thumbnail_image_queries"]:
        for c in commons_search(q, limit=5):
            base = download(c["url"])
            if base:
                break
        if base:
            break
    if base is None:  # fall back to a frame from the video itself
        shots = read_json(p.path("shots.json"), [])
        real = [s for s in shots if "_card" not in s["image"] and "_map" not in s["image"]]
        if real:
            base = Image.open(p.dir / real[0]["image"])
        else:
            frame = p.path("thumb_source.jpg")
            run_ffmpeg(["-ss", "60", "-i", str(p.path("video.mp4")), "-frames:v", "1", str(frame)])
            base = Image.open(frame)

    W, H = 1280, 720
    base = base.convert("RGB")
    scale = max(W / base.width, H / base.height)
    base = base.resize((int(base.width * scale) + 1, int(base.height * scale) + 1))
    left, top = (base.width - W) // 2, (base.height - H) // 2
    base = base.crop((left, top, left + W, top + H))
    base = ImageEnhance.Contrast(base).enhance(1.25)
    base = ImageEnhance.Color(base).enhance(0.8)

    for n, text in enumerate(meta["thumbnail_texts"][:3], 1):
        img = base.copy()
        shade = Image.new("L", (W, H))
        sd = ImageDraw.Draw(shade)
        for x in range(W):  # dark gradient on the left for readable text
            sd.line([(x, 0), (x, H)], fill=int(220 * max(0, 1 - x / (W * 0.75))))
        img.paste((0, 0, 0), mask=shade)
        d = ImageDraw.Draw(img)
        fnt = font(118)
        lines = wrap(d, text.upper(), fnt, int(W * 0.55))[:3]
        y = (H - len(lines) * 128) // 2
        d.rectangle([48, y - 30, 62, y + len(lines) * 128 - 10], fill=cfg["accent_color"])
        for i, line in enumerate(lines):
            color = cfg["accent_color"] if i == len(lines) - 1 else cfg["text_color"]
            d.text((88, y + i * 128), line, font=fnt, fill=color, stroke_width=5, stroke_fill="#000000")
        d.rectangle([0, 0, W - 1, H - 1], outline=cfg["accent_color"], width=8)
        img.save(p.path(f"thumbnail_{n}.jpg"), quality=90)
    log("Thumbnails: thumbnail_1.jpg .. thumbnail_3.jpg")


def run(p: Project) -> None:
    meta = make_metadata(p)
    make_thumbnails(p, meta)
    p.set_status(produced=True)
    log(f"Packaging done. Title: {meta['title']}")
