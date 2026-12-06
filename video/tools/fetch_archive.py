#!/usr/bin/env python3
"""Download the public-domain archive photos and film used in the video from Wikimedia Commons.

Reads tools/archive_files.json ({key: {"title": "File:...", "kind": "photo"|"video"}}), refuses anything
whose Commons licence is not public domain, and writes public/archive/<key>.<ext> plus
public/archive/credits.json (title, licence, author, source page) for the end credits.

    python3 fetch_archive.py VIDEO_DIR
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "UntakenMapVideoBuilder/1.0 (documentary; public-domain archive use)"}
API = "https://commons.wikimedia.org/w/api.php"


class RateLimited(Exception):
    pass


def fetch(url, binary=False, attempts=8):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read() if binary else json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            wait = min(int(e.headers.get("Retry-After") or 30), 660) + 2
            print(f"  waiting {wait}s (HTTP {e.code})", flush=True)
            time.sleep(wait)
        except urllib.error.URLError as e:
            print(f"  connection failed ({e.reason}); retrying in 30s", flush=True)
            time.sleep(30)
    raise RateLimited(url)


def main():
    video_dir = sys.argv[1]
    files = json.load(open(os.path.join(video_dir, "tools", "archive_files.json")))
    out_dir = os.path.join(video_dir, "public", "archive")
    os.makedirs(out_dir, exist_ok=True)
    credits_path = os.path.join(out_dir, "credits.json")
    credits = json.load(open(credits_path)) if os.path.exists(credits_path) else {}
    for key, f in files.items():
        if key in credits and any(n.startswith(key + ".") for n in os.listdir(out_dir)):
            continue
        q = {"action": "query", "format": "json", "titles": f["title"], "prop": "imageinfo",
             "iiprop": "url|extmetadata|size", "iiurlwidth": 1280,
             "iiextmetadatafilter": "LicenseShortName|Artist|Credit|DateTimeOriginal"}
        page = next(iter(fetch(API + "?" + urllib.parse.urlencode(q))["query"]["pages"].values()))
        if "imageinfo" not in page:
            print(f"MISSING {key}: {f['title']}"); continue
        ii = page["imageinfo"][0]; m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if "public domain" not in lic.lower() and not lic.upper().startswith("PD"):
            print(f"SKIP {key}: licence {lic!r}"); continue
        if f["kind"] == "photo":
            url = ii.get("thumburl") or ii["url"]
            if "/thumb/" not in url:
                # Small originals are heavily rate-limited; ask for the largest standard thumbnail below full size.
                step = next((w for w in (960, 500, 330, 250) if w < ii.get("width", 0)), None)
                if step:
                    q2 = dict(q, iiurlwidth=step)
                    ii2 = next(iter(fetch(API + "?" + urllib.parse.urlencode(q2))["query"]["pages"].values()))["imageinfo"][0]
                    url = ii2.get("thumburl") or url
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
            try:
                # Unscaled originals carry a 10-minute Retry-After; try twice, then move on to the next file.
                data = fetch(url, binary=True, attempts=8 if "/thumb/" in url else 2)
            except RateLimited:
                print(f"RATELIM {key}: skipped for now", flush=True); continue
        else:
            q3 = {"action": "query", "format": "json", "titles": f["title"], "prop": "videoinfo", "viprop": "derivatives"}
            vi = next(iter(fetch(API + "?" + urllib.parse.urlencode(q3))["query"]["pages"].values()))["videoinfo"][0]
            # Prefer the largest WebM transcode no taller than 720p.
            ders = sorted((d for d in vi.get("derivatives", []) if "webm" in d.get("type", "") and 0 < int(d.get("height") or 0) <= 720),
                          key=lambda d: -int(d["height"]))
            data, ext = None, ".webm"
            for d in ders:
                try:
                    data = fetch(d["src"], binary=True); break
                except (urllib.error.HTTPError, RateLimited):
                    continue
            if data is None:
                print(f"NO TRANSCODE {key}"); continue
        open(os.path.join(out_dir, key + ext), "wb").write(data)
        import re
        strip = lambda s: re.sub(r"<[^>]+>", "", s or "").strip()
        credits[key] = {"title": f["title"][5:], "licence": lic, "author": strip(m.get("Artist", {}).get("value")),
                        "credit": strip(m.get("Credit", {}).get("value")), "page": page.get("canonicalurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(f['title'])}",
                        "file": key + ext}
        json.dump(credits, open(credits_path, "w"), indent=1, ensure_ascii=False)
        print(flush=True) if False else print(f"ok {key:14} {len(data)/1e6:6.1f}MB  {lic}")
        time.sleep(4)


if __name__ == "__main__":
    main()
