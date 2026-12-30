#!/usr/bin/env python3
"""Pixel Lessons Documentary: voiceover -> sentence (and word) timing for the whole video.

Usage:
  python3 align.py script.txt timing.json vo.mp3 [vo_part2.mp3 ...]

script.txt  The narration exactly as spoken. Blank lines separate the parts when there are several
            voiceover files (one paragraph block per file, in order).
timing.json {"duration": D, "method": "...", "files": [{"path", "offset", "duration"}],
             "sentences": [{"i", "t0", "t1", "text", "file"}], "words": [{"w", "t0", "t1"}]}
            All times are on ONE timeline: part 2 starts where part 1 ends.

Method: faster-whisper word timestamps when it is installed and its model can load (most accurate);
otherwise syllable-weighted estimates snapped to the pauses found by ffmpeg silencedetect.
Always check the result: the script prints every sentence start so you can compare with the audio.
"""
import json, re, subprocess, sys

def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode().strip())

def silences(f, db=-35, d=0.22):
    log = subprocess.run(['ffmpeg', '-i', f, '-af', f'silencedetect=n={db}dB:d={d}', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    return list(zip(st, en))

def split_sentences(text):
    text = re.sub(r'\s+', ' ', text).strip()
    return [s.strip() for s in re.split(r'(?<=[.?!])["”’]?\s+(?=["“‘]?[A-Z0-9])', text) if s.strip()]

def syl(w):
    return max(1, len(re.findall(r'[aeiouy]+', w.lower()))) + (3 if re.search(r'\d', w) else 0)

def by_pauses(sents, f, D):
    sil = silences(f)
    speech, t = [], 0.0
    for a, b in sil:
        if a > t: speech.append((t, a))
        t = b
    if t < D: speech.append((t, D))
    if not speech: speech = [(0, D)]
    total = sum(b - a for a, b in speech)
    def at(frac):  # position along the spoken (non-silent) time
        x = frac * total
        for a, b in speech:
            if x <= b - a: return a + x
            x -= b - a
        return speech[-1][1]
    W = [sum(syl(w) for w in s.split()) for s in sents]; T = sum(W) or 1
    gaps = [(a + b) / 2 for a, b in sil]
    starts, cum = [speech[0][0]], 0
    for w in W[:-1]:
        cum += w; est = at(cum / T)
        near = min(gaps, key=lambda g: abs(g - est)) if gaps else est
        starts.append(near if abs(near - est) < 1.2 and near > starts[-1] + 0.4 else est)
    ends = starts[1:] + [speech[-1][1]]
    return [(round(a, 2), round(b, 2)) for a, b in zip(starts, ends)], []

def by_whisper(sents, f):
    from faster_whisper import WhisperModel
    model = WhisperModel('small', compute_type='int8')
    segs, _ = model.transcribe(f, word_timestamps=True, vad_filter=True)
    words = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or [])]
    if not words: raise RuntimeError('no words')
    # walk the script's words over the recognised words (counts, not exact matching, so small ASR errors don't matter)
    out, k = [], 0
    for s in sents:
        n = max(1, len(s.split())); a = words[min(k, len(words) - 1)][1]
        k = min(len(words), k + n); b = words[k - 1][2]
        out.append((round(a, 2), round(b, 2)))
    return out, [{'w': w, 't0': round(a, 2), 't1': round(b, 2)} for w, a, b in words]

def main():
    if len(sys.argv) < 4: sys.exit(__doc__)
    script, out, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    blocks = [b for b in re.split(r'\n\s*\n', open(script, encoding='utf-8').read()) if b.strip()]
    if len(files) == 1: blocks = ['\n'.join(blocks)]
    if len(blocks) != len(files): sys.exit(f'{len(blocks)} paragraph blocks but {len(files)} audio files: give one block per file.')
    res = {'duration': 0, 'method': None, 'files': [], 'sentences': [], 'words': []}
    off, i = 0.0, 0
    for block, f in zip(blocks, files):
        D = dur(f); sents = split_sentences(block)
        try:
            times, words = by_whisper(sents, f); res['method'] = res['method'] or 'faster-whisper'
        except Exception as e:
            print(f'faster-whisper unavailable ({type(e).__name__}); using pauses + syllables for {f}')
            times, words = by_pauses(sents, f, D); res['method'] = 'pauses+syllables (estimated)'
        res['files'].append({'path': f, 'offset': round(off, 3), 'duration': round(D, 3)})
        for s, (a, b) in zip(sents, times):
            res['sentences'].append({'i': i, 't0': round(a + off, 2), 't1': round(b + off, 2), 'text': s, 'file': f}); i += 1
        res['words'] += [{'w': w['w'], 't0': round(w['t0'] + off, 2), 't1': round(w['t1'] + off, 2)} for w in words]
        off += D
    res['duration'] = round(off, 3)
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    for s in res['sentences']: print(f"{s['t0']:7.2f}  {s['text'][:70]}")
    print(f"\n{len(res['sentences'])} sentences, {off:.1f} s, method: {res['method']} -> {out}")

if __name__ == '__main__':
    main()
