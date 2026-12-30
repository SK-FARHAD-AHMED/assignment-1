"""Outline-free flat vector adult characters (explainer style): tonal shading, no strokes."""
import cairo, math

def hx(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
def shade(c, k=.78): return (c[0] * k, c[1] * k, c[2] * k, c[3])
def tint(c, k=.2): return (c[0] + (1 - c[0]) * k, c[1] + (1 - c[1]) * k, c[2] + (1 - c[2]) * k, c[3])
def setc(ctx, c): ctx.set_source_rgba(*c)

def limb(ctx, pts, w, c):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    setc(ctx, c); ctx.set_line_width(w); ctx.stroke()

def ell(ctx, x, y, rx, ry):
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()

def draw_flat(ctx, x, yf, s, t, sp, pose=None, flip=False):
    """Figure ~265*s px tall (feet at yf). Pose: la/ra=(shoulder°, elbow°) [0 = hanging, + = forward/out], ll/rl = leg swing° at the hip (+ = forward; alternate them for walking and running),
    face(-1..1), look(x,y), mouth('smile','flat','o','grin','frown','smirk'), mopen, talk(bool), eye(size), brow(+1 up/-1 angry), blink."""
    p = dict(la=(8, 10), ra=(8, 10), ll=0, rl=0, face=0, look=(0, 0), mouth='smile', mopen=.5, talk=False, eye=1, brow=0, lean=0)
    if pose: p.update(pose)
    seed = sp.get('seed', 0)
    ctx.save(); ctx.translate(x, yf); ctx.scale(-s if flip else s, s)
    breathe = 1.2 * math.sin(t * 2.2 + seed)
    skin = hx(sp['skin']); top = hx(sp['top']); pants = hx(sp['pants']); boots = hx(sp.get('shoes', '#1f2229'))
    inner = hx(sp.get('inner', '#f4f1ea')); hair = hx(sp.get('hair', '#1c1512'))
    # proportions (adult, ~7 heads)
    hip_y = -128; sh_y = -205 + breathe * .4; head_y = -232 + breathe * .5; hw = 23; shw = 30
    # ---- back arm (right side of body in screen = side +1 is near?) draw far arm first
    def arm(side, ang, far):
        sx = side * (shw - 7); sy = sh_y + 9
        sh, el = ang
        a1 = math.radians(sh) * side
        ex = sx + math.sin(a1) * 44; ey = sy + math.cos(a1) * 44
        a2 = a1 + math.radians(el) * side
        hx_ = ex + math.sin(a2) * 40; hy_ = ey + math.cos(a2) * 40
        sc = shade(top, .72 if far else .9)
        limb(ctx, [(sx, sy), (ex, ey)], 16, sc)
        limb(ctx, [(ex, ey), (hx_, hy_)], 13, sc)
        ell(ctx, hx_, hy_ + 2, 6.5, 7.5); setc(ctx, shade(skin, .9 if far else 1)); ctx.fill()
        return (hx_, hy_)
    hands = {}
    hands[1] = arm(1, p['ra'], True)
    # ---- legs
    for side, k in ((1, .8), (-1, 1)):
        lx = side * 12
        ctx.save(); ctx.translate(lx, hip_y); ctx.rotate(math.radians(p['ll'] if side == 1 else p['rl'])); ctx.translate(-lx, -hip_y)
        ctx.move_to(lx - 12, hip_y); ctx.line_to(lx + 12, hip_y); ctx.line_to(lx + 10, -64); ctx.line_to(lx + 8, -16); ctx.line_to(lx - 8, -16); ctx.line_to(lx - 10, -64); ctx.close_path()
        setc(ctx, shade(pants, k)); ctx.fill()
        # boot
        ctx.move_to(lx - 9, -20); ctx.line_to(lx + 9, -20); ctx.curve_to(lx + 12, -10, lx + 20, -6, lx + 20, 0); ctx.line_to(lx - 11, 0); ctx.close_path()
        setc(ctx, shade(boots, k)); ctx.fill()
        ctx.restore()
    # ---- torso / jacket
    out = sp.get('outfit', 'jacket')
    ctx.move_to(-shw, sh_y + 4); ctx.curve_to(-shw - 4, sh_y + 40, -hw - 4, hip_y - 30, -hw - 3, hip_y + 8)
    ctx.line_to(hw + 3, hip_y + 8); ctx.curve_to(hw + 4, hip_y - 30, shw + 4, sh_y + 40, shw, sh_y + 4)
    ctx.curve_to(shw - 6, sh_y - 4, 12, sh_y - 8, 0, sh_y - 8); ctx.curve_to(-12, sh_y - 8, -shw + 6, sh_y - 4, -shw, sh_y + 4); ctx.close_path()
    setc(ctx, top); ctx.fill_preserve(); ctx.save(); ctx.clip()
    ctx.rectangle(4, sh_y - 20, 60, 200); setc(ctx, shade(top, .86)); ctx.fill()  # tonal shading half
    ctx.rectangle(-60, hip_y - 8, 120, 20); setc(ctx, shade(top, .8)); ctx.fill()  # waist band
    ctx.restore()
    # collar / inner shirt
    ctx.move_to(-11, sh_y - 2); ctx.line_to(0, sh_y + 22); ctx.line_to(11, sh_y - 2); ctx.close_path(); setc(ctx, inner); ctx.fill()
    if out == 'blazer':
        ctx.move_to(-3, sh_y + 2); ctx.line_to(3, sh_y + 2); ctx.line_to(5, sh_y + 40); ctx.line_to(0, sh_y + 48); ctx.line_to(-5, sh_y + 40); ctx.close_path()
        setc(ctx, hx(sp.get('tie', '#c94a3a'))); ctx.fill()
        for d in (-1, 1):
            ctx.move_to(d * 12, sh_y - 2); ctx.line_to(d * 3, sh_y + 46); ctx.line_to(d * 20, sh_y + 14); ctx.close_path(); setc(ctx, shade(top, .7)); ctx.fill()
    else:
        ctx.move_to(0, sh_y + 22); ctx.line_to(0, hip_y + 6); setc(ctx, shade(top, .62)); ctx.set_line_width(2); ctx.stroke()
        for d in (-1, 1):  # pockets
            ctx.move_to(d * 8, hip_y - 26); ctx.line_to(d * 20, hip_y - 26); setc(ctx, shade(top, .7)); ctx.set_line_width(2); ctx.stroke()
    if sp.get('hood'):
        ell(ctx, 0, sh_y + 2, 30, 9); setc(ctx, hx(sp['hood'])); ctx.fill()
    # ---- neck & head
    f = p['face']; hcx = f * 4 + p['lean']; hcy = head_y
    ctx.rectangle(-7, sh_y - 16, 14, 18); setc(ctx, shade(skin, .8)); ctx.fill()
    ctx.save(); ctx.translate(hcx, hcy + 25); ctx.scale(1.12, 1.12); ctx.translate(-hcx, -hcy - 25)
    # back hair
    hs = sp.get('hair_style', 'short')
    if hs in ('long', 'ponytail', 'bun'):
        ell(ctx, hcx - f * 2, hcy + (8 if hs == 'long' else 0), 19, 26 if hs == 'long' else 21); setc(ctx, hair); ctx.fill()
        if hs == 'ponytail': ell(ctx, hcx - 16 - f * 6, hcy + 14, 7, 16); ctx.fill()
        if hs == 'bun': ell(ctx, hcx - f * 6, hcy - 24, 10, 9); ctx.fill()
    # ear
    ell(ctx, hcx - 16 + f * 4, hcy + 2, 4, 6); setc(ctx, shade(skin, .9)); ctx.fill()
    # face
    ctx.move_to(hcx - 16, hcy - 8); ctx.curve_to(hcx - 17, hcy + 14, hcx - 8, hcy + 24, hcx + f * 3, hcy + 25)
    ctx.curve_to(hcx + 10, hcy + 24, hcx + 17, hcy + 14, hcx + 16, hcy - 8)
    ctx.curve_to(hcx + 15, hcy - 26, hcx - 15, hcy - 26, hcx - 16, hcy - 8); setc(ctx, skin); ctx.fill_preserve()
    ctx.save(); ctx.clip(); ell(ctx, hcx + 15, hcy + 4, 8, 26); setc(ctx, shade(skin, .9)); ctx.fill(); ctx.restore()
    if sp.get('facial') in ('beard', 'fullbeard', 'stubble'):
        bc = hx(sp.get('beard', sp.get('hair', '#222'))) if sp['facial'] != 'stubble' else shade(skin, .75)
        ctx.move_to(hcx - 16, hcy + 2); ctx.curve_to(hcx - 15, hcy + 22, hcx - 6, hcy + 28, hcx + f * 3, hcy + 29)
        ctx.curve_to(hcx + 8, hcy + 28, hcx + 15, hcy + 22, hcx + 16, hcy + 2); ctx.line_to(hcx + 9, hcy + 12)
        ctx.curve_to(hcx + 4, hcy + 9, hcx - 4, hcy + 9, hcx - 9, hcy + 12); ctx.close_path(); setc(ctx, bc); ctx.fill()
    # eyes
    fx = hcx + f * 5
    blink = p.get('blink') or ((t * 1.0 + seed * .37) % 3.7) < .12
    es = p['eye']; lx, ly = p['look']
    for ex in (fx - 7, fx + 7):
        if blink:
            ctx.rectangle(ex - 3, hcy + 1, 6, 1.6); setc(ctx, hx('#1a1210')); ctx.fill()
        else:
            if es > 1.1: ell(ctx, ex, hcy + 1, 3.6 * es, 3.8 * es); setc(ctx, hx('#ffffff')); ctx.fill()
            ell(ctx, ex + lx * 1.2, hcy + 1 + ly * 1.2, 2.1 * min(es, 1.15), 2.5 * min(es, 1.15)); setc(ctx, hx('#1a1210')); ctx.fill()
        by = hcy - 6 - 2.5 * max(p['brow'], 0)
        tilt = -1.8 * min(p['brow'], 0) * (1 if ex > fx else -1)
        ctx.move_to(ex - 4, by + tilt); ctx.line_to(ex + 4, by - tilt); setc(ctx, shade(hair, .9) if hs != 'bald' else shade(skin, .6))
        ctx.set_line_width(2.2); ctx.set_line_cap(1); ctx.stroke()
    # nose
    ctx.move_to(fx + 1, hcy + 2); ctx.line_to(fx + 4, hcy + 9); ctx.line_to(fx - 1, hcy + 10); ctx.close_path(); setc(ctx, shade(skin, .82)); ctx.fill()
    if sp.get('facial') == 'mustache':
        ell(ctx, fx, hcy + 13, 7, 2.6); setc(ctx, hx(sp.get('beard', '#333'))); ctx.fill()
    # mouth
    m = p['mouth']; my = hcy + 16
    if p['talk'] and (t * 7 + seed) % 2 < 1: m = 'o'
    if m in ('o',):
        ell(ctx, fx, my, 3.4, 2 + 2.6 * p['mopen']); setc(ctx, hx('#5a1f1f')); ctx.fill()
    elif m == 'grin':
        ctx.move_to(fx - 6, my - 1); ctx.curve_to(fx - 3, my + 6, fx + 3, my + 6, fx + 6, my - 1); ctx.close_path(); setc(ctx, hx('#ffffff')); ctx.fill()
    elif m == 'frown':
        ctx.move_to(fx - 5, my + 2); ctx.curve_to(fx - 2, my - 2, fx + 2, my - 2, fx + 5, my + 2); setc(ctx, hx('#5a2a24')); ctx.set_line_width(1.8); ctx.stroke()
    elif m == 'flat':
        ctx.move_to(fx - 4, my); ctx.line_to(fx + 4, my); setc(ctx, hx('#5a2a24')); ctx.set_line_width(1.8); ctx.stroke()
    else:  # smile / smirk with teeth sliver like the reference
        ctx.move_to(fx - 4, my - 1); ctx.curve_to(fx - 2, my + 3, fx + 2, my + 3, fx + 4, my - 1 - (2 if m == 'smirk' else 0)); ctx.close_path()
        setc(ctx, hx('#ffffff')); ctx.fill()
    if sp.get('glasses'):
        for ex in (fx - 7, fx + 7):
            ctx.rectangle(ex - 5, hcy - 3, 10, 8) if sp['glasses'] == 'square' else ell(ctx, ex, hcy + 1, 5.5, 5)
            setc(ctx, hx(sp.get('glasses_col', '#2a2a2a'))); ctx.set_line_width(1.6); ctx.stroke()
        ctx.move_to(fx - 2, hcy); ctx.line_to(fx + 2, hcy); ctx.stroke()
    # front hair
    if hs != 'bald':
        ctx.move_to(hcx - 17, hcy - 2); ctx.curve_to(hcx - 19, hcy - 28, hcx + 18, hcy - 30, hcx + 17, hcy - 6)
        if hs in ('short', 'buzz'):
            ctx.curve_to(hcx + 12, hcy - 16, hcx - 2, hcy - 12, hcx - 14, hcy - 16)
        else:
            ctx.curve_to(hcx + 8, hcy - 18, hcx - 8, hcy - 18, hcx - 15, hcy - 8)
        ctx.close_path(); setc(ctx, hair); ctx.fill()
        ell(ctx, hcx - 5, hcy - 19, 6, 2.5); setc(ctx, tint(hair, .15)); ctx.fill()
    # hats
    hat = sp.get('hat')
    if hat == 'sunhat':
        hc = hx(sp.get('hat_col', '#d9b98a'))
        ell(ctx, hcx, hcy - 15, 42, 9); setc(ctx, hc); ctx.fill()
        ctx.move_to(hcx - 17, hcy - 15); ctx.curve_to(hcx - 16, hcy - 44, hcx + 16, hcy - 44, hcx + 17, hcy - 15); ctx.close_path(); ctx.fill()
        ctx.rectangle(hcx - 17, hcy - 22, 34, 5); setc(ctx, hx(sp.get('band', '#d9534f'))); ctx.fill()
    elif hat in ('beanie', 'cap', 'parka'):
        hc = hx(sp.get('hat_col', '#4f5a33'))
        if hat == 'parka':
            ctx.move_to(hcx - 24, hcy + 26); ctx.curve_to(hcx - 30, hcy - 40, hcx + 30, hcy - 40, hcx + 24, hcy + 26)
            ctx.line_to(hcx + 17, hcy + 20); ctx.curve_to(hcx + 20, hcy - 26, hcx - 20, hcy - 26, hcx - 17, hcy + 20); ctx.close_path()
            setc(ctx, hc); ctx.fill()
            ctx.set_line_width(5); ctx.move_to(hcx - 19, hcy + 20); ctx.curve_to(hcx - 22, hcy - 29, hcx + 22, hcy - 29, hcx + 19, hcy + 20)
            setc(ctx, hx(sp.get('fur', '#e9e2d4'))); ctx.stroke()
        else:
            ctx.move_to(hcx - 18, hcy - 8); ctx.curve_to(hcx - 18, hcy - 38, hcx + 18, hcy - 38, hcx + 18, hcy - 8); ctx.close_path(); setc(ctx, hc); ctx.fill()
            ctx.rectangle(hcx - 18.5, hcy - 13, 37, 7); setc(ctx, shade(hc, .8)); ctx.fill()
            if hat == 'cap': ell(ctx, hcx + 14, hcy - 10, 14, 3); setc(ctx, shade(hc, .7)); ctx.fill()
    ctx.restore()
    # ---- near arm on top
    hands[-1] = arm(-1, p['la'], False)
    ctx.restore()
    m = -s if flip else s
    return {k: (x + v[0] * m, yf + v[1] * s) for k, v in hands.items()}
