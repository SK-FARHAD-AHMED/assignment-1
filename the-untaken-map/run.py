"""The Untaken Map - control panel.

  python run.py find-topics [--count 10] [--focus "Cold War"]   STAGE 1  Claude finds ideas
  python run.py topics                                         list pending ideas
  python run.py approve <id> [--title "Better title"]         STAGE 2  YOU pick a topic
  python run.py reject <id>
  python run.py write <slug>                                   STAGE 3  research + script + fact-check
  python run.py approve-script <slug>                          YOU approve the script
  python run.py produce <slug>                                 STAGES 4-7 voice, visuals, edit, thumbnails
  python run.py upload <slug>                                  STAGE 8  upload as PRIVATE
  python run.py auto                                           do every step that needs no approval
  python run.py comments-draft | comments-post                 comment replies
  python run.py list                                           all videos and their status
  python run.py costs                                          spend this month + GoMotion credits
  python run.py cleanup                                        delete video files already uploaded
  python run.py youtube-login                                  one-time YouTube login (see README-SERVER step 7)
  python run.py check                                          test all keys and connections
"""
from __future__ import annotations

import argparse
import sys

from pipeline import assemble, gomotion, package, research, script, visuals, voice, youtube
from pipeline.common import Project, all_projects, config, log, month_spend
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
    topics = research.load_topics()
    t = next((t for t in topics if t["id"] == a.id), None)
    if not t:
        sys.exit(f"No topic #{a.id}")
    if a.title:
        t["title"] = a.title
    t["status"] = "approved"
    research.save_topics(topics)
    p = Project.create(t)
    log(f"Approved. Project folder: {p.dir}")
    log(f"Next: python run.py write {p.slug}   (or let `auto` do it)")


def cmd_reject(a):
    topics = research.load_topics()
    for t in topics:
        if t["id"] == a.id:
            t["status"] = "rejected"
    research.save_topics(topics)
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
    else:
        voice.run(p)
        visuals.run(p)
        assemble.run(p)
    package.run(p)
    log(f"Ready for upload: python run.py upload {p.slug}")


def cmd_auto(_):
    """Safe to run on a schedule: never skips a human approval step."""
    for p in all_projects():
        st = p.status
        try:
            if not st.get("script_ready"):
                log(f"== {p.slug}: writing script")
                script.run(p)
            elif st.get("script_approved") and not st.get("produced"):
                log(f"== {p.slug}: producing video")
                cmd_produce(argparse.Namespace(slug=p.slug))
        except (ClaudeError, RuntimeError, SystemExit) as e:
            log(f"!! {p.slug} failed: {e}")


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
    print(f"Claude key   {mask(os.environ.get('ANTHROPIC_API_KEY'))}", end="  ")
    import anthropic
    if not os.environ.get("ANTHROPIC_API_KEY"):
        ok = False; print("FAIL (ANTHROPIC_API_KEY is empty in .env)")
    else:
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
    for name in ("write", "approve-script", "produce", "upload"):
        sub.add_parser(name).add_argument("slug")
    for name in ("auto", "comments-draft", "comments-post", "list", "costs", "cleanup", "youtube-login", "check"):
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
        "upload": lambda a: youtube.upload(Project(a.slug)),
        "auto": cmd_auto,
        "comments-draft": lambda a: youtube.draft_replies(),
        "comments-post": lambda a: youtube.post_replies(),
        "list": cmd_list,
        "costs": cmd_costs,
        "cleanup": cmd_cleanup,
        "check": cmd_check,
        "youtube-login": lambda a: (youtube.service(), log("Logged in. secrets/token.json saved.")),
    }
    try:
        actions[a.cmd](a)
    except ClaudeError as e:
        sys.exit(f"Stopped: {e}")


if __name__ == "__main__":
    main()
