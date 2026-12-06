"""The channel's writing rules. They come from studying the top videos of
Okeanos History, Bankrolled History, Border Dossier and Iron Vault,
re-written for The Untaken Map's own map-first identity."""
from .common import config


def channel_brief() -> str:
    c = config()["channel"]
    return f"Channel: {c['name']} - \"{c['tagline']}\"\nNiche: {c['niche'].strip()}"


STYLE_GUIDE = """
SCRIPT STRUCTURE (proven formula, ~28 minutes):
1. COLD OPEN (first ~80 words): a precise date and a vivid, concrete moment.
   No "In this video". Start inside the event.
2. THE PARADOX: state why the outcome is strange. End with the core question
   in one short sentence ("So why did he never take it?").
3. THE OBVIOUS ANSWER, THEN THE TURN: give the textbook answer fairly, then say
   why it cannot be the whole story, with one hard fact that breaks it.
4. CLUES: tease 3-4 strange, specific details that will be explained later
   ("There's a pile of gold frozen in New York... Hold on to that. We'll come back to it.").
5. SUBSCRIBE LINE (~45 seconds in), worded naturally: {subscribe_line}
6. "To understand why, we have to start in <place>, in <year>." Then tell the
   story mostly chronologically in 6-8 chapters.
7. Every chapter: give the reader a map in words (where things are, distances,
   which side of a river/mountain/border) - this channel is MAP-FIRST.
   Every 3-4 minutes, end a chapter on a small open question or reveal.
8. Steelman the usual explanation before adding deeper layers
   (money, logistics, geography, diplomacy, personal fears of leaders).
9. PAYOFF: resolve every clue teased in step 4. Close on one memorable line
   about the map that never happened. No generic "thanks for watching" outro.

VOICE:
- Calm, confident narrator. Short and medium sentences. Plain English a
  14-year-old can follow. Concrete numbers, names, places, dates.
- Spoken rhythm: it will be read aloud by a voice actor. Avoid lists with
  bullets, parentheses, abbreviations, and symbols. Write numbers the way they
  are said when it helps ("about 1,400 men", "in the spring of 1945").
- No hype words ("shocking", "insane", "you won't believe"). Curiosity comes
  from facts, not adjectives.

ACCURACY (non-negotiable):
- Never invent quotes, numbers, names or events. Only use facts in the research
  dossier. If a quote's exact wording is uncertain, paraphrase and say so
  ("he reportedly said...").
- Clearly mark interpretation as interpretation ("Historians still argue...").

ORIGINALITY:
- Do not copy phrasing, structure-specific lines or titles from other channels.
  Use the formula, but the sentences, angle and examples must be our own.
"""


def style_guide() -> str:
    return STYLE_GUIDE.format(subscribe_line=config()["channel"]["subscribe_line"].strip())
