"""Draw a clean land/sea map (land light, sea dark) from the bundled Natural Earth borders, for the evidence board.
Usage: python3 drawmap.py ../../vox-explainer/engine/geo.js lon0 lat0 lon1 lat1 out.png [width]
Use the result as the board map (IMG["map"]); set LON0, LAT0, LON1, LAT1, MAPW in board_engine.py and place things with LL(lon, lat)."""
import json, re, sys, math
from PIL import Image, ImageDraw, ImageFilter
src, lon0, lat0, lon1, lat1, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]
Wd = int(sys.argv[7]) if len(sys.argv) > 7 else 2052
txt = open(src, encoding='utf-8').read()
i = txt.index('window.PLGEO='); dec = json.JSONDecoder()
body = re.sub(r'([{,])([A-Za-z_]\w*):', r'\1"\2":', txt[i + len('window.PLGEO='):])
G, _ = dec.raw_decode(body)
topo = G['countries']; tr = topo.get('transform')
arcs = []
for a in topo['arcs']:
    x = y = 0; pts = []
    for p in a:
        if tr: x += p[0]; y += p[1]; pts.append((x * tr['scale'][0] + tr['translate'][0], y * tr['scale'][1] + tr['translate'][1]))
        else: pts.append(tuple(p))
    arcs.append(pts)
def ring(r):
    pts = []
    for k in r:
        a = arcs[k] if k >= 0 else arcs[~k][::-1]
        pts += a[1:] if pts else a
    return pts
merc = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
Hd = int(Wd * (merc(lat1) - merc(lat0)) / math.radians(lon1 - lon0))
im = Image.new('L', (Wd, Hd), 0); d = ImageDraw.Draw(im)
P = lambda lon, lat: ((lon - lon0) / (lon1 - lon0) * Wd, (merc(lat1) - merc(lat)) / (merc(lat1) - merc(lat0)) * Hd)
for g in topo['objects']['countries']['geometries']:
    polys = [g['arcs']] if g['type'] == 'Polygon' else g['arcs'] if g['type'] == 'MultiPolygon' else []
    for poly in polys:
        for j, r in enumerate(poly):
            pts = [P(*p) for p in ring(r)]
            if len(pts) > 2: d.polygon(pts, fill=0 if j else 215)
im = im.filter(ImageFilter.GaussianBlur(1.2)); im.save(out); print(out, im.size)
