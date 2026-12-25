"""STAGE 7 - Title, description, chapters, tags and thumbnails.

Outputs: metadata.json, thumbnail_1.jpg ... thumbnail_3.jpg
(Upload the 3 thumbnails to YouTube Studio's "Test & Compare" - YouTube picks the winner.)
"""
from __future__ import annotations

import io
import re

import requests
from PIL import Image, ImageDraw, ImageEnhance

from .common import DATA, Project, config, fmt_timestamp, log, read_json, run_ffmpeg, write_json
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
        "thumbnail_subject": {"type": "string"},
        "thumbnail_prompt": {"type": "string"},
        "pinned_comment": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "alt_titles", "description_intro", "tags", "hashtags", "thumbnail_texts",
                 "thumbnail_image_queries", "thumbnail_subject", "thumbnail_prompt", "pinned_comment"],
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
- hashtags: 2 hashtags for this video's subject, CamelCase, no # sign, e.g. "GuantanamoBay", "CubanHistory".
- thumbnail_texts: 3 options, each 2-4 BIG words (not repeating the title), e.g. "NEVER TAKEN", "HE BLINKED".
- thumbnail_image_queries: 3 Wikimedia Commons searches for a dramatic main image (a face or a map).
- thumbnail_subject: one sentence - what the thumbnail shows (a dramatic map of the place,
  the flags or leaders involved, one strong symbol). Big, simple, readable on a phone.
- thumbnail_prompt: a complete prompt for an AI image app: "YouTube thumbnail, 16:9, 1280x720,
  cinematic history documentary style", the scene in detail, colors and lighting, high contrast,
  grunge texture, dark vignette, and a bold red banner with huge white text = thumbnail_texts[0].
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
    lines += credit_lines(p) + [""]
    lines += [about_line(), ""]
    tags = ["TheUntakenMap"] + [re.sub(r"[^A-Za-z0-9]", "", h) for h in meta.get("hashtags", [])][:2]
    lines += [" ".join("#" + t for t in tags if t)]
    meta["description"] = "\n".join(lines)[:4900]  # YouTube limit is 5000
    meta["tags"] = _fit_tags(meta["tags"])
    write_json(out, meta)
    return meta


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def credit_lines(p: Project) -> list[str]:
    """Credits like the big documentary channels: images, maps, footage, voice."""
    out = ["CREDITS"]
    seen, images = set(), []
    for c in read_json(p.path("credits.json"), {}).values():
        images.append(f"{_clean(c.get('artist')) or 'Unknown'} - {c['license']} - {c['page']}")
    for f in sorted(p.dir.glob("cinematic/scene*/credits.json")):
        if not (f.parent / "video_noaudio.mp4").exists():
            continue
        for c in read_json(f, []):
            if c.get("source") in seen:
                continue
            seen.add(c.get("source"))
            images.append(f"{_clean(c.get('artist'))[:80] or 'Unknown'} - {c.get('license') or 'see page'} - {c.get('source')}")
    if images:
        out += ["Archival images (Wikimedia Commons):"] + [f"- {x}" for x in images[:40]]
    if any(p.dir.glob("cinematic/scene*/video_noaudio.mp4")):
        out += ["Maps: Natural Earth (public domain)."]
    if config()["engine"] == "gomotion":
        out += ["Footage and animation via GoMotion. Narration voice is AI-generated."]
    else:
        out += ["Narration voice is AI-generated."]
    out += ["Script researched and fact-checked by the channel."]
    return out


def about_line() -> str:
    c = config()["channel"]
    line = (f"{c['name']} makes map-first documentaries about the wars, deals and borders that "
            f"almost happened. {c['tagline']}")
    handle = c.get("handle")
    if not handle:
        try:
            from .youtube import service
            items = service().channels().list(part="snippet", mine=True).execute().get("items", [])
            handle = items[0]["snippet"].get("customUrl", "") if items else ""
        except (Exception, SystemExit):
            handle = ""
    if handle:
        line += f"\nSubscribe: https://www.youtube.com/{handle if handle.startswith('@') else '@' + handle}"
    return line


def _fit_tags(tags: list[str]) -> list[str]:
    out, size = [], 0
    for t in tags:
        if size + len(t) + 1 > 480:  # YouTube tag limit is 500 characters total
            break
        out.append(t)
        size += len(t) + 1
    return out


def _reference_videos() -> list[str]:
    """IDs of the competitors' biggest hits - the AI copies the style of their thumbnails."""
    data = read_json(DATA / "competitors.json", {})
    vids = [v for c in data.get("channels", []) for v in c.get("videos", [])]
    return [v["id"] for v in sorted(vids, key=lambda v: -v.get("outlier", 0))[:3]]


def ai_thumbnail(p: Project, meta: dict, text: str, out_name: str) -> bool:
    """GoMotion AI thumbnail in the style of the competitors' top videos (free monthly quota first)."""
    from . import gomotion
    args = {"title": meta["title"], "text": text, "subject": meta.get("thumbnail_subject", ""),
            "external_id": f"untaken-map-{p.slug}-{out_name}"[:128]}
    refs = _reference_videos()
    if refs:
        args["reference_video_ids"] = refs
    else:
        args["reference_channel_url"] = config()["thumbnail"].get(
            "reference_channel", "https://www.youtube.com/@okeanoshistory")
        args["sort"] = "popular"
    try:
        job = gomotion.call("generate_thumbnail", args)
        for _ in range(12):  # up to ~10 minutes
            if job.get("status") in ("succeeded", "failed", "cancelled"):
                break
            job = gomotion.call("get_thumbnail", {"thumbnail_id": job["id"], "wait_s": 50})
        url = (job.get("result") or {}).get("url")
        if job.get("status") != "succeeded" or not url:
            log(f"  AI thumbnail failed: {job.get('error')}")
            return False
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        Image.open(io.BytesIO(r.content)).convert("RGB").resize((1280, 720)).save(p.path(out_name), quality=92)
        log(f"  AI thumbnail saved: {out_name}")
        return True
    except Exception as e:  # never let a thumbnail stop the video
        log(f"  AI thumbnail skipped ({type(e).__name__}: {e})"[:200])
        return False


def make_thumbnails(p: Project, meta: dict) -> None:
    cfg = config()["thumbnail"]
    if meta.get("thumbnail_prompt"):
        p.path("thumbnail_prompt.txt").write_text(meta["thumbnail_prompt"], encoding="utf-8")
    texts = meta["thumbnail_texts"][:3]
    if config()["engine"] == "gomotion" and cfg.get("ai", True):
        for n in (1, 2):  # two AI versions with different text; #3 is made locally
            if not p.path(f"thumbnail_{n}.jpg").exists() and n <= len(texts):
                ai_thumbnail(p, meta, texts[n - 1], f"thumbnail_{n}.jpg")
    todo = [n for n in range(1, len(texts) + 1) if not p.path(f"thumbnail_{n}.jpg").exists()]
    if not todo:
        return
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

    for n, text in enumerate(texts, 1):
        if n not in todo:
            continue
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
