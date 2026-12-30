#!/usr/bin/env node
// Pixel Lessons Vox Explainer renderer: scene JSON -> silent MP4, stills or a contact sheet.
// Usage:
//   node render.mjs scene.json out.mp4 [--from 0] [--to 12] [--workers 4] [--scale 0.5]
//   node render.mjs scene.json sheet.jpg --contact [--every 2]     (one still every N seconds, tiled)
//   node render.mjs scene.json frame.png --still 4.2               (one full-size frame)
// It also writes <out>.cues.json: sound-effect cues for scripts/sound_bed.py of the combined skill.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
let chromium;
for (const base of [here, process.cwd(), path.join(here, '..'), ...(process.env.NODE_PATH || '').split(path.delimiter).filter(Boolean)]) {
  try { ({ chromium } = require(require.resolve('playwright', { paths: [base] }))); break; } catch {}
}
if (!chromium) { console.error('Playwright is not installed. Run setup (npm install && npx playwright install chromium).'); process.exit(1); }

const args = process.argv.slice(2);
const flag = (n, d) => { const i = args.indexOf('--' + n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const [specPath, outPath] = args;
if (!specPath || !outPath) { console.error('usage: render.mjs scene.json out.mp4|sheet.jpg|frame.png [--contact] [--still t] [--from s] [--to s] [--workers n]'); process.exit(1); }
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
spec.width = spec.width || 1920; spec.height = spec.height || 1080; spec.fps = spec.fps || 30;
const W = spec.width, H = spec.height, FPS = +flag('fps', spec.fps), scale = +flag('scale', 1);
const dir = path.dirname(path.resolve(specPath));
// local images are inlined as data URLs so the canvas can read their pixels (halftone) without cross-origin errors
const MIME = { '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif' };
const url = p => {
  if (/^(https?:|data:)/.test(p)) return p;
  const f = path.resolve(dir, p.replace(/^file:\/\//, ''));
  if (!fs.existsSync(f)) { console.warn('missing image (a placeholder will be drawn):', p); return 'missing:' + p; }
  return `data:${MIME[path.extname(f).toLowerCase()] || 'image/png'};base64,` + fs.readFileSync(f).toString('base64');
};
(function fix(o) { if (!o || typeof o !== 'object') return; for (const k of Object.keys(o)) { if (k === 'src' && typeof o[k] === 'string') o[k] = url(o[k]); else fix(o[k]); } })(spec);
const D = spec.duration;

async function open() {
  const browser = await chromium.launch({ args: ['--disable-gpu-vsync', '--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
  page.on('pageerror', e => { console.error('[engine]', e.message); process.exit(1); });
  await page.goto(pathToFileURL(path.join(here, '..', 'engine', 'index.html')).href);
  await page.evaluate(s => window.VX.preload(s), spec);
  return { browser, page };
}
const shot = async (page, t, type = 'jpeg') => { await page.evaluate(([s, t]) => window.VX.render(s, t), [spec, t]); return page.screenshot(type === 'png' ? { type, timeout: 180000 } : { type, quality: 93, timeout: 180000 }); };
function ff(argv, feed) {
  return new Promise((res, rej) => {
    const p = spawn('ffmpeg', ['-y', '-v', 'error', ...argv], { stdio: [feed ? 'pipe' : 'ignore', 'inherit', 'inherit'] });
    p.on('close', c => (c ? rej(new Error('ffmpeg exit ' + c)) : res())); if (feed) feed(p.stdin);
  });
}

// automatic SFX cues (seconds) in the combined skill's cue format
function cues() {
  const c = { duration: D, whoosh: [], type: [], thud: [], shot: [], scratch: [], tension: [], tick: [], pop: [] };
  let prev = null;
  for (const k of spec.camera || []) { if (prev && Math.hypot(k.x - prev.x, k.y - prev.y) > 300) c.whoosh.push(Math.max(0, prev.t + 0.05)); prev = k; }
  for (const it of spec.items || []) {
    if (['photo', 'doc', 'news'].includes(it.type)) c.whoosh.push(it.t0 ?? 0);
    if (it.type === 'pin' && it.label) c.type.push([(it.t0 ?? 0) + 0.15, Math.min(16, it.label.length)]);
    if (it.type === 'nametag') c.type.push([it.t0 ?? 0, Math.min(16, it.text.length)]);
    for (const m of it.marks || []) { if (m.kind === 'stamp') c.thud.push(m.t0); else c.scratch.push([m.t0, m.dur ?? 0.7]); }
  }
  for (const o of spec.overlays || []) {
    if (o.type === 'year') { c.thud.push(o.t0); c.tension.push(o.t0 + 0.5); }
    if (o.type === 'statement') for (const L of o.lines || []) { if (L.style !== 'serif') c.type.push([L.t0 ?? o.t0, Math.min(24, L.text.length)]); else c.thud.push(L.t0 ?? o.t0); if (L.strike) c.scratch.push([L.strike.t0, 0.35]); }
    if (o.type === 'counter') c.tick.push([o.t0, (o.t1 ?? o.t0 + 3)]);
  }
  for (const l of spec.leaks || []) c.whoosh.push(l.t);
  return c;
}

if (flag('still', false) !== false) {
  const { browser, page } = await open(); fs.writeFileSync(outPath, await shot(page, +flag('still', 0), 'png')); await browser.close();
} else if (flag('contact', false)) {
  const every = +flag('every', 2); const { browser, page } = await open();
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'vx-')); let n = 0;
  for (let t = 0.5; t < D; t += every) fs.writeFileSync(path.join(tmp, `f${String(n++).padStart(3, '0')}.jpg`), await shot(page, t));
  await browser.close();
  const cols = Math.min(4, n), rows = Math.ceil(n / cols);
  await ff(['-i', path.join(tmp, 'f%03d.jpg'), '-vf', `scale=480:-1,tile=${cols}x${rows}:padding=4:color=black`, '-frames:v', '1', '-q:v', '3', outPath]);
  fs.rmSync(tmp, { recursive: true });
} else {
  const from = +flag('from', 0), to = Math.min(+flag('to', D), D);
  const total = Math.round((to - from) * FPS);
  const workers = Math.max(1, Math.min(+flag('workers', Math.max(1, Math.floor(os.cpus().length / 2))), 8));
  const tmp = fs.mkdtempSync(path.join(path.dirname(path.resolve(outPath)), '.vx-'));
  const per = Math.ceil(total / workers);
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    const a = w * per, b = Math.min(total, a + per); if (a >= b) return;
    const { browser, page } = await open();
    await ff(['-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', path.join(tmp, `p${w}.mp4`)], async stdin => {
      for (let f = a; f < b; f++) { const buf = await shot(page, from + f / FPS); if (!stdin.write(buf)) await new Promise(r => stdin.once('drain', r)); if (w === 0 && f % FPS === 0) process.stdout.write(`\rframe ${f}/${per}`); }
      stdin.end();
    });
    await browser.close();
  }));
  const list = path.join(tmp, 'list.txt');
  fs.writeFileSync(list, Array.from({ length: workers }, (_, w) => `file '${path.join(tmp, `p${w}.mp4`)}'`).filter(l => fs.existsSync(l.slice(6, -1))).join('\n'));
  await ff(['-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', outPath]);
  fs.rmSync(tmp, { recursive: true });
  fs.writeFileSync(outPath.replace(/\.mp4$/, '') + '.cues.json', JSON.stringify(cues(), null, 1));
  console.log(`\nwrote ${outPath} (${(to - from).toFixed(1)} s, silent) and its .cues.json`);
}
