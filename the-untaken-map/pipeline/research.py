"""STAGE 1 - Topic research.

Claude searches the web for angles, checks what similar channels already
covered, and proposes scored video ideas. Ideas go to data/topics.json with
status "pending" and wait for YOUR approval (stage 2).
"""
from __future__ import annotations

import datetime as dt

from . import competitors, telegram
from .common import DATA, Project, all_projects, config, log, read_json, write_json
from .llm import ask
from .prompts import channel_brief

TOPICS = DATA / "topics.json"

IDEA_SCHEMA = {
    "type": "object",
    "properties": {
        "ideas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "alt_titles": {"type": "array", "items": {"type": "string"}},
                    "hook": {"type": "string"},
                    "core_question": {"type": "string"},
                    "obvious_answer": {"type": "string"},
                    "deeper_answer_hint": {"type": "string"},
                    "map_angle": {"type": "string"},
                    "why_people_click": {"type": "string"},
                    "source_availability": {"type": "string"},
                    "score": {"type": "integer"},
                },
                "required": ["title", "alt_titles", "hook", "core_question", "obvious_answer",
                             "deeper_answer_hint", "map_angle", "why_people_click",
                             "source_availability", "score"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["ideas"],
    "additionalProperties": False,
}


def load_topics() -> list[dict]:
    return read_json(TOPICS, [])


def save_topics(topics: list[dict]) -> None:
    write_json(TOPICS, topics)


def find_topics(count: int = 10, focus: str = "") -> list[dict]:
    cfg = config()
    existing = load_topics()
    used = [t["title"] for t in existing] + [p.topic["title"] for p in all_projects()]
    try:
        from .youtube import my_video_titles
        mine = my_video_titles()
        log(f"Your channel has {len(mine)} videos - none of those stories will be suggested again.")
        write_json(DATA / "my_videos.json", mine)
    except (Exception, SystemExit) as e:
        mine = read_json(DATA / "my_videos.json", [])
        log(f"Could not read your channel ({e}) - using the last saved list ({len(mine)} videos).")
    used = list(dict.fromkeys(mine + used))
    try:
        from .youtube import my_video_stats
        stats = my_video_stats()
        write_json(DATA / "my_video_stats.json", stats)
    except (Exception, SystemExit):
        stats = read_json(DATA / "my_video_stats.json", [])
    results = ""
    if len(stats) >= 4:
        top, bottom = stats[:6], stats[-5:]
        results = ("WHAT WORKS ON OUR OWN CHANNEL (views per day since upload). Lean strongly toward the\n"
                   "patterns of the TOP videos - the same kind of great powers, famous leaders, famous places\n"
                   "and question shape - and away from the patterns of the BOTTOM ones:\n"
                   "TOP:\n" + "\n".join(f"- {x['title']} ({x['per_day']}/day, {x['views']} views)" for x in top)
                   + "\nBOTTOM:\n" + "\n".join(f"- {x['title']} ({x['per_day']}/day)" for x in bottom) + "\n")
    log("Checking competitor channels...")
    comp = competitors.load(fresh=True)

    notes = ask(
        f"""{channel_brief()}

You are the research lead for this YouTube documentary channel. Use web search to find
{count * 2} strong candidate topics. {('Focus area for this batch: ' + focus) if focus else ''}

Look for:
- "Why X never took / annexed / invaded Y" stories and cancelled invasion plans.
- Topics connected to current news (borders, territorial disputes, anniversaries this month or next).
- Topics with a genuine paradox and a non-obvious answer backed by good sources.
- Search interest: check what people ask on Reddit (r/AskHistorians, r/geopolitics,
  r/history) and in news.

{competitors.prompt_block(comp)}

{results}
WHAT GETS CLICKS (from our analytics): a world-famous power (USA, China, Russia/USSR, Japan,
Britain, Germany, France, Ottoman Empire...) and a famous leader whose face people know (Mao,
Stalin, Hitler, Churchill, Truman, Napoleon...) versus a specific place people have heard of
(Taiwan, Australia, Turkey, Greenland, Canada...). Small or obscure players get few clicks
even when the story is good - prefer the big names.

ALREADY ON OUR CHANNEL OR ALREADY PROPOSED - never suggest these stories again, not even with a
different title or angle (e.g. if "Why the US never bought Greenland" is listed, no Greenland-purchase
video at all):
{chr(10).join('- ' + t for t in used) or '- none yet'}

Write research notes: for each candidate, the paradox, the usual answer, the deeper
answer, the key sources you found, and why viewers would click.""",
        effort=cfg["claude"]["effort_research"],
        web_search=True,
        label="topic research",
    )

    result = ask(
        f"""{channel_brief()}

From these research notes, pick the best {count} video ideas and fill in the fields.
Be a harsh judge: only include ideas that truly deserve 8/10 or more. Fewer ideas is fine.

{results}
Title rules: under 60 characters with both famous names in the first 40, curiosity without
clickbait lies, a clear
"why/how" question, names a real place/person. Formulas that work:
"The Real Reason X Never Took Y", "Why X Stopped at Y", "The Invasion of X That Was Cancelled",
"The Map X Drew for Y - and Why It Was Never Used". Vary them.
Score 1-10 = click appeal x story strength x source quality. Click appeal needs a world-famous
power AND a recognisable leader face AND a place viewers know; lower the score if any is missing.

NEVER pick a story that is already covered here (same story = repeat, even with another title):
{chr(10).join('- ' + t for t in used) or '- none yet'}

RESEARCH NOTES:
{notes}""",
        effort=cfg["claude"]["effort_light"],
        json_schema=IDEA_SCHEMA,
        max_tokens=16000,
        label="topic shortlist",
    )

    now = dt.datetime.now().isoformat(timespec="seconds")
    next_id = max([t["id"] for t in existing], default=0) + 1
    new = []
    min_score = int(cfg.get("research", {}).get("min_score", 8))
    seen = {u.strip().lower() for u in used}
    fresh = [x for x in result["ideas"] if x["title"].strip().lower() not in seen]
    good = [x for x in fresh if x["score"] >= min_score] or fresh[:3]
    for i, idea in enumerate(sorted(good, key=lambda x: -x["score"])):
        idea.update(id=next_id + i, status="pending", found=now)
        new.append(idea)
    save_topics(existing + new)
    log(f"Added {len(new)} topic ideas to {TOPICS}")
    telegram.send_topics(new)
    return new


def approve_topic(topic_id: int, title: str | None = None) -> Project:
    topics = load_topics()
    t = next((t for t in topics if t["id"] == topic_id), None)
    if not t:
        raise SystemExit(f"No topic #{topic_id}")
    if t["status"] == "approved":
        raise SystemExit(f"Topic #{topic_id} is already approved.")
    if title:
        t["title"] = title
    t["status"] = "approved"
    save_topics(topics)
    return Project.create(t)


def reject_topic(topic_id: int) -> None:
    topics = load_topics()
    for t in topics:
        if t["id"] == topic_id:
            t["status"] = "rejected"
    save_topics(topics)


def make_topic(title: str) -> Project:
    """The owner picked the title: research the angle for it and start the video (script next).
    The script still comes to Telegram for approval before anything is paid."""
    title = title.strip()[:100]
    if not title:
        raise SystemExit("Send a title, e.g. /make Why Cuba Never Took Guantanamo Back From America")
    for p in all_projects():
        if p.topic["title"].strip().lower() == title.lower():
            raise SystemExit(f"There is already a video called '{title}'.")
    one = {**IDEA_SCHEMA["properties"]["ideas"]["items"]}
    idea = ask(
        f"""{channel_brief()}

The channel owner chose this video title: "{title}"
Use web search to research it, then fill in the fields for this one video. Keep the title
exactly as given. Find the real paradox, the usual answer and the deeper answer with good sources.
Be original: our own angle and wording, never copy another channel's script.""",
        effort=config()["claude"]["effort_research"],
        web_search=True,
        json_schema=one,
        max_tokens=8000,
        label="topic research (owner's title)",
    )
    existing = load_topics()
    idea.update(title=title, id=max([t["id"] for t in existing], default=0) + 1,
                status="approved", found=dt.datetime.now().isoformat(timespec="seconds"))
    save_topics(existing + [idea])
    p = Project.create(idea)
    log(f"New video started: {title}")
    return p
