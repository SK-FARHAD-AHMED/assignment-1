"""Phone approvals through Telegram.

The server sends you a message at every step that needs you, with buttons:
  new topic ideas      -> [Approve] [Reject]
  script written       -> script + fact-check files, [Approve script] [Ask for changes]
  video ready          -> thumbnails + title, [Upload to YouTube (private)]
  uploaded             -> link to YouTube Studio, where you watch it and press Publish
  new comments         -> drafted reply, [Post] [Edit] [Skip]
  something failed     -> what happened and what to do

Only YOUR Telegram account (TELEGRAM_CHAT_ID in .env) can control the bot;
messages from anyone else are ignored.

Setup:  python run.py telegram-link     The bot runs as a service:  python run.py bot
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

from .common import DATA, ROOT, SECRETS, Project, all_projects, config, log, read_json, write_json

STATE = DATA / "telegram_state.json"
LOGIN_TIME = SECRETS / "youtube_login_time"
esc = html.escape


def _token() -> str:
    return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


def _chat() -> str:
    return os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def enabled() -> bool:
    return bool(_token() and _chat())


def api(method: str, _timeout: float = 30, _files: dict | None = None, **params):
    url = f"https://api.telegram.org/bot{_token()}/{method}"
    try:
        if _files:
            data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}
            r = requests.post(url, data=data, files=_files, timeout=_timeout)
        else:
            r = requests.post(url, json=params, timeout=_timeout)
        body = r.json()
    except (requests.RequestException, ValueError) as e:
        # never let the URL (which contains the bot token) reach a log file
        raise RuntimeError(f"Telegram {method}: network problem ({type(e).__name__})") from None
    if not body.get("ok"):
        raise RuntimeError(f"Telegram {method}: {body.get('description', 'error')}")
    return body["result"]


def _keyboard(buttons):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in buttons or []]}


def send(text: str, buttons=None) -> None:
    """Send a message to your phone. Never raises: a Telegram hiccup must not stop a video."""
    if not enabled():
        return
    try:
        chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)] or [""]
        for i, chunk in enumerate(chunks):
            extra = {"reply_markup": _keyboard(buttons)} if buttons and i == len(chunks) - 1 else {}
            api("sendMessage", chat_id=_chat(), text=chunk, parse_mode="HTML",
                disable_web_page_preview=True, **extra)
    except Exception as e:
        log(f"(Telegram message not sent: {e})")


def send_file(path: Path, caption: str = "", photo: bool = False, buttons=None) -> None:
    if not enabled() or not path.exists():
        return
    try:
        extra = {"reply_markup": _keyboard(buttons)} if buttons else {}
        with open(path, "rb") as f:
            api("sendPhoto" if photo else "sendDocument", _timeout=120,
                _files={"photo" if photo else "document": (path.name, f)},
                chat_id=_chat(), caption=caption[:1000], parse_mode="HTML", **extra)
    except Exception as e:
        log(f"(Telegram file not sent: {e})")


def key(slug: str) -> str:
    """Short id for buttons (Telegram allows only 64 bytes of button data)."""
    return hashlib.md5(slug.encode()).hexdigest()[:10]


def find_project(k: str) -> Project:
    for p in all_projects():
        if key(p.slug) == k:
            return p
    raise SystemExit("That video no longer exists.")


# ---------------- notifications (called by the pipeline) ----------------

def send_topics(ideas: list[dict]) -> None:
    if not ideas:
        return
    send(f"🗺 <b>{len(ideas)} new topic ideas.</b> Approve the one you like - I write the script right away.")
    for t in ideas:
        send(f"<b>#{t['id']}  [{t['score']}/10]  {esc(t['title'])}</b>\n\n{esc(t['hook'])}\n\n"
             f"🗺 <i>{esc(t['map_angle'])}</i>",
             [[("✅ Approve", f"tp:{t['id']}"), ("❌ Reject", f"tr:{t['id']}")]])


def send_script(p: Project, verdict: str) -> None:
    from .script import word_count
    text = p.path("script.md").read_text(encoding="utf-8")
    words = word_count(text)
    chapters = [l[3:].strip() for l in text.splitlines() if l.startswith("## ")]
    t = p.topic
    fixed = p.status.get("auto_fixed", 0)
    send_file(p.path("script.md"), f"📜 Script: {esc(t['title'])}")
    send_file(p.path("factcheck.md"), "🔎 Fact-check report")
    send(f"📜 <b>Script ready:</b> {esc(t['title'])}\n\n"
         f"❓ <b>Question:</b> {esc(t.get('core_question', ''))}\n"
         f"💡 <b>The twist:</b> {esc(t.get('deeper_answer_hint', ''))}\n\n"
         f"<b>Chapters:</b>\n" + "\n".join(f"{i}. {esc(c)}" for i, c in enumerate(chapters, 1)) + "\n\n"
         f"📏 {words} words (~{words / 160:.0f} min)\n"
         f"🔎 Fact-check: <b>{esc(verdict)}</b>"
         + (f" (Claude already fixed the problems in {fixed} round{'s' if fixed > 1 else ''})" if fixed else "")
         + "\n\nSkim the script file above, then:",
         [[("✅ Approve script → make the video", f"sa:{key(p.slug)}")],
          [("✏️ Ask for changes", f"sc:{key(p.slug)}")]])


def send_produced(p: Project) -> None:
    from .youtube import next_slot, slot_text
    meta = read_json(p.path("metadata.json"), {})
    for i in (1, 2, 3):
        send_file(p.path(f"thumbnail_{i}.jpg"), f"Thumbnail {i}", photo=True)
    prompt = p.path("thumbnail_prompt.txt")
    if prompt.exists():
        send("🎨 <b>Prompt to make your own thumbnail in another app:</b>\n<pre>"
             + esc(prompt.read_text(encoding="utf-8")) + "</pre>")
    try:
        when = slot_text(next_slot())
    except Exception:
        when = "the next free day"
    send(f"🎬 <b>Video ready:</b> {esc(meta.get('title', p.topic['title']))}\n\n"
         f"Thumbnail 1 is used. You can add 2 and 3 in YouTube Studio → Test &amp; Compare.",
         [[(f"📅 Upload & schedule ({when})", f"us:{key(p.slug)}")],
          [("⬆️ Upload as private only", f"up:{key(p.slug)}")]])


def send_uploaded(p: Project, video_id: str, pinned: str = "", scheduled: str | None = None) -> None:
    head = (f"📅 <b>Uploaded and scheduled:</b> {esc(scheduled)}" if scheduled
            else "✅ <b>Uploaded as PRIVATE.</b> Watch it once, then set it to Public or schedule it.")
    send(f"{head}\n\nWatch it here (you can still change anything):\n"
         f"https://studio.youtube.com/video/{video_id}/edit\n\n"
         + (f"📌 Pinned comment idea:\n{esc(pinned)}" if pinned else ""))


def send_comments(drafts: list[tuple[int, dict]], title: str = "new comments") -> None:
    drafts = [(i, d) for i, d in drafts
              if not d.get("approved") and not d.get("posted") and not d.get("skipped")]
    if not drafts:
        return
    send(f"💬 <b>{len(drafts)} {esc(title)}</b>:")
    for i, d in drafts:
        if d.get("reply"):
            send(f"<b>{esc(d['author'])}:</b> {esc(d['text'][:600])}\n\n↪️ <i>{esc(d['reply'])}</i>",
                 [[("✅ Post", f"cp:{i}"), ("✏️ Edit", f"ce:{i}"), ("🗑 Skip", f"cs:{i}")]])
        else:
            send(f"<b>{esc(d['author'])}:</b> {esc(d['text'][:600])}\n\n"
                 "↪️ <i>No reply drafted (looked like spam or a jab). Tap Edit to write your own.</i>",
                 [[("✏️ Edit", f"ce:{i}"), ("🗑 Skip", f"cs:{i}")]])


def error(what: str, err) -> None:
    send(f"⚠️ <b>{esc(what)} stopped.</b>\n{esc(str(err))[:1500]}\n\n"
         "Nothing is lost and nothing is paid twice - fix the problem and it continues "
         "on the next automatic run.")


def mark_youtube_login() -> None:
    SECRETS.mkdir(exist_ok=True)
    LOGIN_TIME.write_text(dt.datetime.now().isoformat(timespec="seconds"))


# ---------------- the bot (runs all the time as a service) ----------------

HELP = """🤖 <b>The Untaken Map bot</b>
/status - every video and what it waits for
/find - research 10 new topic ideas
/make TITLE - make a video with your own title
/voice NAME - change the GoMotion narrator (e.g. /voice draco); /voice shows the current one
/find Cold War - ideas on a theme
/topics - show ideas waiting for you
/competitors - what works on similar channels
/credits - money spent this month + GoMotion credits
/check - test all connections
/update - install the newest version of the program
/run - continue the line now (after fixing a problem)
/comments - draft replies to new comments now
/cancel - cancel a pending edit"""


def _python() -> list[str]:
    return [sys.executable, str(ROOT / "run.py")]


def spawn(args: list[str]) -> None:
    """Start a long job in the background; it reports back here when done."""
    (ROOT / "logs").mkdir(exist_ok=True)
    out = open(ROOT / "logs" / "bot-tasks.log", "a")
    cmd = _python() + args
    if args == ["auto"]:
        cmd = ["flock", "-n", "/tmp/untaken-auto.lock"] + cmd
    subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)


def capture(args: list[str]) -> str:
    res = subprocess.run(_python() + args, cwd=ROOT, capture_output=True, text=True, timeout=180)
    return (res.stdout + res.stderr).strip() or "(no output)"


def status_text() -> str:
    lines = []
    for p in all_projects():
        st = p.status
        stage = ("✅ uploaded" if st.get("youtube_id") else
                 "⬆️ ready to upload" if st.get("produced") else
                 "🎬 video being made" if st.get("script_approved") else
                 "📜 WAITING FOR YOUR SCRIPT REVIEW" if st.get("script_ready") else
                 "✍️ script being written")
        lines.append(f"{stage}\n   {esc(p.topic['title'])}")
    return "\n".join(lines) or "No videos yet. Send /find to get topic ideas."


def _done(cq: dict, note: str) -> None:
    """Replace the buttons under a message with a short note, so nothing is tapped twice."""
    try:
        api("editMessageReplyMarkup", chat_id=cq["message"]["chat"]["id"],
            message_id=cq["message"]["message_id"], reply_markup=_keyboard([[(note, "noop")]]))
    except Exception:
        pass


def on_button(cq: dict, state: dict) -> None:
    from . import research, youtube
    kind, _, arg = cq.get("data", "").partition(":")
    try:
        api("answerCallbackQuery", callback_query_id=cq["id"])
    except Exception:
        pass
    if kind == "tp":
        p = research.approve_topic(int(arg))
        _done(cq, "✅ Approved")
        send(f"✅ Approved: <b>{esc(p.topic['title'])}</b>\nWriting the script now (about 15-30 min). "
             "I'll send it here.")
        spawn(["auto"])
    elif kind == "tr":
        research.reject_topic(int(arg))
        _done(cq, "❌ Rejected")
    elif kind == "sa":
        p = find_project(arg)
        if not p.status.get("script_approved"):
            p.set_status(script_approved=True)
        _done(cq, "✅ Script approved")
        send("🎬 Script approved. Ordering the video from GoMotion - it takes about 1-1.5 hours. "
             "I'll message you when it's ready.")
        spawn(["auto"])
    elif kind == "sc":
        p = find_project(arg)
        state["awaiting"] = {"what": "revise", "slug": p.slug}
        send("✏️ Type what you want changed, in normal words. For example:\n"
             "<i>Make the opening more dramatic, cut the chapter about X, explain Y more simply.</i>\n\n"
             "Send /cancel to stop.")
    elif kind == "up":
        p = find_project(arg)
        _done(cq, "⬆️ Uploading...")
        send("⬆️ Uploading to YouTube as private... (a few minutes)")
        spawn(["upload", p.slug])
    elif kind == "us":
        p = find_project(arg)
        _done(cq, "📅 Uploading and scheduling...")
        send("📅 Uploading and scheduling... (a few minutes)")
        spawn(["upload", p.slug, "--schedule"])
    elif kind in ("cp", "cs", "ce"):
        i = int(arg)
        if kind == "cp":
            youtube.post_one(i)
            _done(cq, "✅ Posted")
        elif kind == "cs":
            youtube.skip_one(i)
            _done(cq, "🗑 Skipped")
        else:
            state["awaiting"] = {"what": "comment", "idx": i}
            send("✏️ Type the reply exactly as you want it posted. /cancel to stop.")


def set_voice(name: str) -> str:
    """Change gomotion.voice in config.yaml (keeps everything else, makes a backup first)."""
    import re
    import shutil
    from . import gomotion
    cfg_file = ROOT / "config.yaml"
    current = config()["gomotion"].get("voice", "")
    sample = "https://static-files.lumenon.ai/vega-samples/{}.mp3"
    if not name:
        return (f"🎙 Current voice: <b>{esc(current)}</b>\nListen: {sample.format(current)}\n"
                "Change it with e.g. /voice draco")
    try:
        voices = {v["id"]: v for v in gomotion.call("list_voices", {"lang": "en"}).get("voices", [])}
    except Exception as e:
        return f"⚠️ Could not reach GoMotion to check the voice: {esc(str(e))[:200]}"
    if name not in voices:
        return "⚠️ No voice called <b>{}</b>. Choose one of:\n{}".format(esc(name), ", ".join(sorted(voices)))
    lines = cfg_file.read_text(encoding="utf-8").splitlines(keepends=True)
    in_block, done = False, False
    for i, line in enumerate(lines):
        if re.match(r"^gomotion:\s*$", line):
            in_block = True
        elif in_block and re.match(r"^\S", line):
            break
        elif in_block and re.match(r"^\s+voice:", line):
            indent = re.match(r"^(\s+)", line).group(1)
            lines[i] = f'{indent}voice: "{name}"\n'
            done = True
            break
    if not done:
        return "⚠️ Could not find the voice setting in config.yaml - nothing changed."
    shutil.copy(cfg_file, cfg_file.with_name("config.yaml.bak"))
    cfg_file.write_text("".join(lines), encoding="utf-8")
    config()["gomotion"]["voice"] = name
    v = voices[name]
    return (f"✅ Voice changed to <b>{esc(v.get('name', name))}</b> ({esc(v.get('gender', ''))}, "
            f"{esc(v.get('region', ''))}).\nListen: {sample.format(name)}\n"
            "Used for every new video from now on (videos already sent to GoMotion keep their voice).")


def on_text(text: str, state: dict) -> None:
    from . import competitors, research, youtube
    cmd, _, rest = text.strip().partition(" ")
    cmd = cmd.lower().split("@")[0]
    waiting = state.get("awaiting")
    if cmd == "/cancel":
        state.pop("awaiting", None)
        send("Cancelled.")
    elif cmd in ("/start", "/help"):
        send(HELP)
    elif cmd == "/status":
        send(status_text())
        from .script import verdict
        for p in all_projects():  # re-send the buttons for anything waiting on you
            st = p.status
            if st.get("script_ready") and not st.get("script_approved") and p.path("factcheck.md").exists():
                send_script(p, verdict(p.path("factcheck.md").read_text(encoding="utf-8")))
            elif st.get("produced") and not st.get("youtube_id"):
                send_produced(p)
    elif cmd == "/find":
        send("🔎 Researching competitors and topics... about 5-10 minutes.")
        spawn(["find-topics"] + (["--focus", rest] if rest else []))
    elif cmd == "/make":
        if not rest:
            send("Send the title after /make, e.g.\n/make Why Cuba Never Took Guantanamo Back From America")
        else:
            send(f"🔎 Researching <b>{esc(rest)}</b>... the script comes to you for approval.")
            spawn(["make"] + rest.split())
    elif cmd == "/voice":
        send(set_voice(rest.strip().lower()))
    elif cmd == "/topics":
        pending = [t for t in research.load_topics() if t["status"] == "pending"]
        send_topics(pending) if pending else send("No ideas waiting. Send /find.")
    elif cmd == "/competitors":
        send(f"<pre>{esc(competitors.report(competitors.load(fresh=False)))}</pre>")
    elif cmd == "/credits":
        send(f"<pre>{esc(capture(['costs']))}</pre>")
    elif cmd == "/comments":
        send("💬 Reading new comments and drafting replies... (1-2 minutes)")
        spawn(["comments-draft"])
    elif cmd == "/run":
        send("▶️ Restarting the line now: writing waiting scripts and making approved videos.")
        spawn(["auto"])
    elif cmd == "/update":
        send("⬇️ Downloading the newest version of the program... (1-2 minutes)")
        (ROOT / "logs").mkdir(exist_ok=True)
        subprocess.Popen(["bash", str(ROOT / "update.sh")], cwd=ROOT, start_new_session=True,
                         stdout=open(ROOT / "logs" / "update.log", "a"), stderr=subprocess.STDOUT)
    elif cmd == "/check":
        send(f"<pre>{esc(capture(['check']))}</pre>")
    elif waiting and not text.startswith("/"):
        state.pop("awaiting")
        if waiting["what"] == "revise":
            send("✍️ Rewriting the script with your notes, then fact-checking again (about 10-20 min)...")
            spawn(["revise", waiting["slug"], "--notes", text])
        elif waiting["what"] == "comment":
            youtube.post_one(waiting["idx"], text=text)
            send("✅ Reply posted.")
    else:
        send(HELP)


def daily_checks(state: dict) -> None:
    today = dt.date.today().isoformat()
    if state.get("daily") == today:
        return
    state["daily"] = today
    days = int(config().get("youtube", {}).get("login_expires_days", 7) or 0)
    if days and (SECRETS / "token.json").exists():
        if not LOGIN_TIME.exists():
            mark_youtube_login()
        age = (dt.datetime.now() - dt.datetime.fromisoformat(LOGIN_TIME.read_text().strip())).days
        if age >= days - 1:
            send("🔑 <b>YouTube login expires soon</b> (Google test apps need a fresh login every "
                 f"{days} days). On your laptop:\n<pre>ssh -L 8765:localhost:8765 root@YOUR_IP\n"
                 "cd the-untaken-map\nrm secrets/token.json\n.venv/bin/python run.py youtube-login</pre>\n"
                 "Open the link it prints and click Continue.")


def run_bot() -> None:
    if not _token():
        raise SystemExit("TELEGRAM_BOT_TOKEN is empty in .env")
    if not _chat():
        raise SystemExit("Not linked yet. Run: .venv/bin/python run.py telegram-link")
    state = read_json(STATE, {})
    log("Telegram bot running. Stop with Ctrl+C.")
    while True:
        try:
            updates = api("getUpdates", _timeout=70, offset=state.get("offset", 0), timeout=50,
                          allowed_updates=["message", "callback_query"])
        except Exception as e:
            log(f"(waiting for Telegram: {e})")
            time.sleep(15)
            continue
        for u in updates:
            state["offset"] = u["update_id"] + 1
            write_json(STATE, state)  # saved first: a crash never repeats an action
            cq, msg = u.get("callback_query"), u.get("message")
            chat = str((cq or {}).get("message", {}).get("chat", {}).get("id") or
                       (msg or {}).get("chat", {}).get("id", ""))
            if chat != _chat():
                continue  # not you - ignore silently
            try:
                if cq:
                    on_button(cq, state)
                elif msg and msg.get("text"):
                    on_text(msg["text"], state)
            except (Exception, SystemExit) as e:
                send(f"⚠️ {esc(str(e))[:1000]}")
            write_json(STATE, state)
        daily_checks(state)
        write_json(STATE, state)


def link() -> None:
    """Connect YOUR Telegram account. You send the bot a one-time code shown only on
    this screen, so nobody else can link themselves - even if they find the bot."""
    import secrets as _secrets
    if not _token():
        raise SystemExit("First put TELEGRAM_BOT_TOKEN=... in .env (nano .env)")
    me = api("getMe")
    code = f"{_secrets.randbelow(10**6):06d}"
    api("deleteWebhook")
    old = api("getUpdates", timeout=0)  # skip anything sent before now
    offset = old[-1]["update_id"] + 1 if old else 0
    print(f"\nYour bot is @{me['username']}.\nOn your phone: open Telegram, search @{me['username']},"
          f" tap START, then send this code:\n\n    {code}\n\nWaiting up to 5 minutes...\n", flush=True)
    deadline = time.time() + 300
    while time.time() < deadline:
        for u in api("getUpdates", _timeout=40, offset=offset, timeout=25, allowed_updates=["message"]):
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            if msg.get("chat", {}).get("type") != "private":
                continue
            if (msg.get("text") or "").strip() != code:
                try:
                    api("sendMessage", chat_id=msg["chat"]["id"],
                        text="Send the 6-digit code shown on the server screen.")
                except Exception:
                    pass
                continue
            chat, who = msg["chat"]["id"], msg["from"]
            env = ROOT / ".env"
            lines = [l for l in env.read_text(encoding="utf-8").splitlines() if not l.startswith("TELEGRAM_CHAT_ID=")]
            env.write_text("\n".join(lines + [f"TELEGRAM_CHAT_ID={chat}"]) + "\n", encoding="utf-8")
            os.chmod(env, 0o600)
            os.environ["TELEGRAM_CHAT_ID"] = str(chat)
            api("getUpdates", offset=offset, timeout=0)  # mark as read
            write_json(STATE, {"offset": offset})
            name = f"{who.get('first_name', '')} {who.get('last_name', '')}".strip()
            print(f"Linked to Telegram user: {name} (@{who.get('username', '-')})")
            send(f"✅ Linked! This bot now answers only you, {esc(name)}.\n\n{HELP}")
            return
    raise SystemExit("The code did not arrive in time. Run this command again.")
