#!/usr/bin/env python3
"""Pixel Lessons Documentary: turn materials.json into the materials sheet the user works from.
Usage: python3 materials.py materials.json [assets_dir]
Writes materials.md, materials.html and materials.csv next to materials.json.
If assets_dir is given, any "need" item whose file is already in that folder is shown as "have".

materials.json
{ "title": "The Gurkhas",
  "items": [ { "id": "S03-02", "section": "S03", "time": "0:41", "style": "vox-explainer",
               "file": "S03_02_gorkha_hills.jpg", "what": "Terraced hills above Gorkha, early 1900s, wide",
               "status": "need",              // have = already in the folder | need = the user supplies it | make = Claude draws it
               "kind": "ai",                  // ai (AI image) | archive (real photo) | user (their own file) | drawn (made in code)
               "prompt": "Black-and-white archival photograph, ..." } ] }
"""
import csv, html, json, os, sys

ICON = {'have': '✅', 'need': '❌', 'make': '⚙️'}
WORD = {'have': 'Claude already has it', 'need': 'You provide it', 'make': 'Claude makes it'}

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    src = sys.argv[1]; d = os.path.dirname(os.path.abspath(src)); M = json.load(open(src, encoding='utf-8'))
    assets = sys.argv[2] if len(sys.argv) > 2 else None
    items = M['items']
    if assets:
        have = set(os.listdir(assets)) if os.path.isdir(assets) else set()
        for it in items:
            if it.get('status') == 'need' and it.get('file') in have: it['status'] = 'have'
    n = {k: sum(1 for i in items if i.get('status') == k) for k in ICON}
    title = M.get('title', 'Materials')
    # markdown
    md = [f'# Materials sheet: {title}', '', f"{ICON['have']} {n['have']} ready   {ICON['need']} {n['need']} for you to provide   {ICON['make']} {n['make']} Claude makes", '',
          'Rename every image you add **exactly** as in the File column and put it in the `assets` folder.', '',
          '| | ID | Time | Style | What | File | Prompt for an AI image |', '|---|---|---|---|---|---|---|']
    for it in items:
        md.append(f"| {ICON.get(it.get('status'), '')} | {it.get('id', '')} | {it.get('time', '')} | {it.get('style', '')} | {it.get('what', '')} | `{it.get('file', '')}` | {it.get('prompt', '') if it.get('status') == 'need' else ''} |")
    md += ['', 'Images of real people or events made with AI are reconstructions: the video labels them "AI RECONSTRUCTION".']
    open(os.path.join(d, 'materials.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    # csv
    with open(os.path.join(d, 'materials.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['status', 'id', 'time', 'section', 'style', 'what', 'file', 'kind', 'prompt'])
        for it in items: w.writerow([it.get('status'), it.get('id'), it.get('time'), it.get('section'), it.get('style'), it.get('what'), it.get('file'), it.get('kind'), it.get('prompt', '')])
    # html (copy buttons for prompts)
    rows = []
    for it in items:
        st = it.get('status', '')
        pr = html.escape(it.get('prompt', '')) if st == 'need' else ''
        btn = f"<button onclick=\"navigator.clipboard.writeText(this.previousElementSibling.innerText);this.innerText='Copied'\">Copy</button>" if pr else ''
        rows.append(f"<tr class='{st}'><td class='ic' title='{WORD.get(st, '')}'>{ICON.get(st, '')}</td><td>{html.escape(it.get('id', ''))}</td><td>{html.escape(it.get('time', ''))}</td><td>{html.escape(it.get('style', ''))}</td><td>{html.escape(it.get('what', ''))}</td><td><code>{html.escape(it.get('file', ''))}</code></td><td><div class='p'>{pr}</div>{btn}</td></tr>")
    page = f"""<!doctype html><meta charset='utf-8'><title>Materials: {html.escape(title)}</title>
<style>body{{font:15px/1.45 Inter,system-ui,sans-serif;background:#0a0a0b;color:#e8e8ea;margin:32px}}h1{{font-weight:800;margin:0 0 6px}}
.sum span{{display:inline-block;margin:6px 16px 14px 0;font-weight:700}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #2a2a2e;padding:8px 10px;vertical-align:top;text-align:left}}
th{{color:#ccff00;font-size:12px;letter-spacing:.08em;text-transform:uppercase}}tr.need{{background:#1d1416}}tr.have{{opacity:.75}}.ic{{font-size:20px}}code{{color:#ccff00}}
.p{{white-space:pre-wrap;color:#c9c9cf;font-size:13px}}button{{margin-top:6px;background:#ccff00;border:0;border-radius:6px;padding:4px 10px;font-weight:700;cursor:pointer}}</style>
<h1>Materials sheet: {html.escape(title)}</h1>
<div class='sum'><span>{ICON['have']} {n['have']} ready</span><span>{ICON['need']} {n['need']} you provide</span><span>{ICON['make']} {n['make']} Claude makes</span></div>
<p>Rename every image you add exactly as in the File column and put it in the <code>assets</code> folder. Paste the prompt into ChatGPT, lmarena.ai or another image generator for any image you can't find.</p>
<table><tr><th></th><th>ID</th><th>Time</th><th>Style</th><th>What</th><th>File</th><th>Prompt for an AI image</th></tr>{''.join(rows)}</table>"""
    open(os.path.join(d, 'materials.html'), 'w', encoding='utf-8').write(page)
    print(f"{n['have']} have, {n['need']} need, {n['make']} make -> materials.md / .html / .csv")

if __name__ == '__main__':
    main()
