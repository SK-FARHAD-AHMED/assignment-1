"""STAGE 3 - Research dossier, outline, full script, fact-check.

Outputs in projects/<slug>/:
  research.md   - sourced facts Claude found (with links)
  outline.json  - the story plan
  script.md     - the narration. Lines starting with "## " are chapter titles
                  (shown as YouTube chapters, NOT read aloud).
  factcheck.md  - claims to double-check. READ THIS before approving.

The pipeline then STOPS until you run:  python run.py approve-script <slug>
"""
from __future__ import annotations

import re

from . import telegram
from .common import Project, config, log, write_json, write_text, read_json
from .llm import ask
from .prompts import channel_brief, style_guide

OUTLINE_SCHEMA = {
    "type": "object",
    "properties": {
        "cold_open": {"type": "string"},
        "core_question": {"type": "string"},
        "obvious_answer": {"type": "string"},
        "fact_that_breaks_it": {"type": "string"},
        "clues": {"type": "array", "items": {"type": "string"}},
        "chapters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "beats": {"type": "array", "items": {"type": "string"}},
                    "map_moment": {"type": "string"},
                    "ends_with": {"type": "string"},
                    "target_words": {"type": "integer"},
                },
                "required": ["title", "beats", "map_moment", "ends_with", "target_words"],
                "additionalProperties": False,
            },
        },
        "payoff": {"type": "string"},
        "closing_line": {"type": "string"},
    },
    "required": ["cold_open", "core_question", "obvious_answer", "fact_that_breaks_it",
                 "clues", "chapters", "payoff", "closing_line"],
    "additionalProperties": False,
}


def word_count(script: str) -> int:
    spoken = "\n".join(l for l in script.splitlines() if not l.startswith("## "))
    return len(spoken.split())


def make_dossier(p: Project) -> str:
    out = p.path("research.md")
    if out.exists():
        return out.read_text(encoding="utf-8")
    t = p.topic
    cfg = config()["claude"]
    log("Researching sources...")
    text = ask(
        f"""{channel_brief()}

Build a research dossier for a 28-minute documentary.
Title: {t['title']}
Core question: {t.get('core_question', '')}
Starting hints: obvious answer = {t.get('obvious_answer', '')}; deeper answer = {t.get('deeper_answer_hint', '')}

Use web search. Prefer academic sources, university presses, national archives,
declassified documents, Britannica, reputable historians, and Wikipedia only as a
pointer to better sources. Produce markdown with these sections:
1. Timeline (exact dates, places, people)
2. Geography (what the map looked like: borders, distances, terrain, bases, routes)
3. The usual explanation, with sources
4. Deeper reasons (money, logistics, diplomacy, domestic politics, personalities), with sources
5. Strange, specific details that would make great teasers
6. Verified quotes (exact wording + who + when + source). Mark any quote whose wording is disputed.
7. Numbers (troops, money, distances) with sources
8. Points historians disagree on
9. Source list with URLs

Every fact must have a source link next to it. Do not include anything you could not verify.""",
        effort=cfg["effort_research"],
        web_search=True,
        label="dossier",
    )
    write_text(out, text)
    return text


def make_outline(p: Project, dossier: str) -> dict:
    out = p.path("outline.json")
    if out.exists():
        return read_json(out)
    log("Planning the story...")
    words = config()["script"]["target_words"]
    outline = ask(
        f"""{channel_brief()}

{style_guide()}

Plan the documentary "{p.topic['title']}" (~{words} words total) using ONLY facts in
this dossier. 6-8 chapters. Chapter target_words must add up to about {words - 600}
(the opening takes ~600 words).

DOSSIER:
{dossier}""",
        effort=config()["claude"]["effort_script"],
        json_schema=OUTLINE_SCHEMA,
        max_tokens=16000,
        label="outline",
    )
    write_json(out, outline)
    return outline


def make_script(p: Project, dossier: str, outline: dict) -> str:
    out = p.path("script.md")
    if out.exists():
        return out.read_text(encoding="utf-8")
    cfg = config()
    target = cfg["script"]["target_words"]
    log("Writing the script (this takes a few minutes)...")
    prompt = f"""{channel_brief()}

{style_guide()}

Write the full narration for "{p.topic['title']}".
Length: {target} words (minimum {cfg['script']['min_words']}, maximum {cfg['script']['max_words']}).

FORMAT:
- Plain paragraphs of narration, 2-5 sentences each, separated by blank lines.
- Put each chapter title on its own line starting with "## " (these are NOT spoken).
- The opening (cold open, question, obvious answer, clues, subscribe line) comes
  BEFORE the first "## " line.
- Output only the script. No notes, no stage directions, no [music] tags.

OUTLINE:
{outline}

DOSSIER (the only allowed source of facts):
{dossier}"""
    script = ask(prompt, effort=cfg["claude"]["effort_script"], label="script")

    n = word_count(script)
    if n < cfg["script"]["min_words"]:
        log(f"Script is short ({n} words) - asking for an expanded version...")
        script = ask(
            prompt + f"\n\nYOUR PREVIOUS DRAFT was only {n} words. Rewrite it in full at "
            f"{target} words by deepening the chapters with more dossier detail "
            f"(no padding, no repetition).\n\nPREVIOUS DRAFT:\n{script}",
            effort=cfg["claude"]["effort_script"],
            label="script (expand)",
        )
    script = re.sub(r"\[(music|sfx|pause)[^\]]*\]", "", script, flags=re.I)
    write_text(out, script.strip() + "\n")
    log(f"Script: {word_count(script)} words (~{word_count(script) / 160:.0f} min)")
    return script


def make_factcheck(p: Project, script: str, dossier: str) -> str:
    out = p.path("factcheck.md")
    if out.exists():
        return out.read_text(encoding="utf-8")
    log("Fact-checking...")
    report = ask(
        f"""You are a strict history fact-checker for a YouTube documentary.
Check every factual claim in the SCRIPT (dates, numbers, names, places, quotes,
cause-and-effect claims). Use the DOSSIER first and web search for anything not in it.

Output markdown:
## Verdict
One line: READY / NEEDS FIXES, plus the count of problems.
## Problems
A table: | # | Script sentence | Problem | Correct version | Source |
Only list claims that are wrong, unsupported, exaggerated, or quotes with uncertain wording.
## Risky framing
Anything that could be seen as misleading, one-sided or offensive.
## Verified highlights
5 strongest claims with sources (for the video description).

SCRIPT:
{script}

DOSSIER:
{dossier}""",
        effort=config()["claude"]["effort_factcheck"],
        web_search=True,
        max_searches=10,
        label="fact-check",
    )
    write_text(out, report)
    return report


def verdict(report: str) -> str:
    """The one-line verdict under '## Verdict' in factcheck.md."""
    lines = [l.strip() for l in report.splitlines() if l.strip()]
    for i, l in enumerate(lines):
        if l.lower().startswith("## verdict") and i + 1 < len(lines):
            return lines[i + 1]
    return "see factcheck.md"


def is_ready(report: str) -> bool:
    return verdict(report).lstrip("*# ").upper().startswith("READY")


def _rewrite(p: Project, instructions: str, label: str) -> tuple[str, str]:
    """Rewrite script.md following the instructions, keep the old versions, fact-check again."""
    cfg = config()
    old = p.path("script.md").read_text(encoding="utf-8")
    n = len(list(p.dir.glob("script_v*.md"))) + 1
    write_text(p.path(f"script_v{n}.md"), old)  # keep every earlier version
    if p.path("factcheck.md").exists():
        p.path("factcheck.md").rename(p.path(f"factcheck_v{n}.md"))
    dossier = p.path("research.md").read_text(encoding="utf-8")
    new = ask(
        f"""{channel_brief()}

{style_guide()}

Revise this documentary script.
{instructions}
Keep everything you were not asked to change. Keep the length between
{cfg['script']['min_words']} and {cfg['script']['max_words']} words. Same format: plain narration
paragraphs, chapter titles on lines starting with "## ". New facts may come ONLY from the
dossier. Output only the full revised script.

CURRENT SCRIPT:
{old}

DOSSIER:
{dossier}""",
        effort=cfg["claude"]["effort_script"],
        label=label,
    )
    new = re.sub(r"\[(music|sfx|pause)[^\]]*\]", "", new, flags=re.I).strip() + "\n"
    write_text(p.path("script.md"), new)
    return new, make_factcheck(p, new, dossier)


def auto_fix(p: Project, script: str, report: str) -> tuple[str, int]:
    """Let Claude correct every problem the fact-check found, then check again (max 2 rounds)."""
    rounds = int(config()["script"].get("auto_fix_rounds", 2))
    fixed = 0
    while not is_ready(report) and fixed < rounds:
        fixed += 1
        log(f"Fact-check found problems - fixing them (round {fixed})...")
        problems = report.split("## Verified highlights")[0]
        script, report = _rewrite(p, "A strict fact-checker found the problems below. Correct EVERY one "
                                  "(use the 'Correct version' column, or remove the claim if it cannot be "
                                  "supported). Also soften any 'Risky framing' points.\n\nFACT-CHECK REPORT:\n"
                                  + problems, label=f"script auto-fix {fixed}")
    return report, fixed


def run(p: Project) -> None:
    dossier = make_dossier(p)
    outline = make_outline(p, dossier)
    script = make_script(p, dossier, outline)
    report = make_factcheck(p, script, dossier)
    if not p.status.get("auto_fixed_done"):
        report, fixed = auto_fix(p, script, report)
        p.set_status(auto_fixed=fixed, auto_fixed_done=True)
    p.set_status(script_ready=True)
    log("Script stage done.")
    log(f"  Fact-check: {verdict(report)}")
    log(f"  NOW: read {p.path('script.md')} and {p.path('factcheck.md')}, edit the script if needed,")
    log(f"  then run:  python run.py approve-script {p.slug}")
    telegram.send_script(p, verdict(report))


def revise(p: Project, notes: str) -> None:
    """Rewrite the script following your notes, then fact-check it again."""
    if p.status.get("script_approved"):
        raise SystemExit("This script is already approved and the video is being made - too late to change it.")
    log("Revising the script with your notes...")
    new, report = _rewrite(p, "The creator of the channel reviewed it and wants changes. Apply their "
                           "notes faithfully.\n\nCREATOR'S NOTES:\n" + notes, label="script revision")
    report, _ = auto_fix(p, new, report)
    p.set_status(script_ready=True, script_approved=False)
    log(f"Revised: {word_count(p.path('script.md').read_text(encoding='utf-8'))} words. Fact-check: {verdict(report)}")
    telegram.send_script(p, verdict(report))
