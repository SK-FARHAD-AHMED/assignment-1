#!/usr/bin/env python3
"""Put real satellite imagery under a map scene (NASA Blue Marble or any plate carree image).

NASA Blue Marble: Next Generation (visibleearth.nasa.gov) is free to use: credit "NASA Earth Observatory /
Blue Marble: Next Generation" in the video description. Its files are plate carree (equirectangular), the
same projection as the engine's built-in globe, so they line up exactly with every border, pin and arrow.

  python3 scripts/basemap.py scene.json --img world.topo.bathy.200408.3x21600x10800.jpg \
        --img world.topo.bathy.200408.3x21600x21600.C1.jpg --region 70,15,100,38 --out assets/

- A whole-world file (2:1) is placed at [-180,-90,180,90]. A Blue Marble tile is placed from its name:
  A1 = 180W-90W/90N-0, B1 = 90W-0, C1 = 0-90E, D1 = 90E-180E, and A2..D2 the same for 0-90S.
  Any other image: add its bounds after a colon, --img map.jpg:w,s,e,n
- Each image is cropped to --region (lon/lat box around everything the scene shows, plus a margin) and
  scaled to at most --max px wide, so renders stay fast. The world file is kept, small, as a far backdrop.
- Writes basemap.style = "image" and basemap.images (backdrop first, sharpest last) into the scene.
Needs: pillow.
"""
import argparse, json, os, re, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

TILE = {'A': -180, 'B': -90, 'C': 0, 'D': 90}

BOX = re.compile(r'^(.*):(-?[\d.]+,-?[\d.]+,-?[\d.]+,-?[\d.]+)$')

def bounds_for(path, img, given=None):
    if given: return path, given
    m = re.search(r'\.([A-D])([12])\.[a-z]+$', os.path.basename(path), re.I)
    if m:
        w = TILE[m.group(1).upper()]; s = 0 if m.group(2) == '1' else -90
        return path, [w, s, w + 90, s + 90]
    W, H = img.size
    if abs(W / H - 2) < .02: return path, [-180, -90, 180, 90]
    sys.exit(f'basemap: cannot tell where {path} sits on Earth; add bounds: --img {path}:w,s,e,n')

def crop(img, b, region, maxw):
    w, s, e, n = b; W, H = img.size
    r = [max(region[0], w), max(region[1], s), min(region[2], e), min(region[3], n)]
    if r[0] >= r[2] or r[1] >= r[3]: return None, None
    px = lambda lon: round((lon - w) / (e - w) * W); py = lambda lat: round((n - lat) / (n - s) * H)
    box = (px(r[0]), py(r[3]), px(r[2]), py(r[1]))
    out = img.crop(box)
    # exact bounds of the cropped pixels
    rb = [w + box[0] / W * (e - w), n - box[3] / H * (n - s), w + box[2] / W * (e - w), n - box[1] / H * (n - s)]
    if out.width > maxw: out = out.resize((maxw, round(out.height * maxw / out.width)), Image.LANCZOS)
    return out, rb

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scene'); ap.add_argument('--img', action='append', required=True)
    ap.add_argument('--region', required=True, help='w,s,e,n in degrees, with a margin around the shots')
    ap.add_argument('--out', default='assets'); ap.add_argument('--max', type=int, default=6000)
    ap.add_argument('--backdrop', type=int, default=4096, help='width of the whole-world backdrop')
    a = ap.parse_args()
    region = [float(v) for v in a.region.split(',')]
    scene_dir = os.path.dirname(os.path.abspath(a.scene)); out_dir = os.path.join(scene_dir, a.out); os.makedirs(out_dir, exist_ok=True)
    layers = []
    for spec in a.img:
        m = BOX.match(spec); path = m.group(1) if m else spec
        given = [float(v) for v in m.group(2).split(',')] if m else None
        img = Image.open(path).convert('RGB'); path, b = bounds_for(path, img, given)
        stem = os.path.splitext(os.path.basename(path))[0]
        if b == [-180, -90, 180, 90]:      # whole world: small backdrop for wide shots and globe spins
            bd = img.resize((a.backdrop, a.backdrop // 2), Image.LANCZOS); f = f'{stem}_backdrop.jpg'
            bd.save(os.path.join(out_dir, f), quality=90); layers.append((0, {'src': os.path.relpath(os.path.join(out_dir, f), scene_dir).replace(os.sep, '/'), 'bounds': b}))
        c, rb = crop(img, b, region, a.max)
        if c is None: print(f'basemap: {os.path.basename(path)} does not cover the region, skipped'); continue
        f = f'{stem}_region.jpg'; c.save(os.path.join(out_dir, f), quality=92)
        res = (rb[2] - rb[0]) / c.width
        layers.append((1 / res, {'src': os.path.relpath(os.path.join(out_dir, f), scene_dir).replace(os.sep, '/'), 'bounds': [round(v, 6) for v in rb]}))
        print(f'basemap: {f} {c.width}x{c.height}, {res * 111:.2f} km per pixel')
    layers.sort(key=lambda x: x[0])
    sc = json.load(open(a.scene))
    bm = sc.setdefault('basemap', {}); bm['style'] = 'image'; bm['images'] = [l for _, l in layers]; bm.pop('image', None)
    sc.setdefault('borders', {}).setdefault('color', 'rgba(255,255,255,.6)')
    json.dump(sc, open(a.scene, 'w'), indent=1)
    print(f'basemap: {len(layers)} image layer(s) written to {a.scene}. Credit: NASA Earth Observatory / Blue Marble: Next Generation (if used).')

if __name__ == '__main__':
    main()
