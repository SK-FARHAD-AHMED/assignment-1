"""The Untaken Map - control panel.

  python run.py find-topics [--count 10] [--focus "Cold War"]   STAGE 1  Claude finds ideas
  python run.py topics                                         list pending ideas
  python run.py approve <id> [--title "Better title"]         STAGE 2  YOU pick a topic
  python run.py reject <id>
  python run.py write <slug>                                   STAGE 3  research + script + fact-check
  python run.py approve-script <slug>                          YOU approve the script
  python run.py produce <slug>                                 STAGES 4-7 voice, visuals, edit, thumbnails
  python run.py upload <slug> [--schedule]                     STAGE 8  upload (private, or scheduled daily slot)
  python run.py auto                                           do every step that needs no approval
  python run.py comments-draft | comments-post                 comment replies
  python run.py list                                           all videos and their status
  python run.py costs                                          spend this month + GoMotion credits
  python run.py cleanup                                        delete video files already uploaded
  python run.py youtube-login                                  one-time YouTube login (see README-SERVER step 7)
  python run.py check                                          test all keys and connections
  python run.py competitors                                    what works on competitor channels now
  python run.py revise <slug> --notes "..."                    rewrite the script with your notes
  python run.py telegram-link                                  connect your phone (Telegram)
  python run.py bot                                            run the Telegram bot (a service does this)
"""
from __future__ import annotations

import argparse
import sys

from pipeline import (assemble, cinematic, competitors, gomotion, package, research, script, telegram, visuals,
                      voice, youtube)
from pipeline.common import Project, all_projects, config, log, month_spend, write_json
from pipeline.llm import ClaudeError


def cmd_topics(_):
    pending = [t for t in research.load_topics() if t["status"] == "pending"]
    if not pending:
        print("No pending ideas. Run: python run.py find-topics")
    for t in pending:
        print(f"\n#{t['id']}  [{t['score']}/10]  {t['title']}")
        print(f"     hook: {t['hook']}")
        print(f"     map angle: {t['map_angle']}")
        print(f"     alt titles: {' | '.join(t['alt_titles'])}")


def cmd_approve(a):
    p = research.approve_topic(a.id, a.title)
    log(f"Approved. Project folder: {p.dir}")
    log(f"Next: python run.py write {p.slug}   (or let `auto` do it)")


def cmd_reject(a):
    research.reject_topic(a.id)
    log(f"Rejected #{a.id}")


def cmd_approve_script(a):
    p = Project(a.slug)
    if not p.path("script.md").exists():
        sys.exit("No script yet.")
    p.set_status(script_approved=True)
    log(f"Script approved. Next: python run.py produce {p.slug}")


def cmd_produce(a):
    p = Project(a.slug)
    if config()["engine"] == "gomotion":
        gomotion.run(p)
        try:
            cinematic.run(p)
        except ClaudeError:
            raise                      # plan limit or login: tried again on the next run
        except Exception as e:         # never lose a finished video over the extra scenes
            log(f"Cinematic scenes skipped: {e}")
            telegram.send(f"🎬 Cinematic scenes skipped for '{p.topic['title']}' ({str(e)[:300]}). "
                          "The normal GoMotion video is used.")
            write_json(p.path("cinematic/state.json"), {"done": True, "skipped": str(e)[:500]})
    else:
        voice.run(p)
        visuals.run(p)
        assemble.run(p)
    package.run(p)
    log(f"Ready for upload: python run.py upload {p.slug}")
    telegram.send_produced(p)


def cmd_auto(_):
    """Safe to run on a schedule: never skips a human approval step.
    Repeats until there is nothing left to do, so work you approve while it
    runs is picked up straight away. A video that fails is not retried until
    the next scheduled run (so one problem never spams you)."""
    failed: set[str] = set()
    for _ in range(10):
        did = False
        for p in all_projects():
            if p.slug in failed:
                continue
            st = p.status
            try:
                if not st.get("script_ready"):
                    log(f"== {p.slug}: writing script")
                    did = True
                    script.run(p)
                elif st.get("script_approved") and not st.get("produced"):
                    log(f"== {p.slug}: producing video")
                    did = True
                    cmd_produce(argparse.Namespace(slug=p.slug))
            except (ClaudeError, RuntimeError, SystemExit) as e:
                failed.add(p.slug)
                log(f"!! {p.slug} failed: {e}")
                telegram.error(f"Video '{p.topic['title']}'", e)
        if not did:
            break


def cmd_make(a):
    """Start a video from a title the owner chose (from Telegram: /make <title>)."""
    title = " ".join(a.title)
    try:
        p = research.make_topic(title)
    except (ClaudeError, SystemExit) as e:
        log(f"!! {e}")
        telegram.error(f"New video '{title}'", e)
        return
    telegram.send(f"🎬 Started <b>{telegram.esc(p.topic['title'])}</b>.\n"
                  "Writing and fact-checking the script now - you'll get it here to approve "
                  "(about 30-60 minutes).")
    telegram.spawn(["auto"])


def cmd_list(_):
    for p in all_projects():
        st = p.status
        stage = ("uploaded" if st.get("youtube_id") else
                 "ready to upload" if st.get("produced") else
                 "producing (approved)" if st.get("script_approved") else
                 "WAITING FOR YOUR SCRIPT REVIEW" if st.get("script_ready") else
                 "script not written")
        print(f"{p.slug:62} {stage}")


def cmd_check(_):
    """Test every connection. Never prints a full key - only the last 4 characters."""
    import os
    import stat
    from pipeline.common import ROOT, SECRETS
    from pipeline.llm import client

    def mask(v):
        return f"...{v[-4:]}" if v and len(v) > 8 else "(missing)"

    ok = True
    env = ROOT / ".env"
    if not env.exists():
        print("FAIL .env file not found"); return
    if os.name != "nt" and env.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        print("WARN .env can be read by other users. Fix with:  chmod 600 .env")
    import anthropic
    if config()["claude"].get("backend", "plan") != "api":
        print("Claude plan  ", end="")
        try:
            from pipeline.llm import ask
            ask("Reply with the word OK.", effort="low", label="check")
            print("OK (scripts use your Claude subscription, no API bills)")
        except ClaudeError as e:
            ok = False; print(f"FAIL ({e})")
    elif not os.environ.get("ANTHROPIC_API_KEY"):
        print("Claude key   (missing)", end="  ")
        ok = False; print("FAIL (ANTHROPIC_API_KEY is empty in .env)")
    else:
        print(f"Claude key   {mask(os.environ.get('ANTHROPIC_API_KEY'))}", end="  ")
        try:
            client().models.retrieve(config()["claude"]["model"])  # free call
            print("OK")
        except anthropic.AuthenticationError:
            ok = False; print("FAIL (key rejected - re-copy it from console.anthropic.com)")
        except Exception as e:
            ok = False; print(f"FAIL ({type(e).__name__}: {e})"[:200])
    if config()["engine"] == "gomotion":
        print(f"GoMotion key {mask(os.environ.get('GOMOTION_API_KEY'))}", end="  ")
        try:
            print(f"OK - {gomotion.call('get_credits', retries=1)['available']} credits")
        except (gomotion.GoMotionError, SystemExit) as e:
            ok = False; print(f"FAIL ({e})")
    tok = SECRETS / "token.json"
    print(f"YouTube login {'OK' if tok.exists() else 'NOT YET (README-SERVER step 7)'}")
    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        print(f"Telegram bot {mask(os.environ['TELEGRAM_BOT_TOKEN'])}", end="  ")
        try:
            name = telegram.api("getMe")["username"]
            print(f"OK - @{name}" + ("" if telegram.enabled() else "  (not linked: run telegram-link)"))
        except RuntimeError as e:
            ok = False; print(f"FAIL ({e})")
    else:
        print("Telegram     not set up (optional - README-SERVER step 8)")
    print("All good!" if ok else "Fix the FAIL lines above, then run check again.")


def cmd_cleanup(_):
    """Delete big video files of videos already uploaded (frees server disk)."""
    import shutil
    freed = 0
    for p in all_projects():
        if not p.status.get("youtube_id"):
            continue
        for name in ("video.mp4", "segments", "frames", "audio_chunks", "narration.mp3"):
            f = p.path(name)
            if f.is_dir():
                freed += sum(x.stat().st_size for x in f.rglob("*") if x.is_file())
                shutil.rmtree(f)
            elif f.exists():
                freed += f.stat().st_size
                f.unlink()
    log(f"Freed {freed / 1e9:.2f} GB (scripts, thumbnails and metadata are kept)")


def cmd_costs(_):
    spend = month_spend()
    if not spend:
        print("No API spend logged this month.")
    for k, v in spend.items():
        print(f"{k:12} ${v:.2f}")
    if config()["engine"] == "gomotion":
        try:
            print(f"GoMotion credits left: {gomotion.call('get_credits')['available']}")
        except (gomotion.GoMotionError, SystemExit) as e:
            print(f"(could not read GoMotion credits: {e})")
    print("(ElevenLabs, music and other subscriptions are fixed monthly fees, not counted here.)")


def main():
    ap = argparse.ArgumentParser(description="The Untaken Map pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("find-topics"); s.add_argument("--count", type=int, default=10); s.add_argument("--focus", default="")
    sub.add_parser("topics")
    s = sub.add_parser("approve"); s.add_argument("id", type=int); s.add_argument("--title")
    s = sub.add_parser("reject"); s.add_argument("id", type=int)
    for name in ("write", "approve-script", "produce"):
        sub.add_parser(name).add_argument("slug")
    s = sub.add_parser("upload"); s.add_argument("slug"); s.add_argument("--schedule", action="store_true")
    s = sub.add_parser("make"); s.add_argument("title", nargs="+")
    s = sub.add_parser("revise"); s.add_argument("slug"); s.add_argument("--notes", required=True)
    for name in ("auto", "comments-draft", "comments-post", "list", "costs", "cleanup", "youtube-login", "check",
                 "competitors", "telegram-link", "bot"):
        sub.add_parser(name)
    a = ap.parse_args()

    actions = {
        "find-topics": lambda a: research.find_topics(a.count, a.focus),
        "topics": cmd_topics,
        "approve": cmd_approve,
        "reject": cmd_reject,
        "write": lambda a: script.run(Project(a.slug)),
        "approve-script": cmd_approve_script,
        "produce": cmd_produce,
        "upload": lambda a: youtube.upload(Project(a.slug), schedule=a.schedule),
        "auto": cmd_auto,
        "make": cmd_make,
        "comments-draft": lambda a: youtube.draft_replies(),
        "comments-post": lambda a: youtube.post_replies(),
        "list": cmd_list,
        "costs": cmd_costs,
        "cleanup": cmd_cleanup,
        "check": cmd_check,
        "youtube-login": lambda a: (youtube.service(), log("Logged in. secrets/token.json saved.")),
        "competitors": lambda a: print(competitors.report(competitors.refresh(), top=20)),
        "revise": lambda a: script.revise(Project(a.slug), a.notes),
        "telegram-link": lambda a: telegram.link(),
        "bot": lambda a: telegram.run_bot(),
    }
    # Jobs that usually run unattended report failures to your phone.
    unattended = {"find-topics", "write", "revise", "produce", "upload", "comments-draft"}
    try:
        actions[a.cmd](a)
    except ClaudeError as e:
        if a.cmd in unattended:
            telegram.error(a.cmd, e)
        sys.exit(f"Stopped: {e}")
    except SystemExit as e:
        if a.cmd in unattended and e.code not in (0, None):
            telegram.error(a.cmd, e.code)
        raise
    except Exception as e:
        if a.cmd in unattended:
            telegram.error(a.cmd, f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    main()
