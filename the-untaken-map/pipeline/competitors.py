"""Competitor tracking - what is working on similar channels RIGHT NOW.

Before every topic search the program reads the latest long videos of the
channels listed in config.yaml (competitors -> channels) through the YouTube
API (about 15 quota units of the free 10,000 per day). For each video it works
out views per day and an "outlier score" = views / that channel's typical views.
High outlier scores show which topics the audience wants. Claude uses this to
suggest DIFFERENT topics with the same pull - never the same topics.

Saved to data/competitors.json.   Show it with:  python run.py competitors
"""
from __future__ import annotations

import datetime as dt
import re
import statistics

from .common import DATA, config, log, read_json, write_json

CACHE = DATA / "competitors.json"
MIN_SECONDS = 180  # ignore Shorts and clips
# Used when config.yaml has no "competitors" section (older settings files).
DEFAULT_CHANNELS = ["@okeanoshistory", "@bankrolledhistory", "@border_dossier", "@ironvault0"]


def _seconds(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def refresh(per_channel: int | None = None) -> dict:
    """Download fresh stats for every competitor channel and save them."""
    from .youtube import service  # needs the YouTube login

    cfg = config().get("competitors", {})
    per_channel = per_channel or cfg.get("videos_per_channel", 30)
    yt = service()
    now = dt.datetime.now(dt.timezone.utc)
    channels = []
    for handle in cfg.get("channels") or DEFAULT_CHANNELS:
        try:
            items = yt.channels().list(part="snippet,statistics,contentDetails",
                                       forHandle=handle.lstrip("@")).execute().get("items", [])
            if not items:
                log(f"  competitor {handle}: not found")
                continue
            ch = items[0]
            uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
            ids = [i["contentDetails"]["videoId"] for i in yt.playlistItems().list(
                part="contentDetails", playlistId=uploads, maxResults=min(50, per_channel)).execute().get("items", [])]
            videos = []
            if ids:
                for v in yt.videos().list(part="snippet,statistics,contentDetails",
                                          id=",".join(ids)).execute().get("items", []):
                    secs = _seconds(v["contentDetails"].get("duration", ""))
                    if secs < MIN_SECONDS:
                        continue
                    pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
                    age = max((now - pub).total_seconds() / 86400, 1)
                    views = int(v["statistics"].get("viewCount", 0))
                    videos.append({"title": v["snippet"]["title"], "id": v["id"], "views": views,
                                   "published": pub.date().isoformat(), "age_days": round(age),
                                   "views_per_day": round(views / age), "minutes": round(secs / 60)})
            typical = statistics.median([v["views"] for v in videos]) if videos else 0
            for v in videos:
                v["outlier"] = round(v["views"] / typical, 1) if typical else 0
            channels.append({"handle": handle, "title": ch["snippet"]["title"],
                             "subscribers": int(ch["statistics"].get("subscriberCount", 0)),
                             "typical_views": int(typical), "videos": videos})
            log(f"  competitor {handle}: {len(videos)} long videos, typical {int(typical):,} views")
        except Exception as e:  # one bad channel must not stop the rest
            log(f"  competitor {handle}: skipped ({type(e).__name__}: {e})"[:200])
    data = {"updated": now.isoformat(timespec="seconds"), "channels": channels}
    if channels:
        write_json(CACHE, data)
    return data


def load(fresh: bool = True) -> dict:
    """Fresh data if possible, else the last saved copy, else empty."""
    if fresh:
        try:
            data = refresh()
            if data["channels"]:
                return data
        except (Exception, SystemExit) as e:  # no YouTube login, quota used up, network...
            log(f"Competitor check skipped ({e}) - using last saved data.")
    return read_json(CACHE, {"channels": []})


def _all_videos(data: dict) -> list[dict]:
    return [{**v, "channel": c["title"]} for c in data.get("channels", []) for v in c["videos"]]


def prompt_block(data: dict) -> str:
    """Text for Claude: what works now, and every title to avoid."""
    videos = _all_videos(data)
    if not videos:
        titles = config().get("competitor_titles", [])
        return ("Competitor titles (learn from the pattern, but do NOT propose the same topics):\n"
                + "\n".join(f"- {t}" for t in titles))
    hits = sorted(videos, key=lambda v: (-v["outlier"], -v["views_per_day"]))[:15]
    recent = sorted(videos, key=lambda v: v["age_days"])[:12]
    lines = ["WHAT IS WORKING ON COMPETITOR CHANNELS RIGHT NOW (live YouTube data).",
             "Outlier = views compared with that channel's typical video. 3x+ means the audience loves the topic.",
             "Use this to understand WHAT KIND of topic and title pulls viewers. Propose DIFFERENT",
             "subjects with the same pull (same region / era / type of paradox is fine; the same story is not).", ""]
    lines += [f"- {v['outlier']}x | {v['views']:,} views in {v['age_days']} days | {v['channel']} | {v['title']}"
              for v in hits]
    lines += ["", "Their newest uploads (shows where they are heading):"]
    lines += [f"- {v['channel']} | {v['age_days']} days ago | {v['title']}" for v in recent]
    taken = sorted({v["title"] for v in videos} | set(config().get("competitor_titles", [])))
    lines += ["", "ALL competitor titles - do NOT propose these stories:"] + [f"- {t}" for t in taken]
    return "\n".join(lines)


def report(data: dict, top: int = 10) -> str:
    videos = _all_videos(data)
    if not videos:
        return "No competitor data yet (needs the YouTube login)."
    out = [f"Competitors (updated {data.get('updated', '?')[:16]})"]
    for c in data["channels"]:
        out.append(f"  {c['title']}: {c['subscribers']:,} subs, typical video {c['typical_views']:,} views")
    out.append(f"\nTop {top} topics by outlier score:")
    for v in sorted(videos, key=lambda v: -v["outlier"])[:top]:
        out.append(f"  {v['outlier']:>4}x  {v['views']:>9,} views  {v['title'][:70]}  ({v['channel']})")
    return "\n".join(out)
