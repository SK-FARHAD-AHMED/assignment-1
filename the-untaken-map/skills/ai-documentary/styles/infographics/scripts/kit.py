"""Pixel Lessons Infographics - helpers, sets and overlays (all outline-free)."""
import cairo, math, random
W, H, FPS = 1280, 720, 30   # design size: every coordinate in the kit and the shots uses it
OUT_W, OUT_H = 1920, 1080   # output size: frames are drawn scaled by OUT_W / W, so the video is full HD
SCALE = OUT_W / W
FONT = 'DejaVu Sans'
def clamp(x, a=0, b=1): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def back_out(t, s=1.7): t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1
def ramp(t, t0, t1, f=ease): return f(clamp((t - t0) / (t1 - t0))) if t1 > t0 else float(t >= t0)
def hexc(h, a=1): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)) + (a,)
def col(ctx, c): ctx.set_source_rgba(*c)
def fill(ctx, c): col(ctx, c); ctx.fill()
INK = hexc('1f2433')

def rrect(ctx, x, y, w, h, r):
    r = min(r, w/2, h/2); ctx.new_sub_path()
    ctx.arc(x+w-r, y+r, r, -math.pi/2, 0); ctx.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    ctx.arc(x+r, y+h-r, r, math.pi/2, math.pi); ctx.arc(x+r, y+r, r, math.pi, 1.5*math.pi); ctx.close_path()
def poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path()
def lin(ctx, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c in stops: g.add_color_stop_rgba(o, *hexc(c))
    ctx.set_source(g)
def text(ctx, s, x, y, size, c=hexc('222222'), bold=True, anchor='c'):
    ctx.select_font_face(FONT, 0, 1 if bold else 0); ctx.set_font_size(size); e = ctx.text_extents(s)
    dx = {'c': -e.width/2 - e.x_bearing, 'l': -e.x_bearing, 'r': -e.width - e.x_bearing}[anchor]
    ctx.move_to(x + dx, y - e.height/2 - e.y_bearing); col(ctx, c); ctx.show_text(s); ctx.new_path()
def cam(ctx, zoom, cx=W/2, cy=H/2): ctx.translate(W/2, H/2); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy)
def glow(ctx, x, y, r, a, c=(1, .9, .6)):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, .75 * a); g.add_color_stop_rgba(1, *c, 0); ctx.arc(x, y, r, 0, 6.3); ctx.set_source(g); ctx.fill()
def vignette(ctx):
    g = cairo.RadialGradient(W/2, H/2, H*.35, W/2, H/2, H*.95)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, .05, .04, .1, .45); ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
def shadow(ctx, x, y, r):
    ctx.save(); ctx.translate(x, y); ctx.scale(1, .18); ctx.arc(0, 0, r, 0, 6.3); ctx.restore(); fill(ctx, (0, 0, 0, .15))

def chip(ctx, s, x, y, a, size=26):
    if a <= 0: return
    ctx.save(); ctx.translate(x, y); k = max(back_out(a), .001); ctx.scale(k, k)
    ctx.select_font_face(FONT, 0, 1); ctx.set_font_size(size); w = ctx.text_extents(s).width + 40; h = size + 26
    rrect(ctx, -w/2 + 3, -h/2 + 5, w, h, h/2); fill(ctx, (0, 0, 0, .22))
    rrect(ctx, -w/2, -h/2, w, h, h/2); fill(ctx, hexc('fbfaf6')); text(ctx, s, 0, 1, size, hexc('2b2b33')); ctx.restore()

def neon_card(ctx, t, lines):
    """Purple statement card with drifting neon streaks."""
    lin(ctx, 0, 0, W, H, [(0, '4a1a7a'), (1, '2a0d52')]); ctx.paint()
    rnd = random.Random(7)
    for i in range(16):
        c = rnd.choice(['ff5ec4', '4fc3ff', 'ffd84a', 'b86bff']); L = rnd.uniform(60, 220); sp = rnd.uniform(90, 200)
        x = (rnd.uniform(-200, W + 200) + t * sp) % (W + 400) - 200; y = (rnd.uniform(0, H) - t * sp * .6) % H
        ctx.move_to(x, y); ctx.line_to(x - L, y + L * .6); ctx.set_line_cap(1); col(ctx, hexc(c, .55)); ctx.set_line_width(rnd.uniform(4, 10)); ctx.stroke()
    ctx.set_line_cap(0)
    for i, s in enumerate(lines):
        a = ramp(t, .1 + i * .18, .45 + i * .18, back_out)
        if a <= 0: continue
        ctx.save(); ctx.translate(W/2, H/2 + (i - (len(lines) - 1) / 2) * 62); ctx.scale(max(a, .001), max(a, .001))
        text(ctx, s, 3, 4, 50, (0, 0, 0, .25)); text(ctx, s, 0, 0, 50, hexc('ffffff')); ctx.restore()

def callout(ctx, x, y, small, big, a, icon='person'):
    """White name box: icon, small grey subtitle, big bold name."""
    if a <= 0: return
    ctx.save(); ctx.translate(x, y); k = max(back_out(a), .001); ctx.scale(k, k)
    ctx.select_font_face(FONT, 0, 1); ctx.set_font_size(34); w = max(ctx.text_extents(big).width, 200) + 110
    rrect(ctx, 4, 6, w, 86, 10); fill(ctx, (0, 0, 0, .25)); rrect(ctx, 0, 0, w, 86, 10); fill(ctx, hexc('ffffff'))
    col(ctx, INK); ctx.set_line_width(3.5)
    if icon == 'person': ctx.arc(46, 30, 12, 0, 6.3); ctx.stroke(); ctx.arc(46, 70, 22, math.pi * 1.1, math.pi * 1.9); ctx.stroke()
    else: poly(ctx, [(26, 66), (46, 22), (66, 66)]); ctx.stroke(); ctx.arc(46, 44, 5, 0, 6.3); ctx.fill()
    text(ctx, small, 84, 26, 20, hexc('3a3f4a'), bold=False, anchor='l'); text(ctx, big, 84, 60, 34, hexc('15181f'), anchor='l'); ctx.restore()

def stamp(ctx, x, y, s, a, c='c62828', rot=-.25, size=40):
    if a <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); k = 1 + 1.4 * (1 - ramp(a, 0, 1)); ctx.scale(k, k)
    ctx.select_font_face(FONT, 0, 1); ctx.set_font_size(size); w = ctx.text_extents(s).width + 36
    rrect(ctx, -w/2, -size * .8, w, size * 1.6, 8); col(ctx, hexc(c, clamp(a * 1.5))); ctx.set_line_width(6); ctx.stroke()
    text(ctx, s, 0, 0, size, hexc(c, clamp(a * 1.5))); ctx.restore()

def iso_paper(ctx, x, y, w, h, color='ffffff'):
    """Call inside ctx.save()/restore(); then draw the paper's contents in its local coords."""
    ctx.translate(x, y); ctx.scale(1, .58); ctx.rotate(-math.pi / 4)
    rrect(ctx, -w/2 + 10, -h/2 + 10, w, h, 6); fill(ctx, (0, 0, 0, .18)); rrect(ctx, -w/2, -h/2, w, h, 6); fill(ctx, hexc(color))

def slate(ctx): lin(ctx, 0, 0, 0, H, [(0, '6f78a8'), (1, '5a6394')]); ctx.paint()

def panel_card(ctx, x, y, w, h, head, hc, a):
    """Returns True with ctx centred on the card (draw contents, then ctx.restore())."""
    if a <= 0: return False
    k = lerp(.8, 1, back_out(a)); ctx.save(); ctx.translate(x + w/2, y + h/2 + 40 * (1 - a)); ctx.scale(k, k)
    rrect(ctx, -w/2 + 5, -h/2 + 7, w, h, 8); fill(ctx, (0, 0, 0, .25)); rrect(ctx, -w/2, -h/2, w, h, 8); fill(ctx, hexc('fbf7ee'))
    rrect(ctx, -w/2, -h/2, w, 70, 8); fill(ctx, hexc(hc)); text(ctx, head, 0, -h/2 + 36, 28, hexc('ffffff')); return True

def sky(ctx, top='7fc8ee', bot='e6f6fd'): lin(ctx, 0, 0, 0, H, [(0, top), (1, bot)]); ctx.paint()
def hills(ctx, y, c, seed=1, amp=90):
    rnd = random.Random(seed); pts = [(-100, H)]
    for x in range(-100, W + 200, 160): pts += [(x + rnd.uniform(-30, 30), y - rnd.uniform(.3, 1) * amp), (x + 80, y)]
    pts.append((W + 200, H)); poly(ctx, pts); fill(ctx, hexc(c))
def particles(ctx, t, n=60, a=.8, seed=3):
    """Snow / dust / embers drifting down."""
    rnd = random.Random(seed)
    for i in range(n):
        x = (rnd.uniform(0, W) + 30 * math.sin(t * .8 + i)) % W; y = (rnd.uniform(0, H) + t * rnd.uniform(25, 60)) % H
        ctx.arc(x, y, rnd.uniform(1.5, 3.5), 0, 6.3); fill(ctx, (1, 1, 1, a))
