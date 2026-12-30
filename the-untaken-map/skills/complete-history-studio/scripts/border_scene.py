"""Moving-border map scene for The Untaken Map: real historical borders that spread and shrink on a
parchment atlas, rendered to a silent video of an exact length (to lay over the narration).

  python border_scene.py names 1783 [filter]      # state names in the snapshot for that year
  python border_scene.py render border.json video_noaudio.mp4 [--still T out.jpg]

border.json (times in seconds from the start of the scene):
{
  "duration": 32.5,
  "region": [-95, 24, -60, 50],                       # lon0, lat0, lon1, lat1 (a bit wider than the action)
  "camera": [[0, -80, 40, 0.30], [12, -83, 41, 0.55]], # [t, lon, lat, zoom]; zoom ~0.2 wide, ~1 close
  "states": [                                          # each: snapshots that fade into each other
     {"keys": [[0, 1715, ["Great Britain"]], [9, 1783, ["United States"]]], "color": "#8B2A1E"},
     {"keys": [[0, 1715, ["France"]]], "color": "#2F4F7F"}
  ],
  "places": [["Detroit", -83.05, 42.33, 2, null]],     # name, lon, lat, t0, t1 (null = until the end)
  "labels": [["OHIO COUNTRY", -83, 40.2, 4, null]],     # region names (big spaced capitals)
  "routes": [[[[-79.9, 43.6], [-83, 41.5]], 6, 2.0]],  # [[lon,lat],...], t0, draw seconds
  "years":  [[0, 9, "1763"], [9, null, "1783"]],       # big year top-left: t0, t1, text
  "captions": [[3, 9, "The Proclamation Line", "Borders: historical-basemaps", "1763"]]
}
Borders snapshots exist for: ... 1492 1500 1530 1600 1650 1700 1715 1783 1800 1815 1878 1880 1900
1914 1920 1930 1938 1945 1960 1994 2000 2010 (a year uses the snapshot at or before it).
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
from doc import (W, H, FPS, PAPER, ParchmentMap, TEXTURE, caption, col, grain, year_title)  # noqa: E402
from history import border_names  # noqa: E402
import skia  # noqa: E402
from film import FFMPEG  # noqa: E402


def build(spec):
    m = ParchmentMap(*spec["region"])
    world, screen = [], []
    for st in spec.get("states", []):
        keys = [(float(t), int(y), list(n)) for t, y, n in st["keys"]]
        world.append(m.empire(keys, color=st.get("color", "#8B2A1E")))
    for route in spec.get("routes", []):
        pts, t0, dur = route[0], float(route[1]), float(route[2]) if len(route) > 2 else 2.0
        world.append(m.route([tuple(p) for p in pts], t0, dur, color=route[3] if len(route) > 3 else "#8B2A1E"))
    for name, lon, lat, t0, t1 in spec.get("places", []):
        screen.append(m.place(name, lon, lat, t0, t1))
    for name, lon, lat, t0, t1 in spec.get("labels", []):
        screen.append(m.label(name, lon, lat, t0, t1, size=40))
    cam = [tuple(k) for k in spec["camera"]]
    years = spec.get("years", [])
    caps = spec.get("captions", [])
    end = float(spec["duration"])

    def frame(c, t):
        c.clear(col(PAPER))
        cx, cy, z = m.camera(cam, t)
        c.save()
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-cx, -cy)
        m.draw_base(c, z)
        for L in world:
            L(c, t, z)
        m.draw_top(c, z)
        c.restore()
        c.drawImage(TEXTURE, 0, 0)

        def proj(lon, lat):
            x, y = m.xy(lon, lat)
            return (x - cx) * z + W / 2, (y - cy) * z + H / 2
        for L in screen:
            L(c, t, proj)
        for y in years:
            year_title(c, t, y[0], end + 1 if y[1] is None else y[1], y[2])
        for cp in caps:
            caption(c, t, cp[0], end + 1 if cp[1] is None else cp[1], cp[2],
                    cp[3] if len(cp) > 3 else None, cp[4] if len(cp) > 4 else None)
        grain(c, t)
    return frame, end


def render(spec_path, out, still=None):
    spec = json.load(open(spec_path, encoding="utf-8"))
    frame, end = build(spec)
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    if still is not None:
        frame(c, still[0])
        surf.makeImageSnapshot().save(still[1], skia.kJPEG)
        print("still saved", still[1])
        return
    n = int(round(end * FPS))
    tmp = out + ".part.mp4"
    p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for f in range(n):
        frame(c, f / FPS)
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType).tobytes())
        if f % (FPS * 5) == 0:
            print(f"  {f / FPS:.0f}/{end:.0f}s", flush=True)
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg failed")
    os.replace(tmp, out)
    print("wrote", out, f"({n / FPS:.2f}s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "names":
        flt = " ".join(a[2:]).lower()
        print("\n".join(n for n in border_names(int(a[1])) if flt in n.lower()))
    elif a[0] == "render":
        st = None
        if "--still" in a:
            i = a.index("--still")
            st = (float(a[i + 1]), a[i + 2])
        render(a[1], a[2], st)
    else:
        print(__doc__)
