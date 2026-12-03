#!/usr/bin/env python3
"""make_papers.py <out_dir>: blank archival paper stock for typed documents (text is typed live in Remotion)."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; rng = np.random.default_rng(17)
def base(w, h, rgb, blot=0.06):
    n = rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)); im = Image.fromarray(((n - n.min()) / (np.ptp(n)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18))
    m = np.asarray(im, np.float32)[..., None] / 255; g = rng.normal(0, 6, (h, w, 1))
    yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum.reduce([xx, yy, w - xx, h - yy])[..., None]; burn = np.clip(1 - edge / (0.08 * min(w, h)), 0, 1) ** 2
    a = np.array(rgb, np.float32) * (1 - blot * m) + g - burn * np.array([60, 55, 50]); return Image.fromarray(a.clip(0, 255).astype(np.uint8))
# index card: ruled lines + red header rule
c = base(1600, 1000, (236, 228, 206)); d = ImageDraw.Draw(c)
d.line([(0, 190), (1600, 190)], fill=(176, 70, 66), width=5)
for y in range(270, 1000, 80): d.line([(0, y), (1600, y)], fill=(150, 170, 190), width=3)
c.filter(ImageFilter.GaussianBlur(0.8)).save(f'{out}/card.jpg', quality=90)
# document: plain aged sheet with a header rule
dc = base(1540, 2000, (232, 225, 207), 0.09); d = ImageDraw.Draw(dc); d.line([(110, 330), (1430, 330)], fill=(60, 50, 40), width=4)
dc.filter(ImageFilter.GaussianBlur(0.6)).save(f'{out}/doc.jpg', quality=90)
# telegram: buff stock with a header band
t = base(1750, 1000, (226, 212, 170), 0.08); d = ImageDraw.Draw(t); d.rectangle([(0, 0), (1750, 150)], fill=(196, 180, 136)); d.line([(0, 150), (1750, 150)], fill=(90, 74, 50), width=4)
t.filter(ImageFilter.GaussianBlur(0.6)).save(f'{out}/telegram.jpg', quality=90)
print('papers ok')
