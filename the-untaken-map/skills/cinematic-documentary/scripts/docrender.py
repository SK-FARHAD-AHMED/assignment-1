"""Cinematic documentary renderer: archival scrapbook + map explainer styles.
Usage:
  python3 docrender.py PROJECT/shots.json PROJECT/video_noaudio.mp4
  python3 docrender.py PROJECT/shots.json PROJECT/preview.jpg --preview 1.0,4.5,9.0
Photos are read from PROJECT/img/<key>.jpg (or "img_dir" in shots.json).
Env: START/END (seconds) render a slice, PROCS = worker processes.
"""
import json, math, os, sys, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance, ImageChops

W, H, FPS = 1920, 1080, 30
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(SKILL, "assets", "fonts")
MAPDIR = os.environ.get("DOC_MAP_DIR", os.path.join(SKILL, "assets", "map"))
IMGDIR = os.environ.get("DOC_IMG_DIR", "img")
RED = (198, 47, 42)
ORANGE = (240, 138, 36)
YELLOW = (255, 206, 58)
PAPER = (238, 234, 224)

# ---------------------------------------------------------------- helpers
def clamp01(x): return max(0.0, min(1.0, x))
def eout(x): x = clamp01(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp01(x); return x * x * (3 - 2 * x)
def prog(t, a, d): return clamp01((t - a) / d) if d > 0 else (1.0 if t >= a else 0.0)
def lerp(a, b, k): return a + (b - a) * k

_fc = {}
def font(name, size, wght=None):
    key = (name, size, wght)
    if key not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, name), size)
        if wght is not None:
            try: f.set_variation_by_axes([wght])
            except Exception: pass
        _fc[key] = f
    return _fc[key]

F_TAG = lambda: font("CourierPrime-Bold.ttf", 40)
F_LABEL = lambda: font("CourierPrime-Bold.ttf", 26)
F_SUB = lambda: font("CourierPrime-Regular.ttf", 40)
F_YEAR = lambda: font("Oswald.ttf", 150, 500)
F_HEAD = lambda: font("Oswald.ttf", 128, 600)
F_TITLE = lambda: font("Oswald.ttf", 176, 600)
F_MAP = lambda: font("Montserrat-Variable.ttf", 40, 800)
F_MAPSUB = lambda: font("Montserrat-Variable.ttf", 22, 600)
F_DATE = lambda: font("CourierPrime-Bold.ttf", 112)

def text_tracked(draw, xy, text, fnt, fill, tracking=0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += fnt.getlength(ch) + tracking
    return x

def tracked_width(text, fnt, tracking=0):
    return sum(fnt.getlength(c) for c in text) + tracking * max(0, len(text) - 1)

# ---------------------------------------------------------------- photos
_img = {}
def photo(key, mode="bw"):
    k = (key, mode)
    if k not in _img:
        im = Image.open(os.path.join(IMGDIR, key + ".jpg")).convert("RGB")
        g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
        if mode == "sepia":
            im = ImageOps.colorize(g, black=(22, 17, 12), white=(244, 234, 214), mid=(128, 110, 88))
        else:
            im = ImageOps.colorize(g, black=(12, 12, 12), white=(236, 236, 232))
        _img[k] = im
    return _img[k]

def cover(im, w, h, fx=0.5, fy=0.5):
    s = max(w / im.width, h / im.height)
    nw, nh = int(im.width * s + 0.5), int(im.height * s + 0.5)
    r = im.resize((nw, nh), Image.LANCZOS)
    x = int((nw - w) * fx); y = int((nh - h) * fy)
    return r.crop((x, y, x + w, y + h))

_pol = {}
def polaroid(key, w, aspect, fy=0.4, tape=True, mode="bw", border=PAPER, bw_frac=0.035):
    k = (key, w, aspect, fy, tape, mode, border, bw_frac)
    if k in _pol: return _pol[k]
    b = int(w * bw_frac)
    iw = w - 2 * b; ih = int(iw / aspect)
    ph = cover(photo(key, mode), iw, ih, 0.5, fy)
    oh = ih + 2 * b
    pad = 40
    card = Image.new("RGBA", (w + 2 * pad, oh + 2 * pad), (0, 0, 0, 0))
    # shadow
    sh = Image.new("L", card.size, 0)
    ImageDraw.Draw(sh).rectangle([pad + 6, pad + 12, pad + w + 6, pad + oh + 12], fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    card.paste((0, 0, 0, 255), (0, 0), sh)
    face = Image.new("RGB", (w, oh), border)
    n = (np.random.default_rng(w).normal(0, 6, (oh, w, 1))).astype(np.int16)
    face = Image.fromarray(np.clip(np.asarray(face, np.int16) + n, 0, 255).astype(np.uint8))
    face.paste(ph, (b, b))
    card.paste(face, (pad, pad))
    if tape:
        tw, th = int(w * 0.28), int(w * 0.07)
        t = Image.new("RGBA", (tw, th), (214, 196, 150, 200))
        tn = np.asarray(t).copy(); tn[..., 3] = np.clip(tn[..., 3].astype(int) + np.random.default_rng(1).integers(-30, 20, tn.shape[:2]), 0, 255)
        t = Image.fromarray(tn).rotate(-3, expand=True, resample=Image.BICUBIC)
        card.alpha_composite(t, (pad + w // 2 - t.width // 2, max(0, pad - th // 2)))
    _pol[k] = card
    return card

# ---------------------------------------------------------------- backgrounds
_bg = {}
def bg_dark():
    if "dark" in _bg: return _bg["dark"]
    rng = np.random.default_rng(7)
    base = np.full((H, W, 3), 27, np.float32)
    lo = rng.normal(0, 1, (H // 24, W // 24)).astype(np.float32)
    lo = np.asarray(Image.fromarray(lo).resize((W, H), Image.BICUBIC))
    base += lo[..., None] * 5 + rng.normal(0, 4, (H, W, 1))
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    # film strip band
    strip = Image.new("RGBA", (2600, 170), (14, 14, 14, 235))
    d = ImageDraw.Draw(strip)
    for x in range(0, 2600, 46):
        d.rectangle([x, 12, x + 24, 30], fill=(40, 40, 40, 255)); d.rectangle([x, 140, x + 24, 158], fill=(40, 40, 40, 255))
    strip = strip.rotate(-11, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(strip, (-300, 520))
    # torn kraft paper corner
    kr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pts = [(W, 0), (W - 520, 0)]
    r2 = random.Random(3)
    for i in range(16):
        y = i * 26; pts.append((W - 520 + i * 14 + r2.randint(-10, 10), y))
    pts += [(W, 420)]
    ImageDraw.Draw(kr).polygon(pts, fill=(176, 134, 82, 255))
    kn = np.asarray(kr).astype(np.int16); m = kn[..., 3] > 0
    kn[m, :3] += rng.normal(0, 10, (m.sum(), 1)).astype(np.int16)
    kr = Image.fromarray(np.clip(kn, 0, 255).astype(np.uint8))
    im.alpha_composite(kr)
    _bg["dark"] = im.convert("RGB")
    return _bg["dark"]

def bg_blur(key, dark=0.55, mode="bw"):
    k = ("blur", key, dark, mode)
    if k not in _bg:
        im = cover(photo(key, mode), int(W * 1.2), int(H * 1.2))
        im = im.filter(ImageFilter.GaussianBlur(5))
        im = ImageEnhance.Brightness(im).enhance(dark)
        _bg[k] = im
    return _bg[k]

# ---------------------------------------------------------------- overlays
def draw_tags(canvas, tags, t, origin, dark_text=False):
    d = ImageDraw.Draw(canvas)
    x0, y0 = origin
    f = F_TAG()
    for i, tg in enumerate(tags):
        if t < tg["at"]: continue
        y = y0 + i * 68
        full = f.getlength(tg["text"]) + 32
        k = eout(prog(t, tg["at"], 0.2))
        d.rectangle([x0, y, x0 + int(full * k), y + 56], fill=tg.get("color", RED))
        n = int(max(0, t - tg["at"] - 0.08) * 32)
        d.text((x0 + 16, y + 6), tg["text"][:n], font=f, fill=(250, 246, 238))

def draw_year(canvas, yr, t, pos):
    if t < yr["at"]: return
    d = ImageDraw.Draw(canvas)
    n = min(len(yr["text"]), int((t - yr["at"]) / 0.09) + 1)
    s = yr["text"][:n]
    x, y = pos
    d.text((x + 4, y + 5), s, font=F_YEAR(), fill=(0, 0, 0))
    d.text((x, y), s, font=F_YEAR(), fill=yr.get("color", (246, 244, 238)))

def draw_headline(canvas, hd, t):
    if t < hd["at"]: return
    d = ImageDraw.Draw(canvas)
    x, y = hd["pos"]
    sz = hd.get("size", 128)
    f = font("Oswald.ttf", sz, 600)
    for i, line in enumerate(hd["lines"]):
        k = eout(prog(t, hd["at"] + i * 0.12, 0.45))
        if k <= 0: continue
        col = tuple(int(c * k) for c in hd.get("color", (240, 238, 232)))
        d.text((x + (1 - k) * 60 + 5, y + i * sz * 1.03 + 6), line, font=f, fill=(0, 0, 0))
        d.text((x + (1 - k) * 60, y + i * sz * 1.03), line, font=f, fill=col)

def draw_label(canvas, text, t, at, xy, rot=0):
    if t < at: return
    f = F_LABEL()
    n = int((t - at) * 30) + 1
    s = text[:n]
    w = int(f.getlength(text)) + 30
    lab = Image.new("RGBA", (w, 46), (0, 0, 0, 0))
    ImageDraw.Draw(lab).rectangle([0, 0, w, 46], fill=(196, 160, 104, 245))
    ImageDraw.Draw(lab).text((15, 7), s, font=f, fill=(40, 28, 16))
    lab = lab.rotate(rot, expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(lab, (int(xy[0] - lab.width / 2), int(xy[1])))

def draw_stamp(canvas, st, t):
    if t < st["at"]: return
    k = prog(t, st["at"], 0.25)
    s = 1.8 - 0.8 * eout(k)
    f = font("Oswald.ttf", int(150 * s), 700)
    txt = st["text"]
    tw = int(f.getlength(txt)) + 60; th = int(220 * s)
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, tw - 4, th - 4], outline=RED + (230,), width=max(4, int(8 * s)))
    d.text((tw / 2, th / 2), txt, font=f, fill=RED + (235,), anchor="mm")
    im = im.rotate(-8, expand=True, resample=Image.BICUBIC)
    a = np.asarray(im).copy(); a[..., 3] = (a[..., 3] * min(1, k * 3)).astype(np.uint8)
    im = Image.fromarray(a)
    x, y = st["pos"]
    canvas.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))

# ---------------------------------------------------------------- shot: scrapbook
def place_photo(canvas, p, t, shot_t0):
    if t < p["at"] - 0.01: return
    k = eout(prog(t, p["at"], 0.7))
    card = polaroid(p["img"], p["w"], p.get("aspect", 1.3), p.get("fy", 0.4), p.get("tape", True), p.get("mode", "bw"))
    dx, dy = {"left": (-1400, 80), "right": (1400, 80), "bottom": (0, 1000), "top": (0, -1000)}.get(p.get("frm", "bottom"))
    drift = (t - shot_t0)
    x = p["x"] + dx * (1 - k) + p.get("dvx", 6) * drift
    y = p["y"] + dy * (1 - k) + p.get("dvy", -3) * drift
    rot = p.get("rot", 0) + (1 - k) * p.get("spin", 14) + 0.25 * drift
    sc = 1 + 0.12 * (1 - k) + 0.006 * drift
    c = card
    if abs(sc - 1) > 0.002:
        c = c.resize((int(c.width * sc), int(c.height * sc)), Image.BILINEAR)
    c = c.rotate(rot, expand=True, resample=Image.BICUBIC)
    if p.get("dim_at") is not None and t > p["dim_at"]:
        a = np.asarray(c).copy()
        kk = prog(t, p["dim_at"], 1.0)
        a[..., :3] = (a[..., :3] * (1 - 0.55 * kk)).astype(np.uint8)
        c = Image.fromarray(a)
    canvas.alpha_composite(c, (int(x - c.width / 2), int(y - c.height / 2)))
    if p.get("label"):
        draw_label(canvas, p["label"], t, p["at"] + 0.45, (x, y + p["w"] / p.get("aspect", 1.3) / 2 - 10), rot=p.get("rot", 0) * 0.5)

def render_scrapbook(s, t):
    lt = t - s["start"]
    bg = s.get("bg", "dark")
    if bg == "dark":
        base = bg_dark().copy()
    else:
        _, key = bg.split(":")
        b = bg_blur(key, s.get("bg_dark", 0.55), s.get("mode", "bw"))
        z = 1 + 0.012 * lt
        cw, ch = int(W * 1.15 / z), int(H * 1.15 / z)
        ox = int((b.width - cw) / 2 + 8 * lt); oy = int((b.height - ch) / 2)
        base = b.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR)
    canvas = base.convert("RGBA")
    for p in s.get("photos", []):
        place_photo(canvas, p, t, s["start"])
    if s.get("year"): draw_year(canvas, s["year"], t, s["year"]["pos"])
    if s.get("headline"): draw_headline(canvas, s["headline"], t)
    if s.get("tags"): draw_tags(canvas, s["tags"], t, s.get("tag_pos", (120, 760)))
    if s.get("stamp"): draw_stamp(canvas, s["stamp"], t)
    for lb in s.get("labels", []):
        draw_label(canvas, lb["text"], t, lb["at"], lb["pos"], lb.get("rot", 0))
    out = canvas.convert("RGB")
    z = 1 + s.get("push", 0.03) * clamp01(lt / max(0.1, s["end"] - s["start"]))
    if z > 1.001:
        cw, ch = int(W / z), int(H / z)
        out = out.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
    return out

# ---------------------------------------------------------------- shot: hero
_hero = {}
def render_hero(s, t):
    lt = t - s["start"]; dur = s["end"] - s["start"]
    key = (s["img"], s.get("fy", 0.35))
    if key not in _hero:
        _hero[key] = cover(photo(s["img"], s.get("mode", "bw")), int(W * 1.25), int(H * 1.25), 0.5, s.get("fy", 0.35))
    big = _hero[key]
    k = eio(clamp01((lt + 0.3) / (dur + 0.6)))
    z = lerp(s.get("z0", 1.0), s.get("z1", 1.1), k)
    cw, ch = int(big.width / 1.25 / z), int(big.height / 1.25 / z)
    cx = big.width / 2 + lerp(s.get("px0", 0), s.get("px1", 0), k)
    cy = big.height / 2 + lerp(s.get("py0", 0), s.get("py1", 0), k)
    img = big.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx - cw / 2) + cw, int(cy - ch / 2) + ch)).resize((W, H), Image.BILINEAR)
    if s.get("reveal"):
        a, d = s["reveal"]
        img = ImageEnhance.Brightness(img).enhance(0.08 + 0.92 * eio(prog(t, a, d)))
    canvas = img.convert("RGBA")
    if s.get("grad_left"):
        g = np.linspace(1, 0, W) ** 1.4 * s["grad_left"]
        m = Image.fromarray((np.tile(g, (H, 1)) * 255).astype(np.uint8))
        canvas.paste((0, 0, 0, 255), (0, 0), m)
    if s.get("title"):
        ti = s["title"]
        if t >= ti["at"]:
            d = ImageDraw.Draw(canvas)
            f = F_TITLE()
            k = eout(prog(t, ti["at"], 0.6))
            trk = lerp(60, 14, k)
            col = (int(246 * k), int(244 * k), int(238 * k))
            x, y = ti["pos"]
            text_tracked(d, (x, y), ti["text"], f, col, trk)
            if ti.get("sub") and t >= ti["at"] + 0.35:
                n = int((t - ti["at"] - 0.35) * 26)
                d.text((x + 6, y + 220), ti["sub"][:n], font=F_SUB(), fill=(225, 222, 214))
    if s.get("tags"): draw_tags(canvas, s["tags"], t, s.get("tag_pos", (120, 820)))
    return canvas.convert("RGB")

# ---------------------------------------------------------------- shot: map
_geo = {}
def load_geo():
    if _geo: return _geo
    from shapely.geometry import shape, box
    def polys(path):
        out = []
        for f in json.load(open(path))["features"]:
            g = shape(f["geometry"])
            for p in getattr(g, "geoms", [g]):
                out.append(p)
        return out
    _geo["land"] = polys(os.path.join(MAPDIR, "ne_10m_land.geojson"))
    cj = json.load(open(os.path.join(MAPDIR, "ne_50m_admin_0_countries.geojson")))
    _geo["countries"] = []; _geo["byname"] = {}
    for f in cj["features"]:
        g = shape(f["geometry"]); pr = f["properties"]
        for p in getattr(g, "geoms", [g]): _geo["countries"].append(p)
        for k in ("NAME", "ADMIN", "NAME_LONG", "ISO_A3"):
            if pr.get(k): _geo["byname"][str(pr[k]).lower()] = g
    return _geo

def merc(lat): return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, lat))) / 2)))

class Cam:
    def __init__(self, lon, lat, span): self.lon, self.lat, self.span = lon, lat, span
    def xy(self, lon, lat, S=1):
        sc = W * S / self.span
        return ((lon - self.lon) * sc + W * S / 2, H * S / 2 - (merc(lat) - merc(self.lat)) * sc)

def cam_at(s, t):
    keys = s["cam"]  # list of [time, lon, lat, span]
    if t <= keys[0][0]: return Cam(*keys[0][1:])
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            k = eio((t - a[0]) / (b[0] - a[0]))
            return Cam(lerp(a[1], b[1], k), lerp(a[2], b[2], k), math.exp(lerp(math.log(a[3]), math.log(b[3]), k)))
    return Cam(*keys[-1][1:])

_shotgeo = {}
def shot_geo(s):
    if s["id"] in _shotgeo: return _shotgeo[s["id"]]
    from shapely.geometry import box, Point
    g = load_geo()
    lons = [k[1] for k in s["cam"]]; lats = [k[2] for k in s["cam"]]; sp = max(k[3] for k in s["cam"])
    bb = box(min(lons) - sp, max(-84, min(lats) - sp), max(lons) + sp, min(84, max(lats) + sp))
    spmin = min(k[3] for k in s["cam"])
    lods = []
    for simp in sorted({sp / 2500, spmin / 2500}):
        land = [p.intersection(bb).simplify(simp) for p in g["land"] if p.intersects(bb)]
        ctry = [p.intersection(bb).simplify(simp) for p in g["countries"] if p.intersects(bb)]
        lods.append((simp * 2500 * 3, land, ctry))
    focus = []
    for fp in s.get("focus", []):
        if fp.get("country"):
            cg = g["byname"].get(fp["country"].lower())
            if cg is None: print("WARNING: country not found:", fp["country"]); continue
            for p in getattr(cg, "geoms", [cg]):
                if p.area > cg.area * 0.02: focus.append((fp, p.simplify(spmin / 3000)))
            continue
        pt = Point(fp["lon"], fp["lat"])
        for p in g["land"]:
            if p.contains(pt): focus.append((fp, p.simplify(min(spmin / 2500, 0.002)))); break
    def rings(geoms):
        out = []
        for gg in geoms:
            for p in getattr(gg, "geoms", [gg]):
                if p.is_empty or p.geom_type != "Polygon": continue
                out.append(np.asarray(p.exterior.coords))
        return out
    from shapely.ops import unary_union
    res = dict(lods=[(lim, l, c) for lim, l, c in lods], rings=rings, focus=[(fp, np.asarray(p.exterior.coords)) for fp, p in focus])
    _shotgeo[s["id"]] = res
    return res

def proj_ring(cam, ring, S):
    sc = W * S / cam.span
    x = (ring[:, 0] - cam.lon) * sc + W * S / 2
    lat = np.clip(ring[:, 1], -85, 85)
    my = np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))
    y = H * S / 2 - (my - merc(cam.lat)) * sc
    return list(zip(x.tolist(), y.tolist()))

_clouds = {}
def clouds():
    if "c" in _clouds: return _clouds["c"]
    rng = np.random.default_rng(11)
    acc = np.zeros((H * 2, W * 2), np.float32)
    for o, amp in [(4, 1.0), (8, 0.6), (16, 0.3), (32, 0.12)]:
        n = rng.random((H * 2 // (256 // o) + 2, W * 2 // (256 // o) + 2)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray(n).resize((W * 2, H * 2), Image.BICUBIC))
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    a = np.clip((acc - 0.38) * 1.7, 0, 1) ** 1.3 * 0.8
    _clouds["c"] = Image.fromarray((a * 255).astype(np.uint8))
    return _clouds["c"]

_ptex = {}
def paper_tex():
    if "p" not in _ptex:
        rng = np.random.default_rng(5)
        n = rng.normal(0, 1, (H // 6, W // 6)).astype(np.float32)
        n = np.asarray(Image.fromarray(n).resize((W, H), Image.BICUBIC))
        _ptex["p"] = (n * 7 + rng.normal(0, 5, (H, W))).astype(np.float32)
    return _ptex["p"]

def arc_points(p0, p1, lift=0.28, n=60):
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dist = math.hypot(x1 - x0, y1 - y0)
    cx, cy = mx, my - dist * lift
    ts = np.linspace(0, 1, n)
    return [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1) for u in ts]

def render_map(s, t):
    S = 2
    cam = cam_at(s, t)
    geo = shot_geo(s)
    im = Image.new("RGB", (W * S, H * S), (18, 18, 19))
    d = ImageDraw.Draw(im)
    lod = next((x for x in geo["lods"] if cam.span <= x[0]), geo["lods"][-1])
    import shapely
    hs = cam.span * 0.75
    vs = hs * H / W
    lat0 = max(-84, cam.lat - vs * 2.2); lat1 = min(84, cam.lat + vs * 2.2)
    def clip(gs):
        out = []
        for g in gs:
            c = shapely.clip_by_rect(g, cam.lon - hs, lat0, cam.lon + hs, lat1)
            if not c.is_empty: out.append(c)
        return geo["rings"](out)
    for r in clip(lod[1]):
        d.polygon(proj_ring(cam, r, S), fill=(176, 176, 172))
    for r in clip(lod[2]):
        d.line(proj_ring(cam, r, S), fill=(128, 128, 126), width=2)
    im = im.resize((W, H), Image.BOX)
    arr = np.asarray(im).astype(np.float32) + paper_tex()[..., None]
    # clouds (thicker when zoomed out)
    ca = clamp01((cam.span - 6) / 60) * s.get("cloud", 0.7)
    if ca > 0.01:
        c = clouds()
        ox = int((t * 14 + cam.lon * 9) % W); oy = int(H / 2 + cam.lat * 3) % H
        cl = np.asarray(c.crop((ox, oy, ox + W, oy + H))).astype(np.float32)[..., None] / 255 * ca
        arr = arr * (1 - cl) + 238 * cl
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # glow focus outlines
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for fp, ring in geo["focus"]:
        if t < fp["at"]: continue
        k = eout(prog(t, fp["at"], 0.6))
        pts = proj_ring(cam, ring, 1)
        n = max(2, int(len(pts) * k))
        gd.line(pts[:n], fill=YELLOW + (255,), width=4, joint="curve")
    # arcs
    for a in s.get("arcs", []):
        p0 = cam.xy(a["from"][0], a["from"][1])
        for j, to in enumerate(a["to"]):
            st = a["at"] + j * a.get("stagger", 0.25)
            if t < st: continue
            k = eout(prog(t, st, a.get("dur", 1.1)))
            pts = arc_points(p0, cam.xy(to[0], to[1]), a.get("lift", 0.3))
            n = max(2, int(len(pts) * k))
            gd.line(pts[:n], fill=ORANGE + (255,), width=3)
            hx, hy = pts[n - 1]
            gd.ellipse([hx - 6, hy - 6, hx + 6, hy + 6], fill=(255, 240, 200, 255))
            if k >= 1:
                pulse = prog(t, st + a.get("dur", 1.1), 0.8)
                r = 6 + 26 * pulse
                gd.ellipse([hx - r, hy - r, hx + r, hy + r], outline=YELLOW + (int(255 * (1 - pulse)),), width=3)
    if glow.getbbox():
        blur = glow.filter(ImageFilter.GaussianBlur(10))
        canvas.alpha_composite(blur); canvas.alpha_composite(blur); canvas.alpha_composite(glow)
    # framed photo
    fr = s.get("frame")
    if fr and t >= fr["at"] and t < fr.get("out", 999) + 0.4:
        k = eout(prog(t, fr["at"], 0.4))
        fw = int(fr["w"] * (0.85 + 0.15 * k))
        ph = cover(photo(fr["img"]), fw, int(fw * fr.get("ratio", 1.25)), 0.5, fr.get("fy", 0.3)).convert("RGBA")
        if fr.get("dim_at") and t > fr["dim_at"]:
            kk = prog(t, fr["dim_at"], 1.2)
            ph = Image.blend(ph, Image.new("RGBA", ph.size, (30, 30, 30, 255)), 0.6 * kk)
        bord = Image.new("RGBA", (ph.width + 12, ph.height + 12), ORANGE + (255,))
        bord.paste(ph, (6, 6))
        fo = 1 - prog(t, fr.get("out", 999), 0.4)
        a = np.asarray(bord).copy(); a[..., 3] = (255 * min(1, k * 2.5) * fo)
        bord = Image.fromarray(a)
        fx, fy = fr["pos"]
        bg = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(bg).rectangle([fx - 6, fy - 6, fx + bord.width + 6, fy + bord.height + 6], fill=ORANGE + (int(120 * fo),))
        canvas.alpha_composite(bg.filter(ImageFilter.GaussianBlur(14)))
        canvas.alpha_composite(bord, (fx, fy))
        lab = fr["label"]
        if fr.get("label2_at") and t >= fr["label2_at"]: lab = fr["label2"]
        if t >= fr["at"] + 0.3 and fo > 0.5:
            dd = ImageDraw.Draw(canvas)
            f = F_LABEL(); lw = f.getlength(lab) + 24
            lx = fx + bord.width / 2 - lw / 2; ly = fy + bord.height - 56
            col = RED if (fr.get("label2_at") and t >= fr["label2_at"]) else (10, 10, 10)
            dd.rectangle([lx, ly, lx + lw, ly + 40], fill=col)
            dd.text((lx + 12, ly + 5), lab, font=f, fill=(245, 242, 235))
    dd = ImageDraw.Draw(canvas)
    # dots + labels
    for dt in s.get("dots", []):
        if t < dt["at"]: continue
        k = eout(prog(t, dt["at"], 0.35))
        x, y = cam.xy(dt["lon"], dt["lat"])
        r = 8 * k
        dd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
        if k > 0.3:
            lx, ly = x + dt.get("dx", 18), y + dt.get("dy", -60)
            f = F_MAP(); n = int((t - dt["at"]) * 40) + 1
            txt = dt["label"][:n]
            dd.text((lx + 2, ly + 3), txt, font=f, fill=(0, 0, 0))
            dd.text((lx, ly), txt, font=f, fill=(255, 255, 255))
            tw = f.getlength(dt["label"])
            dd.line([lx - 2, ly + 52, lx + tw * k, ly + 52], fill=(255, 255, 255), width=3)
            dd.line([lx - 2, ly + 52, lx - 2, ly + 52 + 10], fill=(255, 255, 255), width=3)
            if dt.get("sub"):
                dd.text((lx + 2, ly + 58), dt["sub"][: int((t - dt["at"] - 0.2) * 40)] if t > dt["at"] + 0.2 else "", font=F_MAPSUB(), fill=(235, 235, 235))
    # typewriter date with scramble
    dtc = s.get("date")
    if dtc and t >= dtc["at"]:
        f = F_DATE(); txt = dtc["text"]
        el = t - dtc["at"]
        rng = random.Random(int(t * FPS))
        out = "".join(c if (el > 0.35 + i * 0.09 or not c.isdigit()) else str(rng.randint(0, 9)) for i, c in enumerate(txt))
        x, y = dtc["pos"]
        fade = 1 - prog(t, dtc.get("out", 999), 0.4)
        if fade > 0:
            lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).text((x, y), out, font=f, fill=ORANGE + (int(255 * fade),))
            canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
            canvas.alpha_composite(lay)
    return canvas.convert("RGB")

# ---------------------------------------------------------------- frame assembly
RENDER = {"scrapbook": render_scrapbook, "hero": render_hero, "map": render_map}

_post = {}
def post_assets():
    if _post: return _post
    rng = np.random.default_rng(3)
    _post["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    _post["vig"] = np.clip(1 - 0.55 * np.clip(r - 0.45, 0, 1) ** 1.6, 0, 1).astype(np.float32)[..., None]
    return _post

def postfx(img, t, fi, cfg):
    P = post_assets()
    a = np.asarray(img).astype(np.float32)
    g = P["grain"][fi % 6]
    g = np.asarray(Image.fromarray(g).resize((W, H), Image.NEAREST))
    rnd = random.Random(fi)
    flick = 1 + rnd.uniform(-0.025, 0.025)
    a = a * P["vig"] * flick + g[..., None] * cfg.get("grain", 11)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    # dust & scratches
    d = ImageDraw.Draw(out)
    for _ in range(rnd.randint(0, 5)):
        x, y = rnd.randint(0, W), rnd.randint(0, H); r = rnd.uniform(1, 3)
        c = rnd.choice([(10, 10, 10), (235, 235, 230)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    if rnd.random() < 0.12:
        x = rnd.randint(0, W)
        d.line([x, 0, x + rnd.randint(-20, 20), H], fill=(200, 200, 196), width=1)
    return out

def shot_frame(s, t):
    return RENDER[s["type"]](s, t)

def transition(kind, a, b, k, fi):
    if kind == "blur":
        m = Image.blend(a, b, eio(k))
        rad = math.sin(math.pi * k) * 14
        if rad > 0.5:
            small = m.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(rad / 4))
            m = Image.blend(m, small.resize((W, H), Image.BILINEAR), min(1, math.sin(math.pi * k) * 1.4))
        return m
    if kind == "flash":
        m = a if k < 0.5 else b
        f = math.sin(math.pi * k) ** 2
        return Image.blend(m, Image.new("RGB", (W, H), (255, 236, 205)), f * 0.95)
    if kind == "glitch":
        m = a if k < 0.5 else b
        arr = np.asarray(m).copy()
        rnd = random.Random(fi * 7)
        inten = math.sin(math.pi * k)
        for _ in range(int(14 * inten) + 2):
            y = rnd.randint(0, H - 40); hh = rnd.randint(8, 80)
            sh = int(rnd.uniform(-1, 1) * 260 * inten)
            arr[y:y + hh] = np.roll(arr[y:y + hh], sh, axis=1)
            if rnd.random() < 0.35:
                x0 = rnd.randint(0, W // 2); arr[y:y + hh // 3, x0:x0 + rnd.randint(200, 900)] = ORANGE
            if rnd.random() < 0.3:
                arr[y:y + hh] = (arr[y:y + hh] * 0.15).astype(np.uint8)
        return Image.fromarray(arr)
    if kind == "fade":
        return Image.blend(a, b, k)
    return b if k >= 0.5 else a

def frame_at(cfg, fi):
    t = fi / FPS
    shots = cfg["shots"]
    TD = cfg.get("trans_dur", 0.6)
    for i, s in enumerate(shots):
        if s["start"] <= t < s["end"] or (i == len(shots) - 1 and t >= s["start"]):
            break
    # transition windows
    img = None
    if i + 1 < len(shots) and t > s["end"] - TD / 2:
        nx = shots[i + 1]
        k = (t - (s["end"] - TD / 2)) / TD
        img = transition(nx.get("trans", "blur"), shot_frame(s, t), shot_frame(nx, t), k, fi)
    elif i > 0 and t < s["start"] + TD / 2:
        pv = shots[i - 1]
        k = (t - (s["start"] - TD / 2)) / TD
        img = transition(s.get("trans", "blur"), shot_frame(pv, t), shot_frame(s, t), k, fi)
    else:
        img = shot_frame(s, t)
    # intro / outro fades
    fin = cfg.get("fade_in", 0.6); fo = cfg.get("fade_out", [cfg["duration"] - 1.5, 1.5])
    k = min(prog(t, 0, fin), 1 - prog(t, fo[0], fo[1]))
    if k < 1:
        img = Image.blend(Image.new("RGB", (W, H)), img, eio(k))
    return postfx(img, t, fi, cfg)

def _work(args):
    cfg, fi = args
    return frame_at(cfg, fi).tobytes()

def main():
    global IMGDIR
    cfg = json.load(open(sys.argv[1]))
    IMGDIR = cfg.get("img_dir") or os.environ.get("DOC_IMG_DIR") or os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "img")
    os.environ["DOC_IMG_DIR"] = IMGDIR
    out = sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] == "--preview":
        times = [float(x) for x in sys.argv[4].split(",")]
        ims = [frame_at(cfg, int(tt * FPS)) for tt in times]
        cols = 4; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 290), "black")
        dd = ImageDraw.Draw(sheet)
        for j, (im, tt) in enumerate(zip(ims, times)):
            sheet.paste(im.resize((476, 268)), ((j % cols) * 480, (j // cols) * 290))
            dd.text(((j % cols) * 480 + 6, (j // cols) * 290 + 270), f"{tt:.2f}s", fill=(255, 255, 0))
        sheet.save(out); return
    n = int(cfg["duration"] * FPS)
    start = int(float(os.environ.get("START", 0)) * FPS); end = int(float(os.environ.get("END", cfg["duration"])) * FPS)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(int(os.environ.get("PROCS", os.cpu_count() or 2))) as pool:
        for j, buf in enumerate(pool.imap(_work, [(cfg, fi) for fi in range(start, min(n, end))], chunksize=4)):
            ff.stdin.write(buf)
            if j % 60 == 0: print("frame", start + j, "/", n, flush=True)
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    main()
