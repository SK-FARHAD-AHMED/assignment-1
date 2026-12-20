"""Find and download archival images from Wikimedia Commons.

  python3 source_images.py search "Nikola Tesla portrait" "Wardenclyffe Tower" [--n 8]
      -> numbered results with size + licence, saved to search_results.json
  python3 source_images.py fetch PROJECT want.json
      -> want.json = {"key": "Exact File Title.jpg", ...}; saves PROJECT/img/<key>.jpg
         (1800px, converted to RGB JPEG) and appends PROJECT/credits.json
  python3 source_images.py sheet PROJECT
      -> PROJECT/sources_sheet.jpg contact sheet of every image with its key

Prefer "Public domain" / "CC0". CC BY / CC BY-SA are usable only with credit in the video
description (credits.json has everything needed). Wikimedia rate-limits: the script backs off
on HTTP 429 and sleeps between requests. If every request fails (HTTP 000/403), this shell has
no route to wikimedia.org: run the script from a shell that does.
"""
import json, os, sys, time, io, urllib.parse, urllib.request, urllib.error

UA = {"User-Agent": "CinematicDocumentarySkill/1.0 (archival image research)"}
API = "https://commons.wikimedia.org/w/api.php?"

def get(url, tries=6):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(8 * (i + 1)); continue
            raise

def search(queries, n=8):
    res = {}
    for q in queries:
        url = API + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
              "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n,
              "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1800})
        r = json.loads(get(url))
        pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        out = []
        for p in pages:
            ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
            out.append(dict(title=p["title"][5:], w=ii["width"], h=ii["height"],
                            license=m.get("LicenseShortName", {}).get("value", ""),
                            date=m.get("DateTimeOriginal", {}).get("value", "")[:40],
                            desc=m.get("ImageDescription", {}).get("value", "")[:160]))
        res[q] = out
        print("##", q)
        for i, t in enumerate(out):
            print(f"  {i}. {t['title'][:80]}  {t['w']}x{t['h']}  | {t['license']}  | {t['date']}")
        time.sleep(5)
    old = json.load(open("search_results.json")) if os.path.exists("search_results.json") else {}
    old.update(res); json.dump(old, open("search_results.json", "w"), indent=1)

def fetch(project, want_path):
    from PIL import Image
    want = json.load(open(want_path))
    imgdir = os.path.join(project, "img"); os.makedirs(imgdir, exist_ok=True)
    cpath = os.path.join(project, "credits.json")
    credits = json.load(open(cpath)) if os.path.exists(cpath) else []
    for key, title in want.items():
        dst = os.path.join(imgdir, key + ".jpg")
        if os.path.exists(dst): print("skip", key); continue
        url = API + urllib.parse.urlencode({"action": "query", "format": "json", "titles": "File:" + title,
              "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1800})
        page = list(json.loads(get(url))["query"]["pages"].values())[0]
        if "imageinfo" not in page: print("MISSING", key, title); continue
        ii = page["imageinfo"][0]; m = ii.get("extmetadata", {})
        data = get(ii.get("thumburl") or ii["url"])
        im = Image.open(io.BytesIO(data)); im.seek(0); im = im.convert("RGB")
        im.save(dst, quality=94)
        credits = [c for c in credits if c["key"] != key]
        credits.append(dict(key=key, file=title, license=m.get("LicenseShortName", {}).get("value", ""),
                            artist=m.get("Artist", {}).get("value", "")[:200], source=ii["descriptionurl"]))
        print("ok", key, im.size, credits[-1]["license"])
        time.sleep(3)
    json.dump(credits, open(cpath, "w"), indent=1)

def sheet(project):
    from PIL import Image, ImageDraw
    imgdir = os.path.join(project, "img")
    keys = sorted(f[:-4] for f in os.listdir(imgdir) if f.endswith(".jpg"))
    cols = 5; rows = (len(keys) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 320, rows * 340), "black"); d = ImageDraw.Draw(sh)
    for i, k in enumerate(keys):
        im = Image.open(os.path.join(imgdir, k + ".jpg")); w, h = im.size; im.thumbnail((310, 300))
        x, y = (i % cols) * 320, (i // cols) * 340
        sh.paste(im, (x + 5, y + 5)); d.text((x + 6, y + 310), f"{k}  {w}x{h}", fill=(255, 220, 0))
    out = os.path.join(project, "sources_sheet.jpg"); sh.save(out); print(out)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "search":
        args = sys.argv[2:]; n = 8
        if "--n" in args: i = args.index("--n"); n = int(args[i + 1]); args = args[:i] + args[i + 2:]
        search(args, n)
    elif cmd == "fetch": fetch(sys.argv[2], sys.argv[3])
    elif cmd == "sheet": sheet(sys.argv[2])
    else: print(__doc__)
