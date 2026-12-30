// Pixel Lessons Vox Explainer engine.
// A deterministic 2.5D "investigation" renderer: a dark map board seen through a moving camera with depth of
// field, pinned photos and documents, red marks, a timeline scrubber, year cards, kinetic statements and
// data visuals (counters, neural networks, particle streams, halftone portraits).
// window.VX.render(scene, t) draws the frame at time t (seconds). Same t -> same pixels.
(() => {
  'use strict';
  const TAU = Math.PI * 2;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, k) => a + (b - a) * k;
  const E = {
    lin: x => x,
    out: x => 1 - Math.pow(1 - x, 3),
    in: x => x * x * x,
    io: x => (x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
    slow: x => (x < .5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2),
    back: x => { const c = 1.6; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); },
  };
  const prog = (t, t0, d = 0.6, e = 'out') => E[e](clamp((t - t0) / d));
  // seeded hash noise
  const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const RNG = seed => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };

  const C = {
    bg: '#141c1b', bg2: '#1c2726', land: '#2c3c3a', land2: '#334542', coast: 'rgba(160,190,185,.10)',
    ink: '#e9e6dc', dim: '#8c9893', red: '#d8332b', redGlow: 'rgba(230,60,45,', paper: '#ebe6d8', paper2: '#d8d1bf',
    typewriter: '#2b2a27', label: 'rgba(205,215,210,.55)',
  };
  const F = {
    mono: w => `${w || 400} %spx "Plex Mono", "IBM Plex Mono", monospace`,
    serif: w => `${w || 300} %spx "Cormorant", "Cormorant Garamond", serif`,
    type: () => `400 %spx "Special Elite", monospace`,
    news: w => `${w || 700} %spx "Old Standard", "Old Standard TT", serif`,
  };
  const font = (f, size) => f.replace('%s', Math.round(size));

  // ---------- images ----------
  const IMG = {};
  function img(src) {
    if (!src) return null;
    if (!IMG[src]) { const im = new Image(); im.decoding = 'sync'; im.src = src; IMG[src] = im; }
    return IMG[src].complete && IMG[src].naturalWidth ? IMG[src] : null;
  }
  async function preload(scene) {
    const srcs = new Set();
    const walk = o => { if (!o || typeof o !== 'object') return; for (const [k, v] of Object.entries(o)) { if (k === 'src' && typeof v === 'string') srcs.add(v); else if (typeof v === 'object') walk(v); } };
    walk(scene);
    await Promise.all([...srcs].map(s => new Promise(r => { const im = new Image(); im.onload = im.onerror = () => r(); im.src = s; IMG[s] = im; })));
    await document.fonts.ready;
  }

  // ---------- map projection (Mercator, world px) ----------
  let LAND = null, COUNTRY = {};
  function geo() {
    if (LAND) return;
    const G = window.PLGEO;
    LAND = [];
    if (!G || !window.topojson) return;
    const fc = topojson.feature(G.countries, G.countries.objects.countries);
    for (const f of fc.features) { COUNTRY[f.properties.name] = f; LAND.push(f); }
  }
  const merc = (lon, lat, S) => [lon * S, -Math.log(Math.tan(Math.PI / 4 + (clamp(lat, -85, 85) * Math.PI) / 360)) * S * 180 / Math.PI];
  function pathOf(feature, S, ox, oy) {
    const p = new Path2D(); const g = feature.geometry; if (!g) return p;
    const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
    for (const poly of polys) for (const ring of poly) {
      let prevLon = null;
      ring.forEach(([lon, lat], i) => {
        // avoid dateline wrap smears
        if (prevLon !== null && Math.abs(lon - prevLon) > 180) { const [x, y] = merc(lon, lat, S); p.moveTo(x - ox, y - oy); }
        else { const [x, y] = merc(lon, lat, S); i ? p.lineTo(x - ox, y - oy) : p.moveTo(x - ox, y - oy); }
        prevLon = lon;
      });
      p.closePath();
    }
    return p;
  }
  // world position of lon/lat for the scene map
  function lonlat(scene, lon, lat) { const m = scene.map || {}; const S = m.scale || 40; const [x, y] = merc(lon, lat, S); const [cx, cy] = merc(...(m.origin || [0, 0]), S); return [x - cx, y - cy]; }
  function pos(scene, it) { if (it.lonlat) return lonlat(scene, it.lonlat[0], it.lonlat[1]); return [it.x || 0, it.y || 0]; }

  // ---------- keyframes ----------
  function keyed(keys, t, fields) {
    if (!keys || !keys.length) return null;
    if (t <= keys[0].t) return { ...keys[0] };
    for (let i = 0; i < keys.length - 1; i++) {
      const a = keys[i], b = keys[i + 1];
      if (t <= b.t) { const k = (E[b.ease || 'slow'] || E.slow)((t - a.t) / Math.max(1e-6, b.t - a.t)); const o = { ...b }; for (const f of fields) if (a[f] !== undefined && b[f] !== undefined) o[f] = lerp(a[f], b[f], k); return o; }
    }
    return { ...keys[keys.length - 1] };
  }

  // ---------- sprite builders (drawn once, cached) ----------
  const SPR = {}, META = {};
  const mk = (w, h) => { const c = document.createElement('canvas'); c.width = Math.ceil(w); c.height = Math.ceil(h); return c; };
  function paperTex(g, w, h, seed, base) {
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    const r = RNG(seed);
    for (let i = 0; i < (w * h) / 900; i++) { g.fillStyle = `rgba(60,50,30,${r() * 0.05})`; g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
    const gr = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * .2, w / 2, h / 2, Math.max(w, h) * .75);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(70,55,30,.28)'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
  }
  function placeholder(g, x, y, w, h, label) {
    g.fillStyle = '#3a3f3d'; g.fillRect(x, y, w, h);
    g.strokeStyle = 'rgba(216,51,43,.8)'; g.setLineDash([10, 8]); g.lineWidth = 3; g.strokeRect(x + 6, y + 6, w - 12, h - 12); g.setLineDash([]);
    g.fillStyle = 'rgba(233,230,220,.8)'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = font(F.mono(600), Math.max(14, w * 0.055)); g.fillText('IMAGE NEEDED', x + w / 2, y + h / 2 - w * 0.04);
    g.font = font(F.mono(400), Math.max(11, w * 0.04)); g.fillText(label || '', x + w / 2, y + h / 2 + w * 0.04);
  }
  function drawCover(g, im, x, y, w, h, gray = true, fx = 0.5, fy = 0.4) {
    const s = Math.max(w / im.naturalWidth, h / im.naturalHeight), iw = im.naturalWidth * s, ih = im.naturalHeight * s;
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    if (gray) g.filter = 'grayscale(1) contrast(1.12) brightness(.96)';
    g.drawImage(im, x - (iw - w) * fx, y - (ih - h) * fy, iw, ih); g.filter = 'none'; g.restore();
  }
  function spritePhoto(it) {
    const w = it.w || 420, h = it.h || 320, b = Math.round(w * 0.045), cap = it.caption ? Math.round(w * 0.13) : b;
    const c = mk(w + b * 2, h + b + cap), g = c.getContext('2d');
    paperTex(g, c.width, c.height, (it.id || '').length * 13 + 7, '#f1eee4');
    const im = img(it.src);
    if (im) drawCover(g, im, b, b, w, h, it.color !== true, it.fx ?? .5, it.fy ?? .35); else placeholder(g, b, b, w, h, it.need || it.id);
    g.fillStyle = 'rgba(0,0,0,.08)'; g.fillRect(b, b, w, 3);
    if (it.caption) { g.fillStyle = '#2a2925'; g.font = font(F.type(), cap * 0.42); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(it.caption.toUpperCase(), c.width / 2, h + b + cap / 2); }
    if (it.clip) { g.strokeStyle = '#9aa09c'; g.lineWidth = 3; g.beginPath(); g.moveTo(b + 30, -4); g.lineTo(b + 30, 40); g.arc(b + 40, 40, 10, Math.PI, 0, true); g.lineTo(b + 50, 0); g.stroke(); }
    return c;
  }
  function wrap(g, text, maxW) {
    const words = String(text).split(/\s+/); const out = []; let line = '';
    for (const w of words) { const t = line ? line + ' ' + w : w; if (g.measureText(t).width > maxW && line) { out.push(line); line = w; } else line = t; }
    if (line) out.push(line); return out;
  }
  function spriteDoc(it) {
    const w = it.w || 620, h = it.h || 800, c = mk(w, h), g = c.getContext('2d');
    paperTex(g, w, h, 99 + (it.id || '').length, C.paper);
    let y = h * 0.11; g.textAlign = 'center'; g.fillStyle = C.typewriter;
    const fs = it.titleSize || w * 0.05;
    g.font = font(F.type(), fs);
    for (const line of [].concat(it.title || [])) { g.fillText(line, w / 2, y); y += fs * 1.35; }
    if (it.byline) { g.font = font(F.type(), fs * 0.55); g.fillStyle = '#55524b'; g.fillText(it.byline, w / 2, y + fs * 0.2); y += fs * 1.2; }
    y += fs * 0.6; g.textAlign = 'left';
    const lx = w * 0.12, lw = w * 0.76; g.font = font(F.type(), it.textSize || w * 0.034); g.fillStyle = '#2f2d29';
    const LH = (it.textSize || w * 0.034) * 1.55;
    const LY = {}; META[it.id] = { lineY: LY };
    (it.lines || []).forEach((ln, i) => { for (const l of wrap(g, ln, lw)) { LY[i] = LY[i] ?? y; g.fillText(l, lx, y); y += LH; } y += LH * 0.25; });
    // filler lines like a blurred page of text
    const r = RNG(7 + (it.id || '').length);
    while (y < h * 0.92 && it.filler !== false) { const lw2 = lw * (0.55 + r() * 0.45); g.fillStyle = 'rgba(60,55,48,.22)'; g.fillRect(lx, y - 8, lw2, 7); y += LH * 0.9; }
    return c;
  }
  function spriteNews(it) {
    const w = it.w || 560, h = it.h || 520, c = mk(w, h), g = c.getContext('2d');
    paperTex(g, w, h, 41 + (it.id || '').length, '#ece5d2');
    // torn edges
    g.globalCompositeOperation = 'destination-out'; const r = RNG(5);
    for (let x = 0; x < w; x += 6) { g.fillRect(x, 0, 6, r() * 7); g.fillRect(x, h - r() * 7, 6, 8); }
    for (let y = 0; y < h; y += 6) { g.fillRect(0, y, r() * 6, 6); g.fillRect(w - r() * 6, y, 7, 6); }
    g.globalCompositeOperation = 'source-over';
    g.textAlign = 'center'; g.fillStyle = '#26241f';
    g.font = font(F.news(400), w * 0.062); g.fillText(it.masthead || 'The Evening Ledger', w / 2, h * 0.11);
    g.fillRect(w * 0.08, h * 0.135, w * 0.84, 1.5); g.font = font(F.mono(400), w * 0.022); g.fillText((it.date || '').toUpperCase(), w / 2, h * 0.17); g.fillRect(w * 0.08, h * 0.185, w * 0.84, 1.5);
    g.font = font(F.news(400), it.headSize || w * 0.075); let y = h * 0.3;
    for (const l of [].concat(it.headline || [])) { g.fillText(l.toUpperCase(), w / 2, y); y += (it.headSize || w * 0.075) * 1.1; }
    y += h * 0.02;
    for (let i = 0; i < 4; i++) { g.fillStyle = 'rgba(40,38,32,.2)'; g.fillRect(w * 0.12 + (i % 2) * 20, y + i * 14, w * 0.76 - (i % 2) * 40, 5); }
    y += 4 * 14 + 30; g.fillStyle = '#2d2b26'; g.font = font(F.news(400), w * 0.034);
    it._subY = y;
    for (const l of [].concat(it.sub || [])) { g.fillText(l, w / 2, y); y += w * 0.05; }
    return c;
  }
  // blurred copies of a sprite, cached in 1 px steps (much faster than a per-frame canvas filter)
  const BLUR = {};
  function blurred(spr, b, id) {
    const lv = Math.min(24, Math.round(b)); if (lv < 1) return { c: spr, pad: 0 };
    const key = id + ':' + spr.width + ':' + lv; if (BLUR[key]) return BLUR[key];
    const pad = lv * 3, c = mk(spr.width + pad * 2, spr.height + pad * 2), cg = c.getContext('2d');
    cg.filter = `blur(${lv}px)`; cg.drawImage(spr, pad, pad); return (BLUR[key] = { c, pad });
  }
  function spriteFor(it) {
    const key = it.id + ':' + it.type + ':' + (img(it.src) ? 1 : 0);
    if (SPR[key]) return SPR[key];
    const s = it.type === 'photo' ? spritePhoto(it) : it.type === 'doc' ? spriteDoc(it) : it.type === 'news' ? spriteNews(it) : null;
    if (s) SPR[key] = s;
    return s;
  }

  // ---------- hand-drawn red marks ----------
  function handEllipse(g, cx, cy, rx, ry, k, seed, lw) {
    const r = RNG(seed); const turns = 1.12; const N = 80;
    g.beginPath();
    for (let i = 0; i <= N * k; i++) {
      const a = -Math.PI * 0.95 + (i / N) * TAU * turns; const j = 1 + (r() - 0.5) * 0.05 + 0.05 * Math.sin(i * 0.3);
      const x = cx + Math.cos(a) * rx * j, y = cy + Math.sin(a) * ry * j * (1 + 0.04 * (i / N));
      i ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.lineWidth = lw; g.lineCap = 'round'; g.lineJoin = 'round'; g.stroke();
  }
  function handLine(g, x0, y0, x1, y1, k, seed, lw) {
    const r = RNG(seed); g.beginPath(); g.moveTo(x0, y0); const N = 20;
    for (let i = 1; i <= N * k; i++) { const u = i / N; g.lineTo(lerp(x0, x1, u), lerp(y0, y1, u) + (r() - 0.5) * 2.5); }
    g.lineWidth = lw; g.lineCap = 'round'; g.stroke();
  }
  function stamp(g, text, cx, cy, w, k, seed) {
    if (k <= 0) return;
    const s = 1 + (1 - E.out(k)) * 0.6; g.save(); g.translate(cx, cy); g.rotate(-0.12); g.scale(s, s); g.globalAlpha = Math.min(1, k * 2) * 0.86;
    g.strokeStyle = C.red; g.fillStyle = C.red; g.lineWidth = w * 0.025; const h = w * 0.3;
    g.strokeRect(-w / 2, -h / 2, w, h); g.strokeRect(-w / 2 + 8, -h / 2 + 8, w - 16, h - 16);
    g.font = font(F.news(700), h * 0.62); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 0, 4);
    // ink breaks
    g.globalCompositeOperation = 'destination-out'; const r = RNG(seed);
    for (let i = 0; i < 70; i++) { g.globalAlpha = r() * 0.8; g.fillRect((r() - 0.5) * w, (r() - 0.5) * h, 2 + r() * 6, 2 + r() * 4); }
    g.restore();
  }

  // ---------- frame state ----------
  let cv, g, W, H;
  function camAt(scene, t) {
    const k = keyed(scene.camera, t, ['x', 'y', 'zoom', 'rot', 'focus']) || { x: 0, y: 0, zoom: 1 };
    // gentle handheld drift
    const d = scene.drift ?? 1;
    k.x += Math.sin(t * 0.21) * 6 * d; k.y += Math.cos(t * 0.17) * 5 * d; k.rot = (k.rot || 0) + Math.sin(t * 0.13) * 0.004 * d;
    k.focus = k.focus ?? 0.15;
    return k;
  }
  // project a world point at depth z
  function proj(cam, x, y, z) {
    const s = cam.zoom * (1 + z * 0.55);
    const dx = (x - cam.x) * s, dy = (y - cam.y) * s;
    const c = Math.cos(cam.rot), sn = Math.sin(cam.rot);
    return [W / 2 + dx * c - dy * sn, H / 2 + dx * sn + dy * c, s];
  }
  const MZ = scene => (scene.map && scene.map.z !== undefined ? scene.map.z : -0.25);
  const vis = (it, t) => t >= (it.t0 ?? -1e9) && t <= (it.t1 ?? 1e9);
  const fade = (it, t) => Math.min(prog(t, it.t0 ?? -1e9, it.fadeIn ?? 0.5), it.t1 === undefined ? 1 : 1 - prog(t, it.t1 - (it.fadeOut ?? 0.5), it.fadeOut ?? 0.5, 'lin'));

  function drawMap(scene, cam, t) {
    geo();
    const m = scene.map || {}; const S = m.scale || 40; const [ox, oy] = merc(...(m.origin || [0, 0]), S);
    const [px, py, s] = proj(cam, 0, 0, m.z ?? -0.25);
    g.save(); g.translate(px, py); g.rotate(cam.rot); g.scale(s, s);
    if (!drawMap.cache || drawMap.key !== S + ':' + ox) {
      drawMap.cache = LAND.map(f => { const b = [1e9, 1e9, -1e9, -1e9]; const g2 = f.geometry; const polys = !g2 ? [] : g2.type === 'Polygon' ? [g2.coordinates] : g2.coordinates;
        for (const poly of polys) for (const [lon, lat] of poly[0]) { const [x, y] = merc(lon, lat, S); b[0] = Math.min(b[0], x - ox); b[1] = Math.min(b[1], y - oy); b[2] = Math.max(b[2], x - ox); b[3] = Math.max(b[3], y - oy); }
        return { name: f.properties.name, p: pathOf(f, S, ox, oy), b }; });
      drawMap.key = S + ':' + ox;
    }
    g.restore();
    const blur = Math.abs((m.z ?? -0.25) - cam.focus) * (scene.dof ?? 9);
    // render the land into a reduced-size buffer when it is out of focus: scaling back up blurs it cheaply
    const red = blur > 1 ? Math.min(6, 1 + blur / 2.2) : 1;
    if (!drawMap.buf || drawMap.buf.width !== Math.ceil(W / red)) { drawMap.buf = mk(W / red, H / red); }
    const bg2 = drawMap.buf.getContext('2d'); bg2.setTransform(1, 0, 0, 1, 0, 0); bg2.clearRect(0, 0, drawMap.buf.width, drawMap.buf.height);
    bg2.scale(1 / red, 1 / red); bg2.translate(px, py); bg2.rotate(cam.rot); bg2.scale(s, s);
    // visible world rectangle (generous)
    const vw = (W / s) * 0.75 + 200, vh = (H / s) * 0.75 + 200, cxw = (W / 2 - px) / s, cyw = (H / 2 - py) / s;
    const shown = drawMap.cache.filter(c => c.b[2] > cxw - vw && c.b[0] < cxw + vw && c.b[3] > cyw - vh && c.b[1] < cyw + vh);
    bg2.fillStyle = C.land; for (const c of shown) bg2.fill(c.p);
    bg2.strokeStyle = C.coast; bg2.lineWidth = 1.4 / s; for (const c of shown) bg2.stroke(c.p);
    const gx = bg2;
    // highlighted countries
    for (const h of m.highlight || []) {
      if (!vis(h, t)) continue; const c = drawMap.cache.find(x => x.name === h.name); if (!c) continue;
      const a = fade(h, t) * (h.alpha ?? 0.35);
      gx.fillStyle = `rgba(216,51,43,${a})`; gx.fill(c.p); gx.strokeStyle = `rgba(240,90,70,${Math.min(1, a * 1.8)})`; gx.lineWidth = 2 / s; gx.stroke(c.p);
    }
    g.save(); g.imageSmoothingQuality = 'high'; g.drawImage(drawMap.buf, 0, 0, W, H); g.restore();
  }

  function drawLabel(scene, cam, it, t) {
    const [x, y] = pos(scene, it); const [sx, sy, s] = proj(cam, x, y, it.z ?? MZ(scene)); const a = fade(it, t);
    if (a <= 0) return;
    g.save(); g.globalAlpha = a * (it.alpha ?? 0.5);
    const blur = Math.abs((it.z ?? MZ(scene)) - cam.focus) * (scene.dof ?? 9); if (blur > 0.4) g.filter = `blur(${blur.toFixed(1)}px)`;
    g.font = font(F.mono(600), (it.size || 34) * s); g.fillStyle = it.color || C.label; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.letterSpacing = `${(it.spacing ?? 0.35) * (it.size || 34) * s}px`;
    g.fillText(it.text.toUpperCase(), sx, sy); g.restore();
  }

  function drawPin(scene, cam, it, t) {
    const [x, y] = pos(scene, it); const [sx, sy, s] = proj(cam, x, y, it.z ?? MZ(scene)); const a = fade(it, t); if (a <= 0) return;
    const k = prog(t, it.t0 ?? 0, 0.5, 'back');
    g.save(); g.globalAlpha = a;
    if (it.glow) {
      const pulse = 0.8 + 0.2 * Math.sin((t - (it.t0 || 0)) * 4);
      const R = 46 * s * pulse; const gr = g.createRadialGradient(sx, sy, 0, sx, sy, R);
      gr.addColorStop(0, C.redGlow + '.9)'); gr.addColorStop(.25, C.redGlow + '.45)'); gr.addColorStop(1, C.redGlow + '0)');
      g.fillStyle = gr; g.beginPath(); g.arc(sx, sy, R, 0, TAU); g.fill();
      if (it.wash) { const W2 = 520 * s; const gw = g.createRadialGradient(sx, sy, 0, sx, sy, W2); gw.addColorStop(0, C.redGlow + `${0.18 * a})`); gw.addColorStop(1, C.redGlow + '0)'); g.fillStyle = gw; g.fillRect(sx - W2, sy - W2, W2 * 2, W2 * 2); }
    }
    g.fillStyle = it.glow ? '#ffd6cc' : C.red; g.beginPath(); g.arc(sx, sy, (it.glow ? 5 : 4) * s * k, 0, TAU); g.fill();
    if (it.ring) { g.strokeStyle = C.red; g.lineWidth = 2; g.beginPath(); g.arc(sx, sy, 16 * s * k, 0, TAU); g.stroke(); g.beginPath(); g.moveTo(sx - 26 * s, sy); g.lineTo(sx - 8 * s, sy); g.moveTo(sx + 8 * s, sy); g.lineTo(sx + 26 * s, sy); g.stroke(); }
    if (it.label) {
      g.font = font(F.mono(600), (it.size || 20) * s); g.letterSpacing = `${3 * s}px`; g.textBaseline = 'middle';
      const n = Math.floor(clamp((t - (it.t0 || 0) - 0.15) / 0.5) * it.label.length);
      g.fillStyle = it.glow ? '#ffd9d2' : 'rgba(225,120,105,.9)'; g.fillText(it.label.toUpperCase().slice(0, n), sx + 14 * s, sy);
      if (it.sub) { g.font = font(F.mono(400), (it.size || 20) * 0.75 * s); g.fillStyle = 'rgba(225,120,105,.75)'; g.fillText(it.sub.toUpperCase().slice(0, Math.max(0, n - 2)), sx + 14 * s, sy + 22 * s); }
    }
    g.restore();
  }

  function itemAnchor(scene, items, id, cam) {
    const it = items.find(i => i.id === id); if (!it) return null;
    const [x, y] = pos(scene, it); return proj(cam, x, y, it.z ?? (it.type === 'pin' || it.type === 'label' ? MZ(scene) : 0));
  }

  function drawThread(scene, cam, it, t, items) {
    const a = fade(it, t); if (a <= 0) return;
    const A = it.from ? (typeof it.from === 'string' ? itemAnchor(scene, items, it.from, cam) : proj(cam, ...(it.from.length === 2 && it.lonlatFrom ? lonlat(scene, ...it.from) : it.from), it.z ?? 0)) : null;
    const B = it.to ? (typeof it.to === 'string' ? itemAnchor(scene, items, it.to, cam) : proj(cam, ...(it.lonlatTo ? lonlat(scene, ...it.to) : it.to), it.z ?? 0)) : null;
    if (!A || !B) return;
    const k = prog(t, it.t0 ?? 0, it.dur ?? 0.9, 'io');
    g.save(); g.globalAlpha = a * 0.85; g.strokeStyle = C.red; g.lineWidth = it.width || 1.6;
    if (it.dashed !== false) g.setLineDash([7, 6]);
    g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(lerp(A[0], B[0], k), lerp(A[1], B[1], k)); g.stroke(); g.setLineDash([]);
    g.fillStyle = C.red; g.beginPath(); g.arc(A[0], A[1], 3, 0, TAU); g.fill(); if (k > 0.98) { g.beginPath(); g.arc(B[0], B[1], 3, 0, TAU); g.fill(); }
    g.restore();
  }

  function drawCard(scene, cam, it, t) {
    const spr = spriteFor(it); if (!spr) return;
    const a = fade(it, t); if (a <= 0) return;
    const z = it.z ?? 0.1; const [x, y] = pos(scene, it);
    // entrance: slide in from below/side with slight scale and rotation settle
    const k = prog(t, it.t0 ?? 0, it.inDur ?? 0.9, 'out');
    const ent = it.enter || 'drop';
    const ox = ent === 'left' ? -260 * (1 - k) : ent === 'right' ? 260 * (1 - k) : 0, oy = ent === 'drop' ? -120 * (1 - k) : ent === 'up' ? 160 * (1 - k) : 0;
    const [sx, sy, s] = proj(cam, x + ox, y + oy, z);
    const sc = s * (it.scale || 1) * (1 + 0.06 * (1 - k));
    const rot = (it.rot || 0) + 0.05 * (1 - k) + cam.rot;
    const blur = Math.abs(z - cam.focus) * (scene.dof ?? 9) * (it.blurMul ?? 1);
    g.save(); g.globalAlpha = a; g.translate(sx, sy); g.rotate(rot);
    // shadow
    g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = 40 * sc; g.shadowOffsetY = 14 * sc;
    const bs = blurred(spr, blur / Math.max(0.2, sc), it.id);
    g.drawImage(bs.c, -bs.pad * sc - spr.width / 2 * sc, -bs.pad * sc - spr.height / 2 * sc, bs.c.width * sc, bs.c.height * sc);
    g.shadowColor = 'transparent';
    // marks drawn on the card in its local space (sprite px)
    g.scale(sc, sc); g.translate(-spr.width / 2, -spr.height / 2);
    if (blur > 1 && (it.marks || []).length) g.filter = `blur(${Math.min(24, blur).toFixed(1)}px)`;
    for (const m of it.marks || []) {
      if (t < m.t0) continue; const mk2 = prog(t, m.t0, m.dur ?? 0.7, 'io');
      g.strokeStyle = C.red; g.fillStyle = C.red; g.globalAlpha = a * 0.92;
      let [mx, my, mw, mh] = m.rect || [0, 0, 100, 30];
      const meta = META[it.id]; if (m.line !== undefined && meta) { my = (meta.lineY[m.line] ?? my) - mh * 0.62; }
      if (m.kind === 'circle') handEllipse(g, mx + mw / 2, my + mh / 2, mw / 2 + 12, mh / 2 + 8, mk2, m.t0 * 31, m.width || 4);
      else if (m.kind === 'underline') handLine(g, mx, my + mh + 4, mx + mw, my + mh + 6, mk2, m.t0 * 17, m.width || 3.2);
      else if (m.kind === 'strike') handLine(g, mx, my + mh / 2, mx + mw, my + mh / 2 - 2, mk2, m.t0 * 13, m.width || 4);
      else if (m.kind === 'stamp') stamp(g, m.text || 'FAILED', mx + mw / 2, my + mh / 2, mw, clamp((t - m.t0) / 0.35), m.t0 * 7);
    }
    g.restore();
  }

  function drawNameTag(scene, cam, it, t, items) {
    const a = fade(it, t); if (a <= 0) return;
    let p; if (it.on) { const anc = itemAnchor(scene, items, it.on, cam); if (!anc) return; p = [anc[0] + (it.dx || 0), anc[1] + (it.dy || 0)]; } else { const [x, y] = pos(scene, it); p = proj(cam, x, y, it.z ?? 0.2); }
    const k = prog(t, it.t0 ?? 0, 0.35, 'out');
    g.save(); g.globalAlpha = a; g.font = font(F.mono(600), it.size || 28); g.letterSpacing = '3px';
    const tw = g.measureText(it.text.toUpperCase()).width; const pw = (tw + 34) * k, ph = (it.size || 28) * 1.6;
    if (it.leader) { g.strokeStyle = 'rgba(216,51,43,.8)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(p[0], p[1] + ph / 2); g.lineTo(p[0] - 60, p[1] + ph * 1.8); g.stroke(); }
    g.fillStyle = 'rgba(12,14,14,.92)'; g.fillRect(p[0], p[1], pw, ph);
    g.strokeStyle = 'rgba(255,255,255,.12)'; g.strokeRect(p[0], p[1], pw, ph);
    g.save(); g.beginPath(); g.rect(p[0], p[1], pw, ph); g.clip();
    g.fillStyle = '#f2efe6'; g.textBaseline = 'middle'; g.fillText(it.text.toUpperCase(), p[0] + 17, p[1] + ph / 2 + 1); g.restore();
    g.restore();
  }

  // ---------- screen overlays ----------
  function dimWorld(a) { if (a <= 0) return; g.fillStyle = `rgba(8,11,11,${a})`; g.fillRect(0, 0, W, H); }
  // data scenes can replace the board completely ("cover": true), on a near-black field like the reference
  function cover(o, a) { if (!o.cover) return; const gr = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W * 0.7); gr.addColorStop(0, `rgba(20,24,24,${a})`); gr.addColorStop(1, `rgba(6,8,8,${a})`); g.fillStyle = gr; g.fillRect(0, 0, W, H); }
  function yearCard(o, t) {
    const a = fade(o, t); if (a <= 0) return;
    dimWorld(a * (o.dim ?? 0.72));
    const k = prog(t, o.t0, 0.9, 'out'); const txt = String(o.text);
    // digits roll in from random digits
    let shown = ''; for (let i = 0; i < txt.length; i++) { const lock = o.t0 + 0.15 + i * 0.12; shown += t >= lock || !/\d/.test(txt[i]) ? txt[i] : String(Math.floor(hash(Math.floor(t * 24) + i * 7) * 10)); }
    g.save(); g.globalAlpha = a; g.textAlign = 'center'; g.textBaseline = 'middle';
    const size = o.size || 150; g.font = font(F.serif(300), size); g.letterSpacing = `${size * 0.22}px`;
    const x = o.x ?? W / 2, y = o.y ?? H / 2; g.fillStyle = '#ece8de'; g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 30;
    g.fillText(shown, x + size * 0.11, y); g.shadowBlur = 0;
    const tw = g.measureText(txt).width; const L = 260 * k;
    g.strokeStyle = 'rgba(216,51,43,.85)'; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(x - tw / 2 - 40 - L, y); g.lineTo(x - tw / 2 - 40, y); g.moveTo(x + tw / 2 + 40, y); g.lineTo(x + tw / 2 + 40 + L, y); g.stroke();
    if (Math.floor(t * 2) % 2 === 0 && t < o.t0 + 1.4) { g.fillStyle = '#ece8de'; g.fillRect(x + tw / 2 + 8, y - size * 0.4, 3, size * 0.8); }
    if (o.sub) { g.font = font(F.mono(400), 22); g.letterSpacing = '8px'; g.fillStyle = 'rgba(216,120,100,.9)'; g.fillText(o.sub.toUpperCase(), x, y + size * 0.62); }
    g.restore();
  }
  function statement(o, t) {
    const a = fade(o, t); if (a <= 0) return;
    dimWorld(a * (o.dim ?? 0.82));
    g.save(); g.globalAlpha = a; g.textBaseline = 'alphabetic';
    const lines = o.lines || [];
    const sz = L => L.size || (L.style === 'serif' ? 96 : 34);
    // baselines: each gap = 0.55 x this line's size + 1.0 x the next line's size; the block is centred
    const ys = [0]; for (let i = 1; i < lines.length; i++) ys.push(ys[i - 1] + sz(lines[i - 1]) * 0.55 + sz(lines[i]) * 1.0);
    const blockH = ys[ys.length - 1]; const yTop = (o.y ?? H / 2 + sz(lines[0]) * 0.35) - blockH / 2;
    let li = 0;
    for (const L of lines) {
      const y = yTop + ys[li++];
      if (t < (L.t0 ?? o.t0)) continue;
      const isSerif = L.style === 'serif'; const size = L.size || (isSerif ? 96 : 34);
      g.font = isSerif ? font(F.serif(500), size) : font(F.mono(600), size); g.letterSpacing = `${size * (isSerif ? 0.12 : 0.12)}px`;
      const n = isSerif ? L.text.length : Math.floor(clamp((t - (L.t0 ?? o.t0)) / Math.max(0.3, L.text.length * 0.035)) * L.text.length);
      const ka = isSerif ? prog(t, L.t0 ?? o.t0, 0.7, 'out') : 1;
      const x = o.x ?? W / 2; const tw = g.measureText(L.text).width; const x0 = (o.align === 'left' ? x : x - tw / 2);
      g.globalAlpha = a * ka * (L.dimAt && t > L.dimAt ? 0.5 : 1);
      g.fillStyle = L.color || '#efece4';
      const shownTxt = L.text.slice(0, n);
      if (L.redTail) { const body = shownTxt.replace(/[.!?]$/, ''); g.fillText(body, x0, y + (1 - ka) * 20); if (shownTxt.length > body.length) { g.fillStyle = C.red; g.fillText(shownTxt.slice(body.length), x0 + g.measureText(body).width, y + (1 - ka) * 20); } }
      else g.fillText(shownTxt, x0, y + (1 - ka) * 20);
      if (L.strike && t > L.strike.t0) {
        const pre = g.measureText(L.text.slice(0, L.strike.from)).width, sw = g.measureText(L.text.slice(L.strike.from, L.strike.to)).width;
        const kk = prog(t, L.strike.t0, 0.35, 'out'); g.strokeStyle = C.red; g.lineWidth = Math.max(2.5, size * 0.07); g.globalAlpha = a;
        g.beginPath(); g.moveTo(x0 + pre - 4, y - size * 0.32); g.lineTo(x0 + pre - 4 + (sw + 8) * kk, y - size * 0.34); g.stroke();
        g.fillStyle = 'rgba(216,51,43,1)'; g.globalAlpha = a * kk * 0.6; g.fillText(L.text.slice(L.strike.from, L.strike.to), x0 + pre, y);
      }
    }
    g.restore();
  }
  const fmt = (n, dec = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  function counter(o, t) {
    const a = fade(o, t); if (a <= 0) return; cover(o, a);
    if (o.dim) dimWorld(a * o.dim);
    const k = (E[o.ease || 'in'] || E.in)(clamp((t - o.t0) / ((o.t1 ?? o.t0 + 3) - o.t0 - 0.3)));
    const v = o.log ? Math.exp(lerp(Math.log(Math.max(1, o.from || 1)), Math.log(o.to), k)) : lerp(o.from || 0, o.to, k);
    g.save(); g.globalAlpha = a; const x = o.x ?? 60, y = o.y ?? 120;
    g.fillStyle = 'rgba(10,12,12,.55)'; g.fillRect(x - 14, y - 46, (o.w || 460), 86);
    g.strokeStyle = 'rgba(255,255,255,.12)'; g.beginPath(); g.moveTo(x - 14, y - 46); g.lineTo(x - 14, y + 40); g.stroke();
    g.font = font(F.mono(400), 15); g.letterSpacing = '4px'; g.fillStyle = 'rgba(210,215,212,.6)'; g.fillText((o.label || '').toUpperCase(), x, y - 24);
    g.font = font(F.mono(600), o.size || 40); g.letterSpacing = '2px'; g.fillStyle = o.red ? C.red : '#efece4';
    g.fillText((o.prefix || '') + fmt(v, o.decimals || 0) + (o.suffix || ''), x, y + 22); g.restore();
  }
  function network(o, t) {
    const a = fade(o, t); if (a <= 0) return; cover(o, a);
    dimWorld(a * (o.dim ?? 0.85));
    const L = o.layers || [4, 7, 7, 3]; const x0 = o.x ?? W * 0.42, y0 = o.y ?? H * 0.18, w = o.w ?? W * 0.45, h = o.h ?? H * 0.6;
    const cols = L.map((n, i) => Array.from({ length: n }, (_, j) => [x0 + (w * i) / (L.length - 1), y0 + (h * (j + 0.5)) / n]));
    const k = prog(t, o.t0, 1.2, 'out');
    g.save(); g.globalAlpha = a;
    g.lineWidth = 0.7;
    for (let i = 0; i < cols.length - 1; i++) for (const p of cols[i]) for (const q of cols[i + 1]) {
      const hot = hash(p[1] * 3 + q[1] + i) > 0.82 && t > o.t0 + 1.5; g.strokeStyle = hot ? `rgba(216,51,43,${0.55 * k})` : `rgba(200,210,205,${0.13 * k})`;
      g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(lerp(p[0], q[0], clamp(k * 1.2 - i * 0.15)), lerp(p[1], q[1], clamp(k * 1.2 - i * 0.15))); g.stroke();
    }
    // pulses travelling left to right
    const T = t - o.t0;
    for (let n = 0; n < (o.pulses ?? 14); n++) {
      const ph = (T * 0.45 + hash(n * 9.1)) % 1; const seg = Math.floor(ph * (cols.length - 1)); const u = (ph * (cols.length - 1)) % 1;
      const A = cols[seg][Math.floor(hash(n * 3 + seg) * cols[seg].length)], B = cols[seg + 1][Math.floor(hash(n * 5 + seg) * cols[seg + 1].length)];
      g.fillStyle = 'rgba(255,90,70,.9)'; g.beginPath(); g.arc(lerp(A[0], B[0], u), lerp(A[1], B[1], u), 2.6, 0, TAU); g.fill();
    }
    cols.forEach((col, i) => col.forEach((p, j) => {
      const on = 0.5 + 0.5 * Math.sin(T * 3 + i * 1.7 + j * 2.3);
      g.strokeStyle = 'rgba(230,232,228,.75)'; g.lineWidth = 1.3; g.beginPath(); g.arc(p[0], p[1], 7 * k, 0, TAU); g.stroke();
      g.fillStyle = `rgba(240,240,236,${0.15 + 0.7 * on * (T > 1.2 ? 1 : 0)})`; g.beginPath(); g.arc(p[0], p[1], 4.5 * k, 0, TAU); g.fill();
    }));
    g.restore();
  }
  function bez(p, u) { const [a, b, c, d] = p; const m = 1 - u; return [m * m * m * a[0] + 3 * m * m * u * b[0] + 3 * m * u * u * c[0] + u * u * u * d[0], m * m * m * a[1] + 3 * m * m * u * b[1] + 3 * m * u * u * c[1] + u * u * u * d[1]]; }
  function stream(o, t) {
    const a = fade(o, t); if (a <= 0) return; cover(o, a);
    if (o.dim) dimWorld(a * o.dim);
    const P = o.curve || [[W * 0.15, H * 0.75], [W * 0.4, H * 0.7], [W * 0.55, H * 0.55], [W * 0.78, H * 0.38]];
    const k = prog(t, o.t0, o.grow ?? 2.5, 'io'); const N = o.count || 2200; const spread = o.spread ?? 34;
    g.save(); g.globalAlpha = a;
    for (let i = 0; i < N; i++) {
      const u = hash(i * 1.37); if (u > k) continue;
      const [x, y] = bez(P, u); const s2 = spread * (0.3 + u) * (o.fan ? 1 + u * 3 : 1);
      const jx = (hash(i * 7.7) - 0.5) * s2 * 2 + Math.sin(t * 0.8 + i) * 1.5, jy = (hash(i * 3.3) - 0.5) * s2 + Math.cos(t * 0.7 + i) * 1.5;
      const r = 0.6 + hash(i * 1.9) * 1.6; g.fillStyle = `rgba(235,235,230,${0.35 + hash(i) * 0.6})`; g.fillRect(x + jx, y + jy, r, r);
    }
    if (o.target) {
      const [ex, ey] = bez(P, k); g.strokeStyle = 'rgba(216,51,43,.85)'; g.setLineDash([6, 6]); g.lineWidth = 1.5;
      const kt = prog(t, o.t0 + (o.grow ?? 2.5) * 0.6, 1.2, 'io');
      g.beginPath(); g.moveTo(ex, ey); g.lineTo(lerp(ex, o.target[0], kt), lerp(ey, o.target[1], kt)); g.stroke(); g.setLineDash([]);
      if (kt > 0.97) { g.fillStyle = C.red; g.beginPath(); g.arc(o.target[0], o.target[1], 5, 0, TAU); g.fill(); g.strokeStyle = C.red; g.beginPath(); g.arc(o.target[0], o.target[1], 11, 0, TAU); g.stroke(); }
    }
    if (o.axis !== false) { g.strokeStyle = 'rgba(255,255,255,.12)'; g.lineWidth = 1; g.beginPath(); g.moveTo(W * 0.12, H * 0.86); g.lineTo(W * 0.86, H * 0.86); g.stroke(); }
    g.restore();
  }
  const HT = {};
  function halftone(o, t) {
    const a = fade(o, t); if (a <= 0) return; cover(o, a); const im = img(o.src);
    const x = o.x ?? W * 0.55, y = o.y ?? H * 0.2, w = o.w ?? 600, h = o.h ?? 600, cell = o.cell ?? 9;
    if (!HT[o.src || o.id] ) {
      const c = mk(Math.ceil(w / cell), Math.ceil(h / cell)), cg = c.getContext('2d');
      if (im) { cg.filter = 'grayscale(1) contrast(1.3)'; const s = Math.max(c.width / im.naturalWidth, c.height / im.naturalHeight); cg.drawImage(im, (c.width - im.naturalWidth * s) / 2, (c.height - im.naturalHeight * s) / 2, im.naturalWidth * s, im.naturalHeight * s); }
      else { const gr = cg.createRadialGradient(c.width / 2, c.height * 0.45, 2, c.width / 2, c.height * 0.45, c.width * 0.5); gr.addColorStop(0, '#ccc'); gr.addColorStop(1, '#000'); cg.fillStyle = gr; cg.fillRect(0, 0, c.width, c.height); }
      HT[o.src || o.id] = { c, d: cg.getImageData(0, 0, c.width, c.height).data };
    }
    const { c, d } = HT[o.src || o.id]; const k = prog(t, o.t0, 1.4, 'out');
    if (o.dim) dimWorld(a * o.dim);
    g.save(); g.globalAlpha = a; const cut = o.cut ?? 0.3;
    for (let j = 0; j < c.height; j++) for (let i = 0; i < c.width; i++) {
      const mask = 1 - clamp((Math.hypot((i / c.width - 0.5) * 1.6, (j / c.height - 0.45) * 1.3) - 0.45) / 0.2);
      const L = clamp((d[(j * c.width + i) * 4] / 255 - cut) / (1 - cut)) * mask; if (L < 0.05) continue;
      if (hash(i * 13 + j * 7) > k * 1.15) continue;
      g.fillStyle = `rgba(235,235,230,${0.35 + L * 0.65})`; g.beginPath(); g.arc(x + i * cell, y + j * cell, (cell * 0.5) * Math.sqrt(L), 0, TAU); g.fill();
    }
    if (o.mark) { const [mx, my] = o.mark; const gr = g.createRadialGradient(x + mx, y + my, 0, x + mx, y + my, 40); gr.addColorStop(0, 'rgba(216,51,43,.85)'); gr.addColorStop(1, 'rgba(216,51,43,0)'); g.fillStyle = gr; g.beginPath(); g.arc(x + mx, y + my, 40, 0, TAU); g.fill(); }
    g.restore();
  }
  function leak(o, t) {
    const d = o.dur ?? 1.4; const u = (t - o.t) / d; if (u < 0 || u > 1) return;
    const a = Math.sin(u * Math.PI) * (o.strength ?? 0.55);
    const gr = g.createRadialGradient(W * 0.5, H * 0.55, 0, W * 0.5, H * 0.55, W * 0.7);
    gr.addColorStop(0, `rgba(196,110,50,${a})`); gr.addColorStop(0.6, `rgba(120,60,25,${a * 0.5})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.save(); g.globalCompositeOperation = 'screen'; g.fillStyle = gr; g.fillRect(0, 0, W, H); g.restore();
  }

  function timelineBar(scene, t) {
    const tl = scene.timeline; if (!tl) return;
    const y = H - 46, x0 = 120, x1 = W - 120;
    const yr = (keyed(tl.marks, t, ['year']) || {}).year ?? tl.from;
    const X = v => lerp(x0, x1, (v - tl.from) / (tl.to - tl.from));
    g.save(); g.globalAlpha = 0.7;
    g.strokeStyle = 'rgba(200,210,205,.18)'; g.lineWidth = 1; g.beginPath(); g.moveTo(x0, y); g.lineTo(x1, y); g.stroke();
    const step = tl.step || 10;
    for (let v = Math.ceil(tl.from / step) * step; v <= tl.to; v += step) { g.beginPath(); g.moveTo(X(v), y - 4); g.lineTo(X(v), y + 4); g.stroke(); }
    for (let v = Math.ceil(tl.from / (step / 5)) * (step / 5); v <= tl.to; v += step / 5) { g.fillStyle = 'rgba(200,210,205,.18)'; g.fillRect(X(v), y - 1, 1, 2); }
    const mx = X(yr); g.strokeStyle = C.red; g.lineWidth = 1.5; g.beginPath(); g.moveTo(mx, y - 12); g.lineTo(mx, y + 8); g.stroke();
    g.fillStyle = 'rgba(216,51,43,.95)'; g.font = font(F.mono(400), 14); g.textAlign = 'center'; g.fillText(String(Math.round(yr)), mx, y - 20);
    g.restore();
  }
  function hud(scene, t) {
    const h = scene.hud; if (!h) return;
    g.save(); g.strokeStyle = 'rgba(230,230,225,.28)'; g.lineWidth = 1.5; const m = 40, L = 26;
    for (const [x, y, sx, sy] of [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m - 30, 1, -1], [W - m, H - m - 30, -1, -1]]) { g.beginPath(); g.moveTo(x, y + sy * L); g.lineTo(x, y); g.lineTo(x + sx * L, y); g.stroke(); }
    g.font = font(F.mono(400), 15); g.fillStyle = 'rgba(230,230,225,.45)'; g.letterSpacing = '3px';
    if (h.rec !== false) { g.fillText('REC', m + 34, m + 20); if (Math.floor(t * 1.5) % 2 === 0) { g.fillStyle = C.red; g.beginPath(); g.arc(m + 22, m + 15, 5, 0, TAU); g.fill(); } }
    if (h.timecode !== false) { const f = Math.floor(t * 30); const tc = [Math.floor(t / 3600), Math.floor(t / 60) % 60, Math.floor(t) % 60, f % 30].map(v => String(v).padStart(2, '0')).join(':'); g.fillStyle = 'rgba(230,230,225,.45)'; g.textAlign = 'right'; g.fillText((h.start || '14:22:') + tc.slice(6), W - m - 30, m + 20); }
    g.restore();
  }
  function dust(scene, t) {
    if (scene.dust === false) return; g.save();
    for (let i = 0; i < 90; i++) {
      const x = ((hash(i) * W + t * (8 + hash(i * 2) * 14)) % (W + 40)) - 20, y = ((hash(i * 3) * H - t * (3 + hash(i * 5) * 6)) % H + H) % H;
      const s = 0.8 + hash(i * 7) * 2.2; g.fillStyle = `rgba(220,225,220,${0.05 + hash(i * 11) * 0.18})`; g.beginPath(); g.arc(x, y, s, 0, TAU); g.fill();
    }
    g.restore();
  }
  let GRAIN = null;
  function finish(scene, t, frame) {
    // vignette + grade
    const v = g.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.72);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.72)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
    // grain: a few pre-made tiles, chosen per frame (deterministic)
    if (!GRAIN) { GRAIN = []; for (let n = 0; n < 6; n++) { const c = mk(256, 256), cg = c.getContext('2d'), d = cg.createImageData(256, 256), r = RNG(n + 1); for (let i = 0; i < d.data.length; i += 4) { const q = r() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = q; d.data[i + 3] = 14; } cg.putImageData(d, 0, 0); GRAIN.push(g.createPattern(c, 'repeat')); } }
    g.save(); g.globalCompositeOperation = 'overlay'; g.fillStyle = GRAIN[frame % GRAIN.length]; g.translate((frame * 37) % 256, (frame * 91) % 256); g.fillRect(-256, -256, W + 512, H + 512); g.restore();
    // fade in/out of the whole piece
    const D = scene.duration; const f = Math.min(clamp(t / 0.6), clamp((D - t) / 0.8));
    if (f < 1) { g.fillStyle = `rgba(0,0,0,${1 - f})`; g.fillRect(0, 0, W, H); }
  }

  function render(scene, t) {
    if (!cv) { cv = document.getElementById('c'); g = cv.getContext('2d'); }
    W = scene.width || 1920; H = scene.height || 1080; if (cv.width !== W) { cv.width = W; cv.height = H; }
    const frame = Math.round(t * (scene.fps || 30));
    g.setTransform(1, 0, 0, 1, 0, 0); g.letterSpacing = '0px'; g.filter = 'none'; g.globalAlpha = 1; g.textAlign = 'left';
    const bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, C.bg2); bg.addColorStop(1, C.bg); g.fillStyle = bg; g.fillRect(0, 0, W, H);
    const cam = camAt(scene, t);
    const items = scene.items || [];
    if (scene.map !== false) drawMap(scene, cam, t);
    // depth sort: far first
    const order = items.filter(i => vis(i, t)).sort((a, b) => (a.z ?? 0) - (b.z ?? 0));
    for (const it of order) {
      g.save();
      switch (it.type) {
        case 'label': drawLabel(scene, cam, it, t); break;
        case 'pin': drawPin(scene, cam, it, t); break;
        case 'thread': drawThread(scene, cam, it, t, items); break;
        case 'photo': case 'doc': case 'news': drawCard(scene, cam, it, t); break;
        case 'nametag': break; // drawn after cards
      }
      g.restore();
    }
    dust(scene, t);
    for (const it of order) if (it.type === 'nametag') drawNameTag(scene, cam, it, t, items);
    for (const o of scene.overlays || []) {
      if (!vis(o, t)) continue; g.save();
      ({ year: yearCard, statement, counter, network, stream, halftone }[o.type] || (() => {}))(o, t);
      g.restore();
    }
    for (const l of scene.leaks || []) leak(l, t);
    timelineBar(scene, t); hud(scene, t);
    finish(scene, t, frame);
  }

  window.VX = { render, preload, lonlat: (s, a, b) => lonlat(s, a, b) };
})();
