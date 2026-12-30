"""STAGE 7 - Title, description, chapters, tags and thumbnails.

Outputs: metadata.json, thumbnail_1.jpg ... thumbnail_3.jpg
(Upload the 3 thumbnails to YouTube Studio's "Test & Compare" - YouTube picks the winner.)
"""
from __future__ import annotations

import io
import re

import requests
from PIL import Image, ImageEnhance

from .common import DATA, Project, config, fmt_timestamp, log, read_json, run_ffmpeg, write_json
from . import thumbstyle
from .llm import ask
from .prompts import channel_brief
from .visuals import commons_search, download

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
        meta = read_json(out)
        if "#TheUntakenMap" not in meta.get("description", "")[-300:]:   # older video: add hashtags
            fc = p.path("factcheck.md").read_text(encoding="utf-8") if p.path("factcheck.md").exists() else ""
            meta["description"] = build_description(p, meta, fc)
            write_json(out, meta)
        return meta
    script = p.path("script.md").read_text(encoding="utf-8")
    fc = p.path("factcheck.md").read_text(encoding="utf-8") if p.path("factcheck.md").exists() else ""
    meta = ask(
        f"""{channel_brief()}

Write YouTube packaging for this documentary.
- title: under 70 characters, curiosity-driven, honest, the main title idea was "{p.topic['title']}".
- alt_titles: 3 other strong options.
- description_intro: 2 short paragraphs (what the video answers + why it matters). No hashtags spam.
- tags: 15 search phrases people actually type.
- hashtags: 6 hashtags for this video's subject and niche, CamelCase, no # sign, most important first,
  e.g. "GuantanamoBay", "CubanHistory", "ColdWar", "Geopolitics", "HistoryDocumentary", "Maps".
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

    meta["description"] = build_description(p, meta, fc)
    meta["tags"] = _fit_tags(meta["tags"])
    write_json(out, meta)
    return meta


def hashtag_list(meta: dict) -> list[str]:
    raw = meta.get("hashtags") or ["".join(w.capitalize() for w in t.split()) for t in meta.get("tags", [])[:5]]
    tags = ["TheUntakenMap"] + [re.sub(r"[^A-Za-z0-9]", "", h) for h in raw]
    out = []
    for t in tags:
        if t and t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return ["#" + t for t in out[:8]]


def build_description(p: Project, meta: dict, fc: str) -> str:
    """Hashtags go near the top (YouTube shows the first 3 above the title) AND at the end.
    Long parts are shortened first, so the hashtags are never cut off."""
    tags = hashtag_list(meta)
    top = [meta["description_intro"].strip(), "", " ".join(tags[:3]), ""]
    ch = chapters(p)
    middle = (["CHAPTERS"] + [f"{fmt_timestamp(t)} {name}" for t, name in ch] + [""]) if ch else []
    sources = fc.split("## Verified highlights")[-1].strip() if "## Verified highlights" in fc else ""
    end = credit_lines(p) + ["", about_line(), "", " ".join(tags)]
    room = 4900 - len("\n".join(top + middle + end)) - 20
    if sources and room > 200:
        if len(sources) > room - 10:
            sources = sources[:room - 10].rsplit("\n", 1)[0] + "\n..."
        middle += ["SOURCES", sources, ""]
    return "\n".join(top + middle + end)[:4990]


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
        if any(p.dir.glob("cinematic/scene*/border.json")):
            out += ["Historical borders: historical-basemaps by A. Ourednik (GPL-3.0)."]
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
    """IDs of the style channel's biggest hits (Okeanos first) - the AI copies their look."""
    data = read_json(DATA / "competitors.json", {})
    style = config()["thumbnail"].get("style_channel", "@okeanoshistory").lower()
    chans = data.get("channels", [])
    pick = [c for c in chans if c.get("handle", "").lower() == style] or chans
    vids = [v for c in pick for v in c.get("videos", [])]
    return [v["id"] for v in sorted(vids, key=lambda v: -v.get("outlier", 0))[:3]]


def _download_image(url: str, dst) -> bool:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    Image.open(io.BytesIO(r.content)).convert("RGB").resize((1280, 720)).save(dst, quality=94)
    return True


def _wait_thumb(job: dict) -> str | None:
    from . import gomotion
    for _ in range(12):  # up to ~10 minutes
        if job.get("status") in ("succeeded", "failed", "cancelled"):
            break
        job = gomotion.call("get_thumbnail", {"thumbnail_id": job["id"], "wait_s": 50})
    url = (job.get("result") or {}).get("url")
    if job.get("status") != "succeeded" or not url:
        log(f"  AI thumbnail failed: {job.get('error')}")
        return None
    return url


def ai_art(p: Project, meta: dict, spec: dict, which: str) -> bool:
    """Text-free AI artwork in the channel style. 'a' = from the master prompt,
    'b' = imitating the style channel's top thumbnails. The headline is added by us."""
    from . import gomotion
    dst = p.path(f"thumb_art_{which}.jpg")
    if dst.exists():
        return True
    try:
        # Both artworks come from the master prompt (the reference-copy mode sometimes paints its
        # own text, which then shows behind our headline). 'b' asks for a different camera angle.
        desc = thumbstyle.prompt(spec)
        if which == "b":
            desc = thumbstyle.variant(desc)
        job = gomotion.call("generate_thumbnail_from_prompt", {
            "title": meta["title"], "description": desc, "lettering": "never",
            "external_id": f"untaken-map-{p.slug}-art-{which}"[:128]})
        url = _wait_thumb(job)
        if url and _download_image(url, dst):
            log(f"  AI artwork saved: {dst.name}")
            return True
    except Exception as e:  # never let a thumbnail stop the video
        log(f"  AI artwork skipped ({type(e).__name__}: {e})"[:200])
    return False


def thumb_spec(p: Project, meta: dict) -> dict:
    out = p.path("thumbnail_spec.json")
    spec = read_json(out)
    if spec:
        return spec
    script = p.path("script.md").read_text(encoding="utf-8")[:6000]
    spec = ask(f"""{thumbstyle.SPEC_RULES}

VIDEO TITLE: {meta['title']}
SCRIPT (start):
{script}""", effort=config()["claude"]["effort_light"], json_schema=thumbstyle.SPEC_SCHEMA,
               max_tokens=3000, label="thumbnail plan")
    while len(spec["text_options"]) < 3:
        spec["text_options"].append(spec["text_options"][-1])
    write_json(out, spec)
    return spec


def _fallback_art(p: Project, meta: dict) -> Image.Image:
    """Free local artwork when the AI is unavailable: a strong archive photo or a video frame."""
    base = None
    for q in meta.get("thumbnail_image_queries", []):
        for c in commons_search(q, limit=5):
            base = download(c["url"])
            if base:
                break
        if base:
            break
    if base is None:
        frame = p.path("thumb_source.jpg")
        run_ffmpeg(["-ss", "60", "-i", str(p.path("video.mp4")), "-frames:v", "1", str(frame)])
        base = Image.open(frame)
    W, H = 1280, 720
    base = base.convert("RGB")
    scale = max(W / base.width, H / base.height)
    base = base.resize((int(base.width * scale) + 1, int(base.height * scale) + 1))
    left, top = (base.width - W) // 2, (base.height - H) // 2
    base = base.crop((left, top, left + W, top + H))
    return ImageEnhance.Color(ImageEnhance.Contrast(base).enhance(1.25)).enhance(0.8)


def make_thumbnails(p: Project, meta: dict) -> None:
    """3 thumbnails in ONE consistent channel style, for YouTube's Test & Compare:
    1 = master-prompt art + headline A, 2 = style-channel art + headline A, 3 = art 1 + headline B."""
    if all(p.path(f"thumbnail_{n}.jpg").exists() for n in (1, 2, 3)):
        return
    spec = thumb_spec(p, meta)
    opts = spec["text_options"]
    lines = ["MASTER PROMPT (paste into any image app - same look every time):", "",
             thumbstyle.full_prompt(spec, opts[0]), "", "Other headline options:"]
    lines += [f"- {o['line1']} / {o['line2']} ({o['line2_color']})" for o in opts[1:]]
    p.path("thumbnail_prompt.txt").write_text("\n".join(lines), encoding="utf-8")

    arts = {}
    if config()["engine"] == "gomotion" and config()["thumbnail"].get("ai", True):
        for which in ("a", "b"):
            if ai_art(p, meta, spec, which):
                arts[which] = Image.open(p.path(f"thumb_art_{which}.jpg"))
    a = arts.get("a") or arts.get("b") or _fallback_art(p, meta)
    b = arts.get("b") or a
    if b is a:   # only one artwork: vary the headline instead
        plan = {1: (a, opts[0]), 2: (a, opts[1]), 3: (a, opts[2])}
    else:        # two artworks: same headline on both (tests the picture), plus a headline test
        plan = {1: (a, opts[0]), 2: (b, opts[0]), 3: (a, opts[1])}
    for n, (art, o) in plan.items():
        if not p.path(f"thumbnail_{n}.jpg").exists():
            thumbstyle.add_text(art, o["line1"], o["line2"], o["line2_color"]).save(
                p.path(f"thumbnail_{n}.jpg"), quality=92)
    log("Thumbnails: thumbnail_1.jpg .. thumbnail_3.jpg (one channel style)")


def run(p: Project) -> None:
    meta = make_metadata(p)
    make_thumbnails(p, meta)
    p.set_status(produced=True)
    log(f"Packaging done. Title: {meta['title']}")
