"""Copy to your project as video.py. Usage: python3 video.py test 2 5.5 ...  |  python3 video.py START_FRAME END_FRAME"""
import cairo, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from flatpeople import draw_flat
OUT = 'frames'; os.makedirs(OUT, exist_ok=True); DUR = 6.5
HERO = dict(skin='#c98a5e', hair='#1c1512', top='#6e6458', pants='#5a4e44', hat='sunhat', seed=1)

def person(ctx, x, yf, s, t, sp, **pose):
    shadow(ctx, x, yf, 40 * s); return draw_flat(ctx, x, yf, s, t, sp, pose)

def s_intro(ctx, t):
    ctx.save(); cam(ctx, 1.02 + .05 * t / 4)
    sky(ctx); hills(ctx, 470, 'a9c45a', seed=2, amp=60); hills(ctx, 540, '8aa83a', seed=5)
    person(ctx, 640, 900, 2.8, t, HERO, mouth='smile', talk=True, ra=(55, -50))
    ctx.restore(); callout(ctx, 40, 40, 'Farmer', 'Juan Perez', ramp(t, .3, .6))

def s_twist(ctx, t): neon_card(ctx, t, ['BUT THEN', 'EVERYTHING CHANGED'])

SHOTS = [(0, 4, s_intro), (4, 99, s_twist)]

def render(fi):
    t = fi / FPS; surf = cairo.ImageSurface(cairo.FORMAT_RGB24, OUT_W, OUT_H); ctx = cairo.Context(surf); ctx.scale(SCALE, SCALE)
    for a, b, fn in SHOTS:
        if a <= t < b: fn(ctx, t - a); break
    vignette(ctx)
    f = ramp(t, DUR - .6, DUR) + (1 - ramp(t, 0, .3))
    if f > 0: ctx.rectangle(0, 0, W, H); fill(ctx, (0, 0, 0, clamp(f)))
    surf.write_to_png(f'{OUT}/f{fi:04d}.png')

if __name__ == '__main__':
    if sys.argv[1] == 'test': [render(int(float(x) * FPS)) for x in sys.argv[2:]]
    else: [render(i) for i in range(int(sys.argv[1]), int(sys.argv[2]))]
