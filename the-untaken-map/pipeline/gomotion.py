"""VIDEO ENGINE: GoMotion (uses your GoMotion credits instead of ElevenLabs).

GoMotion turns our approved, fact-checked script into a finished narrated
video (AI voice, footage, animated maps, subtitles, music) on its own servers.
So your server does not need a strong CPU or graphics card.

Talks to GoMotion's MCP endpoint with your GoMotion API key
(GOMOTION_MCP_URL and GOMOTION_API_KEY in .env).

Outputs: gomotion.json (ids), video.mp4, timeline.json (estimated, for chapters)
"""
from __future__ import annotations

import asyncio
import json
import os
import time

import requests

from .common import Project, config, log, media_duration, read_json, record_cost, write_json
from .voice import parse_script

CHARS_PER_SEC = 15  # GoMotion narration speed (~900 characters per minute)
DEFAULT_MCP_URL = "https://gomotionai.com/mcp"


class GoMotionError(RuntimeError):
    pass


def _parse(result) -> dict:
    """GoMotion answers with one human line, then JSON. Return the JSON part."""
    text = "".join(getattr(c, "text", "") for c in result.content)
    if getattr(result, "is_error", False):
        raise GoMotionError(text.strip()[:500])
    start = text.find("{")
    if start >= 0:
        try:
            return json.loads(text[start:])
        except json.JSONDecodeError:
            pass
    sc = getattr(result, "structured_content", None)
    if isinstance(sc, dict):
        if isinstance(sc.get("result"), str):  # wrapped text answer
            inner = sc["result"]
            if "{" in inner:
                return json.loads(inner[inner.find("{"):])
        return sc
    raise GoMotionError(f"Unexpected GoMotion answer: {text[:300]}")


async def _call_async(tool: str, args: dict) -> dict:
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client
    from mcp.shared._httpx_utils import create_mcp_http_client

    # Official endpoint (gomotionai.com/developers): Streamable HTTP + "Authorization: Bearer <key>"
    url = os.environ.get("GOMOTION_MCP_URL") or DEFAULT_MCP_URL
    key = (os.environ.get("GOMOTION_API_KEY") or "").strip()
    if not key:
        raise SystemExit("GOMOTION_API_KEY is empty in .env (see README-SERVER.md).")
    if not key.startswith("gmk_"):
        raise SystemExit("GOMOTION_API_KEY doesn't look like a GoMotion key (they start with 'gmk_'). "
                         "Re-copy it from GoMotion -> API & MCP.")
    http = create_mcp_http_client(headers={"Authorization": f"Bearer {key}"})
    async with Client(streamable_http_client(url, http_client=http)) as client:
        return _parse(await client.call_tool(tool, args, read_timeout_seconds=120))


def call(tool: str, args: dict | None = None, retries: int = 3) -> dict:
    for attempt in range(retries):
        try:
            return asyncio.run(_call_async(tool, args or {}))
        except GoMotionError:
            raise
        except SystemExit:
            raise
        except Exception as e:  # network blips: retry
            while isinstance(e, BaseExceptionGroup) and e.exceptions:  # unwrap async errors
                e = e.exceptions[0]
            if "401" in str(e) or "403" in str(e):
                raise GoMotionError("GoMotion refused the API key. Check GOMOTION_API_KEY in .env") from e
            if attempt == retries - 1:
                raise GoMotionError(f"GoMotion '{tool}' failed: {e}. "
                                    "Check GOMOTION_MCP_URL and GOMOTION_API_KEY in .env") from e
            log(f"  GoMotion '{tool}' error ({e}); retrying...")
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


def spoken_text(p: Project) -> str:
    blocks = parse_script(p.path("script.md").read_text(encoding="utf-8"))
    return "\n\n".join(b["text"] for b in blocks if b["kind"] == "para")


def estimate(p: Project) -> int:
    g = config()["gomotion"]
    res = call("estimate_cost", {"chars": len(spoken_text(p)), "lang": "en", "voice": g["voice"]})
    return int(res["cost_credits"])


def shorten_to_fit(p: Project, cost: int, limit: int, attempt: int) -> int:
    """Cut the script so the video fits the credit limit. Nothing is ordered (or paid) before this."""
    from . import telegram
    from .llm import ask
    from .script import word_count
    script = p.path("script.md").read_text(encoding="utf-8")
    words = word_count(script)
    target = int(words * (limit * 0.93) / cost)  # aim 7% under the limit for safety
    if not p.path("script_before_shortening.md").exists():
        p.path("script_before_shortening.md").write_text(script, encoding="utf-8")
    log(f"  estimate {cost} > limit {limit}: shortening the script {words} -> ~{target} words...")
    new = ask(
        f"""Shorten this documentary narration to about {target} words (it is {words} now).
Rules:
- Keep the cold open, the core question, the twist, every chapter title line (lines starting "## ")
  and the ending.
- Cut repetition, less important side details and long transitions first. Keep the strongest facts,
  dates, names and quotes exactly as they are.
- Do NOT add any new facts or change any fact. Same format. Output only the full shortened script.

SCRIPT:
{script}""",
        effort=config()["claude"].get("effort_light", "low"),
        label="shorten for credits",
    )
    chapters = [l for l in script.splitlines() if l.startswith("## ")]
    kept = [l for l in new.splitlines() if l.startswith("## ")]
    if word_count(new) >= words or len(kept) < max(1, len(chapters) - 1):
        raise SystemExit("Automatic shortening did not work - nothing was ordered. Please try /run again.")
    p.path("script.md").write_text(new.strip() + "\n", encoding="utf-8")
    new_cost = estimate(p)
    p.set_status(shortened=True)
    log(f"  shortened to {word_count(new)} words; new estimate {new_cost} credits")
    telegram.send(f"✂️ <b>{telegram.esc(p.topic['title'])}</b>: the script was a little too long for the "
                  f"{limit}-credit limit ({cost}). Claude trimmed it from {words} to {word_count(new)} words "
                  f"(new cost {new_cost}) without changing any facts. The original is kept as "
                  "script_before_shortening.md.")
    return new_cost


def write_estimated_timeline(p: Project, duration: float) -> None:
    """GoMotion doesn't return word timings, so estimate paragraph times by text
    length, scaled to the real video length. Good enough for YouTube chapters."""
    blocks = parse_script(p.path("script.md").read_text(encoding="utf-8"))
    paras, chapter = [], None
    for b in blocks:
        if b["kind"] == "chapter":
            chapter = b["text"]
            continue
        paras.append({"index": len(paras), "text": b["text"], "chapter": chapter})
        chapter = None
    total = sum(len(x["text"]) for x in paras) or 1
    t = 0.0
    for x in paras:
        d = duration * len(x["text"]) / total
        x["start"], x["end"] = t, t + d
        t += d
    write_json(p.path("timeline.json"), {"duration": duration, "paragraphs": paras, "estimated": True})


def run(p: Project) -> None:
    if p.path("video.mp4").exists():
        log("Video already downloaded.")
        return
    if not p.status.get("script_approved"):
        raise SystemExit(f"Script not approved yet. Run: python run.py approve-script {p.slug}")
    g = config()["gomotion"]
    state = read_json(p.path("gomotion.json"), {})

    # 1. Order the video (only once; the id is saved so a re-run never pays twice)
    if not state.get("video_id"):
        cost = estimate(p)
        credits = call("get_credits")["available"]
        log(f"GoMotion: this video costs ~{cost} credits; you have {credits}.")
        limit = int(g["max_credits_per_video"])
        for attempt in (1, 2):  # too expensive -> shorten the script automatically (no credits used yet)
            if cost <= limit:
                break
            cost = shorten_to_fit(p, cost, limit, attempt)
        if cost > limit:
            raise SystemExit(f"Estimate {cost} is still above max_credits_per_video ({limit}) after shortening. "
                             "Raise the limit in config.yaml.")
        if cost > credits:
            raise SystemExit("Not enough GoMotion credits.")
        args = {
            "script": spoken_text(p),
            "title": p.topic["title"][:150],
            "voice": g["voice"],
            "lang": "en",
            "background": g["background"],
            "animations": g["animations"],
            "subtitles": g["subtitles"],
            "max_cost_credits": g["max_credits_per_video"],
            "external_id": f"untaken-map-{p.slug}"[:128],
        }
        if g.get("no_music", True):      # owner's choice: no background music
            args["no_music"] = True
        else:
            args.update(music_style=g["music_style"], music_volume=g["music_volume"])
        res = call("create_video", args)
        state.update(video_id=res["id"], estimated_cost=cost)
        write_json(p.path("gomotion.json"), state)
        log(f"  ordered video {res['id']} (rendering takes ~1 hour for 25-30 minutes)")

    # 2. Wait for rendering
    if not state.get("rendered"):
        last = -1
        while True:
            v = call("get_video", {"video_id": state["video_id"], "wait_s": 50})
            if v["status"] == "succeeded":
                state.update(rendered=True, cost_credits=v.get("cost_credits"),
                             estimated_duration_sec=v.get("estimated_duration_sec"))
                write_json(p.path("gomotion.json"), state)
                record_cost("gomotion", "video", 0.0, f"{v.get('cost_credits')} credits")
                break
            if v["status"] in ("failed", "cancelled", "interrupted"):
                state.pop("video_id")  # failed videos are refunded; next run orders again
                write_json(p.path("gomotion.json"), state)
                raise GoMotionError(f"GoMotion video {v['status']}: {v.get('error')}")
            pct = (v.get("progress") or {}).get("percent", 0)
            if pct != last and pct % 10 < 3:
                log(f"  rendering {pct}% ({(v.get('progress') or {}).get('phase', '')})")
                last = pct
            time.sleep(10)

    # 3. Export to MP4 and download
    if not state.get("export_id"):
        res = call("export_video", {"video_id": state["video_id"], "quality": "high",
                                    "download_filename": p.slug[:90]})
        state["export_id"] = res["id"]
        write_json(p.path("gomotion.json"), state)
    while True:
        e = call("get_export", {"export_id": state["export_id"], "wait_s": 50})
        if e.get("download_url"):
            break
        if e.get("status") in ("failed", "cancelled"):
            state.pop("export_id")
            write_json(p.path("gomotion.json"), state)
            raise GoMotionError(f"GoMotion export {e['status']}: {e.get('error')}")
        time.sleep(10)

    log("  downloading MP4...")
    tmp = p.path("video.part")
    with requests.get(e["download_url"], stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.rename(p.path("video.mp4"))
    write_estimated_timeline(p, media_duration(p.path("video.mp4")))
    log(f"GoMotion video ready: {p.path('video.mp4')} ({state.get('cost_credits')} credits)")
