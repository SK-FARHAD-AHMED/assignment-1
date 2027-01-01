"""STAGE 8 - Upload to YouTube (as PRIVATE) and handle comments.

The video is uploaded as private with captions and a thumbnail. You watch it
once in YouTube Studio and press Publish - that is your final approval.

Comments: Claude drafts replies into data/comment_drafts.json. You set
"approved": true on the ones you like (or edit the text), then run
`python run.py comments-post`.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from . import telegram
from .common import DATA, SECRETS, all_projects, Project, config, free_media, log, read_json, write_json
from .llm import ask
from .prompts import channel_brief

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",  # captions + comments
]
DRAFTS = DATA / "comment_drafts.json"


def service():
    token = SECRETS / "token.json"
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.exists() else None
    secret_used = False
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError:
                raise SystemExit("YouTube login expired. Redo the 1-minute login: ssh -L 8765:localhost:8765 "
                                 "root@YOUR_IP, then: cd the-untaken-map && rm secrets/token.json && "
                                 ".venv/bin/python run.py youtube-login") from None
        else:
            secret = SECRETS / "client_secret.json"
            if not secret.exists():
                raise SystemExit("Missing secrets/client_secret.json - see README step 5.")
            secret_used = True
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
                # Server with no browser: connect with `ssh -L 8765:localhost:8765 root@IP`
                # and open the printed link in your laptop's browser.
                creds = flow.run_local_server(
                    port=8765, open_browser=False,
                    authorization_prompt_message="\nOpen this link in your LAPTOP browser:\n\n{url}\n",
                    success_message="Done! You can close this tab and go back to the terminal.")
            else:
                creds = flow.run_local_server(port=0)
        SECRETS.mkdir(exist_ok=True)
        token.write_text(creds.to_json(), encoding="utf-8")
        os.chmod(token, 0o600)
        if not creds.refresh_token or not (SECRETS / "youtube_login_time").exists() or secret_used:
            telegram.mark_youtube_login()
    return build("youtube", "v3", credentials=creds)


def my_video_titles(limit: int = 500) -> list[str]:
    """Titles of every video already on YOUR channel (public, private and scheduled)."""
    yt = service()
    items = yt.channels().list(part="contentDetails", mine=True).execute().get("items", [])
    if not items:
        return []
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    titles, page = [], None
    while len(titles) < limit:
        resp = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=50,
                                       pageToken=page).execute()
        titles += [i["snippet"]["title"] for i in resp.get("items", [])]
        page = resp.get("nextPageToken")
        if not page:
            break
    return titles


def my_video_stats(limit: int = 200) -> list[dict]:
    """Views of every public video on YOUR channel, with views per day since it was published."""
    yt = service()
    items = yt.channels().list(part="contentDetails", mine=True).execute().get("items", [])
    if not items:
        return []
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, page = [], None
    while len(ids) < limit:
        resp = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50,
                                       pageToken=page).execute()
        ids += [i["contentDetails"]["videoId"] for i in resp.get("items", [])]
        page = resp.get("nextPageToken")
        if not page:
            break
    out, now = [], dt.datetime.now(dt.timezone.utc)
    for k in range(0, len(ids), 50):
        resp = yt.videos().list(part="snippet,statistics,status", id=",".join(ids[k:k + 50])).execute()
        for v in resp.get("items", []):
            if v["status"].get("privacyStatus") != "public":
                continue
            pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            days = max(1.0, (now - pub).total_seconds() / 86400)
            views = int(v["statistics"].get("viewCount", 0))
            out.append({"title": v["snippet"]["title"], "views": views, "days": round(days),
                        "per_day": round(views / days, 1)})
    return sorted(out, key=lambda x: -x["per_day"])


def next_slot() -> dt.datetime:
    """Next free daily publishing time (default 3 PM New York), one video per day."""
    yt_cfg = config().get("youtube", {})
    tz = ZoneInfo(yt_cfg.get("schedule_timezone", "America/New_York"))
    hh, mm = (int(x) for x in str(yt_cfg.get("schedule_time", "15:00")).split(":"))
    taken = {dt.datetime.fromisoformat(pp.status["publish_at"]).astimezone(tz).date()
             for pp in all_projects() if pp.status.get("publish_at")}
    now = dt.datetime.now(tz)
    day = now.date()
    while True:
        slot = dt.datetime.combine(day, dt.time(hh, mm), tzinfo=tz)
        if slot > now + dt.timedelta(hours=2) and day not in taken:
            return slot
        day += dt.timedelta(days=1)


def slot_text(slot: dt.datetime) -> str:
    return slot.strftime("%a %d %b, %I:%M %p ") + (slot.tzname() or "")


def upload(p: Project, schedule: bool = False) -> None:
    if p.status.get("youtube_id"):
        log(f"Already uploaded: https://youtu.be/{p.status['youtube_id']}")
        return
    yt_cfg = config()["youtube"]
    meta = read_json(p.path("metadata.json"))
    yt = service()
    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"],
            "tags": meta["tags"],
            "categoryId": yt_cfg["category_id"],
            "defaultLanguage": yt_cfg["default_language"],
            "defaultAudioLanguage": yt_cfg["default_language"],
        },
        "status": {
            "privacyStatus": "private",  # always private; you publish by hand
            "selfDeclaredMadeForKids": yt_cfg["made_for_kids"],
            "containsSyntheticMedia": yt_cfg["contains_synthetic_media"],
        },
    }
    slot = next_slot() if schedule else None
    if slot:
        # Private until this moment, then YouTube makes it public by itself.
        body["status"]["publishAt"] = slot.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        log(f"Uploading video, scheduled for {slot_text(slot)}...")
    else:
        log("Uploading video (private)...")
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(p.path("video.mp4")), chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            log(f"  {int(status.progress() * 100)}%")
    vid = resp["id"]
    p.set_status(youtube_id=vid)
    log(f"Uploaded: https://youtu.be/{vid}")
    scheduled = None
    if slot:
        if resp.get("status", {}).get("publishAt"):
            p.set_status(publish_at=slot.isoformat())
            scheduled = slot_text(slot)
            log(f"  scheduled: goes public {scheduled}")
        else:
            log("  YouTube did not accept the schedule - set it in YouTube Studio yourself.")
            scheduled = f"NOT SET - please schedule it in YouTube Studio for {slot_text(slot)}"

    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(p.path("thumbnail_1.jpg")))).execute()
        log("  thumbnail set (upload thumbnail_2/3 in Studio -> Test & Compare)")
    except HttpError as e:
        log(f"  thumbnail failed (is your channel phone-verified?): {e.reason}")
    if config().get("delete_after_upload", True):   # the video is safe on YouTube now
        try:
            log(f"  freed {free_media(p) / 1e9:.2f} GB on the server (video files deleted, scripts kept)")
        except OSError as e:
            log(f"  could not delete the video files: {e}")
    if not p.path("captions.srt").exists():  # GoMotion burns subtitles into the video
        log("NOW: open YouTube Studio, watch it once, then set it to Public (or schedule it).")
        log(f"Pinned comment idea: {meta['pinned_comment']}")
        telegram.send_uploaded(p, vid, meta.get("pinned_comment", ""), scheduled)
        return
    try:
        yt.captions().insert(
            part="snippet",
            body={"snippet": {"videoId": vid, "language": yt_cfg["default_language"], "name": "English"}},
            media_body=MediaFileUpload(str(p.path("captions.srt")), mimetype="application/octet-stream"),
        ).execute()
        log("  captions uploaded")
    except HttpError as e:
        log(f"  captions failed: {e.reason}")
    log("NOW: open YouTube Studio, watch it once, then set it to Public (or schedule it).")
    log(f"Pinned comment idea: {meta['pinned_comment']}")
    telegram.send_uploaded(p, vid, meta.get("pinned_comment", ""), scheduled)


# ---------------- comments ----------------

REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "replies": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "comment_id": {"type": "string"},
                    "kind": {"type": "string", "enum": ["simple", "question", "correction", "debate", "spam_or_abuse"]},
                    "reply": {"type": "string"},
                },
                "required": ["comment_id", "kind", "reply"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["replies"],
    "additionalProperties": False,
}


def draft_replies() -> None:
    yt = service()
    me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    drafts = read_json(DRAFTS, [])
    known = {d["comment_id"] for d in drafts}
    resp = yt.commentThreads().list(part="snippet", allThreadsRelatedToChannelId=me,
                                    maxResults=min(100, config()["comments"]["max_comments_per_run"]),
                                    order="time", textFormat="plainText").execute()
    fresh = []
    for th in resp.get("items", []):
        top = th["snippet"]["topLevelComment"]
        if top["id"] in known or th["snippet"]["totalReplyCount"] > 0:
            continue
        s = top["snippet"]
        if s.get("authorChannelId", {}).get("value") == me:
            continue
        fresh.append({"comment_id": top["id"], "video_id": th["snippet"]["videoId"],
                      "author": s["authorDisplayName"], "text": s["textDisplay"][:1500]})
    if not fresh:
        waiting = [(i, d) for i, d in enumerate(drafts)
                   if not d.get("posted") and not d.get("skipped") and not d.get("approved")]
        if waiting:
            log(f"No new comments; {len(waiting)} drafted replies still wait for you.")
            telegram.send_comments(waiting[-15:], "comments still waiting for your reply")
        else:
            log("No new comments to answer.")
            telegram.send("💬 No new comments to answer right now.")
        return

    listing = "\n".join(f"[{c['comment_id']}] {c['author']}: {c['text']}" for c in fresh)
    result = ask(
        f"""{channel_brief()}

You reply to YouTube comments as the channel. Friendly, short (1-3 sentences), human,
never defensive. Thank people who add facts. If someone points out a possible mistake,
thank them and say you'll check - never argue or invent facts. Ask a follow-up question
when it fits, to keep discussion going. For spam/abuse: kind="spam_or_abuse" and reply "".

COMMENTS:
{listing}""",
        effort=config()["claude"]["effort_light"],
        json_schema=REPLY_SCHEMA,
        max_tokens=16000,
        label="comment replies",
    )
    by_id = {c["comment_id"]: c for c in fresh}
    auto = config()["comments"]["auto_post_simple"]
    first_new = len(drafts)
    for r in result["replies"]:
        if r["comment_id"] not in by_id:
            continue
        drafts.append({**by_id[r["comment_id"]], "kind": r["kind"], "reply": r["reply"],
                       "approved": bool(auto and r["kind"] == "simple"), "posted": False})
    write_json(DRAFTS, drafts)
    log(f"Drafted {len(result['replies'])} replies -> {DRAFTS}")
    telegram.send_comments(list(enumerate(drafts))[first_new:])
    log('Set "approved": true on replies you want to send, then run: python run.py comments-post')


def _post(yt, d: dict) -> bool:
    try:
        yt.comments().insert(part="snippet", body={"snippet": {
            "parentId": d["comment_id"], "textOriginal": d["reply"]}}).execute()
        d["posted"] = True
        log(f"  replied to {d['author']}")
        return True
    except HttpError as e:
        log(f"  failed for {d['author']}: {e.reason}")
        return False


def post_replies() -> None:
    drafts = read_json(DRAFTS, [])
    todo = [d for d in drafts if d.get("approved") and not d.get("posted") and d.get("reply")]
    if not todo:
        log("Nothing approved to post.")
        return
    yt = service()
    for d in todo:
        _post(yt, d)
    write_json(DRAFTS, drafts)


def post_one(idx: int, text: str | None = None) -> None:
    """Post one drafted reply (used by the phone buttons). Optionally with your own text."""
    drafts = read_json(DRAFTS, [])
    d = drafts[idx]
    if d.get("posted"):
        raise SystemExit("Already posted.")
    if text:
        d["reply"] = text
    d["approved"] = True
    ok = _post(service(), d)
    write_json(DRAFTS, drafts)
    if not ok:
        raise SystemExit(f"YouTube refused the reply to {d['author']} (comment deleted?).")


def skip_one(idx: int) -> None:
    drafts = read_json(DRAFTS, [])
    drafts[idx]["skipped"] = True
    drafts[idx]["approved"] = False
    write_json(DRAFTS, drafts)
