#!/usr/bin/env python3
"""Pixel Lessons Documentary: join the rendered sections into one video on the voiceover's timeline.

Usage:  python3 assemble.py plan.json            (full video)
        python3 assemble.py plan.json --sample   (only the sections marked "sample": true)

plan.json
{
  "voiceover": ["vo/part1.mp3", "vo/part2.mp3"],      // one or more files, played back to back
  "out": "build/final.mp4",
  "music": true,                     // synthesized drone bed under everything (false = effects only)
  "music_file": null,                // or your own music track (looped, ducked under the voice)
  "music_db": -20, "sfx_db": -4, "lufs": -14,
  "sections": [
    { "id": "S01", "style": "vox-explainer", "video": "sections/S01.mp4", "start": 0.0, "end": 12.4,
      "cues": "sections/S01.cues.json",          // optional SFX cues (times relative to the section)
      "audio": "sections/S01_sfx.wav", "audio_db": -6,   // optional sound made by the style itself
      "in": "cut", "in_dur": 0.5,                // transition INTO this section: cut | dissolve | dip | wipe | whip | zoom
      "trim_start": 0, "sample": true }
  ]
}

Every section is conformed to 1920x1080, 30 fps, yuv420p. A section's clip must cover end - start seconds
(the last frame is held if it is short). Transitions overlap the end of the previous section, so the total
length and the sync with the voiceover never change.
"""
import json, os, subprocess, sys, tempfile, shutil

W, H, FPS = 1920, 1080, 30
XF = {'dissolve': 'fade', 'dip': 'fadeblack', 'wipe': 'wipeleft', 'whip': 'smoothleft', 'zoom': 'zoomin', 'leak': 'fadewhite'}
HERE = os.path.dirname(os.path.abspath(__file__))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"ffmpeg failed:\n{' '.join(cmd)}\n{r.stderr[-2500:]}")
    return r

def probe(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    plan_path = os.path.abspath(sys.argv[1]); base = os.path.dirname(plan_path)
    P = json.load(open(plan_path, encoding='utf-8'))
    A = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    secs = sorted(P['sections'], key=lambda s: s['start'])
    sample = '--sample' in sys.argv
    if sample:
        secs = [s for s in secs if s.get('sample')] or secs[:2]
    out = A(P.get('out', 'build/final.mp4'))
    if sample: out = out.replace('.mp4', '') + '_sample.mp4'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='pl-asm-')
    t0, t1 = secs[0]['start'], secs[-1]['end']
    # sections in a sample may not be contiguous: lay them out back to back on a local timeline
    local, cur = [], 0.0
    for s in secs:
        d = s['end'] - s['start']; local.append((cur, cur + d)); cur += d
    total = cur

    # 1. conform each section; extend it by the next section's transition so cross-fades don't eat time
    parts = []
    for k, s in enumerate(secs):
        d = s['end'] - s['start']
        nxt = secs[k + 1] if k + 1 < len(secs) else None
        ext = nxt.get('in_dur', 0.5) if nxt and nxt.get('in', 'cut') in XF else 0
        src = A(s['video']); need = d + ext
        have = probe(src) - s.get('trim_start', 0)
        vf = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,fps={FPS},setsar=1,format=yuv420p"
        if have < need - 0.02: vf += f",tpad=stop_mode=clone:stop_duration={need - have + 0.1:.3f}"
        p = os.path.join(tmp, f'p{k:03d}.mp4')
        run(['ffmpeg', '-y', '-v', 'error', '-ss', str(s.get('trim_start', 0)), '-i', src, '-t', f'{need:.3f}', '-an', '-vf', vf,
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', p])
        parts.append((p, d, ext))
        print(f"section {s['id']:>6} {s['style']:<20} {d:6.2f} s" + (f"  (+{ext:.2f} s for the next transition)" if ext else ''))

    # 2. join: concat for cuts, xfade chain when there are transitions
    video = os.path.join(tmp, 'video.mp4')
    if all(s.get('in', 'cut') not in XF for s in secs[1:]):
        lst = os.path.join(tmp, 'list.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p, _, _ in parts))
        run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video])
    else:
        cmd = ['ffmpeg', '-y', '-v', 'error']
        for p, _, _ in parts: cmd += ['-i', p]
        chain, last, off = [], '[0:v]', 0.0
        for k in range(1, len(parts)):
            s = secs[k]; off += parts[k - 1][1]
            if s.get('in', 'cut') in XF:
                dd = s.get('in_dur', 0.5)
                chain.append(f"{last}[{k}:v]xfade=transition={XF[s['in']]}:duration={dd}:offset={off:.3f}[v{k}]")
            else:
                # a hard cut inside an xfade chain: a 1-frame fade is invisible
                chain.append(f"{last}[{k}:v]xfade=transition=fade:duration={1 / FPS:.4f}:offset={off - 1 / FPS:.3f}[v{k}]")
            last = f'[v{k}]'
        cmd += ['-filter_complex', ';'.join(chain), '-map', last, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', video]
        run(cmd)

    # 3. voiceover on the same timeline (cut to the sections when making a sample)
    vos = P.get('voiceover', [])
    vos = [vos] if isinstance(vos, str) else vos
    vo = os.path.join(tmp, 'vo.wav')
    if vos:
        ins = sum((['-i', A(v)] for v in vos), [])
        run(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ''.join(f'[{i}:a]' for i in range(len(vos))) + f'concat=n={len(vos)}:v=0:a=1,aresample=48000,aformat=channel_layouts=mono[a]', '-map', '[a]', os.path.join(tmp, 'vo_full.wav')])
        if sample:
            segs = ''.join(f"[0:a]atrim={s['start']}:{s['end']},asetpts=PTS-STARTPTS[s{i}];" for i, s in enumerate(secs))
            run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(tmp, 'vo_full.wav'), '-filter_complex', segs + ''.join(f'[s{i}]' for i in range(len(secs))) + f'concat=n={len(secs)}:v=0:a=1[a]', '-map', '[a]', vo])
        else:
            run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(tmp, 'vo_full.wav'), '-t', f'{total:.3f}', '-af', 'apad', vo])
    else:
        run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', f'{total:.3f}', vo])

    # 4. effects + music bed: merge each section's cues onto the local timeline
    C = {'duration': round(total, 3), 'music': bool(P.get('music', True)) and not P.get('music_file')}
    def put(key, val): C.setdefault(key, []).append(val)
    for (a, _), s in zip(local, secs):
        if s.get('cues') and os.path.exists(A(s['cues'])):
            cu = json.load(open(A(s['cues']))); ts = s.get('trim_start', 0); L = s['end'] - s['start']
            for key, vals in cu.items():
                if not isinstance(vals, list): continue
                for v in vals:   # cue times are relative to the section's own clip: shift by its trim and keep what is on screen
                    if isinstance(v, (int, float)):
                        if 0 <= v - ts < L: put(key, round(a + v - ts, 3))
                    elif isinstance(v, list) and len(v) == 2 and 0 <= v[0] - ts < L:
                        if key in ('type',): put(key, [round(a + v[0] - ts, 3), v[1]])   # [start, n_chars]
                        elif key in ('film', 'engine', 'tick'): put(key, [round(a + v[0] - ts, 3), round(a + min(v[1] - ts, L), 3)])
                        else: put(key, [round(a + v[0] - ts, 3), v[1]])
        if s.get('in', 'cut') != 'cut': put('whoosh', round(max(0, a - 0.25), 3))
    cues = os.path.join(tmp, 'cues.json'); json.dump(C, open(cues, 'w'))
    bed = os.path.join(tmp, 'bed.wav')
    run([sys.executable, os.path.join(HERE, 'sound_bed.py'), cues, bed])

    # 5. mix: voice on top, bed + section audio + optional music ducked under it, then loudness
    ins = ['-i', video, '-i', vo, '-i', bed]; fx = []; extra = []
    n = 3
    for (a, _), s in zip(local, secs):
        if s.get('audio') and os.path.exists(A(s['audio'])):
            ins += ['-i', A(s['audio'])]
            fx.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{s['end'] - s['start']:.3f},volume={s.get('audio_db', -6)}dB,adelay={int(a * 1000)}:all=1[x{n}]")
            extra.append(f'[x{n}]'); n += 1
    if P.get('music_file'):
        ins += ['-stream_loop', '-1', '-i', A(P['music_file'])]
        fx.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{total:.3f},volume={P.get('music_db', -20)}dB[x{n}]"); extra.append(f'[x{n}]'); n += 1
    fx.append(f"[2:a]volume={P.get('sfx_db', -4)}dB[bed]")
    under = ''.join(['[bed]'] + extra)
    fx.append(f"{under}amix=inputs={1 + len(extra)}:normalize=0:duration=first[und]")
    fx.append("[1:a]asplit=2[v1][v2]")
    fx.append("[und][v1]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck]")
    fx.append("[duck][v2]amix=inputs=2:normalize=0:duration=first[a]")
    mix = os.path.join(tmp, 'mix.wav')
    run(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(fx), '-map', '[a]', '-t', f'{total:.3f}', '-ar', '48000', mix])
    # two-pass loudness normalisation (one pass undershoots on short videos)
    I = P.get('lufs', -14)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix, '-af', f'loudnorm=I={I}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    ln = (f"loudnorm=I={I}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-i', mix, '-af', ln + ',aresample=48000', '-map', '0:v', '-map', '1:a', '-t', f'{total:.3f}',
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'\nwrote {out}  ({total:.1f} s, {len(secs)} sections)')

if __name__ == '__main__':
    main()
