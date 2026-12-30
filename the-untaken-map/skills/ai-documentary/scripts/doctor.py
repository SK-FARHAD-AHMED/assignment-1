#!/usr/bin/env python3
"""Pixel Lessons Documentary: check that everything every style needs is installed.
Usage: python3 doctor.py [style ...]      (no styles = check all)
Prints OK / MISSING per item and the exact command to fix each missing one for this computer."""
import importlib, os, platform, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE)
OS = platform.system()  # Linux, Darwin, Windows
PIP = f'"{sys.executable}" -m pip install' + (' --break-system-packages' if OS == 'Linux' else '')

NEEDS = {  # style -> (python modules, needs node+playwright, extra node packages)
    'documentary':       (['numpy', 'cv2', 'PIL'], False, []),
    'map-animation':     (['numpy', 'PIL'], True, []),
    'vox-explainer':     ([], True, []),
    'detailed-animation':(['numpy', 'PIL'], False, []),
    'cartoon-explainer': (['numpy', 'PIL'], False, []),
    'cutout-tales':      (['numpy', 'cairo'], False, []),
    'infographics':      (['numpy', 'cairo'], False, []),
    'pixel-story-video': (['numpy', 'PIL', 'scipy'], False, []),
    '3d-lowpoly':        ([], True, ['three']),
}
PIPNAME = {'cv2': 'opencv-python', 'PIL': 'Pillow', 'cairo': 'pycairo', 'numpy': 'numpy', 'scipy': 'scipy'}
FONTS = ['DejaVuSans.ttf', 'DejaVuSans-Bold.ttf', 'DejaVuSans-Oblique.ttf', 'FreeMonoBold.ttf', 'Caladea-Bold.ttf', 'Poppins-Regular.ttf', 'Poppins-Bold.ttf']

def fix_ffmpeg():
    return {'Darwin': 'brew install ffmpeg', 'Windows': 'winget install Gyan.FFmpeg   (then open a new terminal)'}.get(OS, 'sudo apt install ffmpeg')
def fix_node():
    return {'Darwin': 'brew install node   (or the installer from nodejs.org)', 'Windows': 'winget install OpenJS.NodeJS.LTS   (or nodejs.org)'}.get(OS, 'install Node.js 18+ from nodejs.org')

def main():
    styles = sys.argv[1:] or list(NEEDS)
    bad = []
    def report(ok, what, fix=''):
        print(f"  {'OK     ' if ok else 'MISSING'}  {what}" + ('' if ok else f'\n           fix: {fix}'))
        if not ok: bad.append(fix)
    print(f'Pixel Lessons Documentary doctor ({OS}, Python {platform.python_version()})')
    report(bool(shutil.which('ffmpeg')), 'ffmpeg', fix_ffmpeg())
    report(bool(shutil.which('ffprobe')), 'ffprobe', fix_ffmpeg())
    mods = sorted({m for s in styles for m in NEEDS.get(s, ([], 0, []))[0]})
    for m in mods:
        try: importlib.import_module(m); report(True, f'python: {m}')
        except Exception: report(False, f'python: {m}', f'{PIP} {PIPNAME[m]}')
    try: importlib.import_module('faster_whisper'); report(True, 'python: faster-whisper (exact word timing)')
    except Exception: print(f'  optional  faster-whisper not installed: timing will be estimated from pauses.\n           to add it: {PIP} faster-whisper')
    if any(NEEDS.get(s, ([], 0, []))[1] for s in styles):
        node = shutil.which('node'); report(bool(node), 'node (18+)', fix_node())
        if node:
            r = subprocess.run(['node', '-e', "require('playwright'); console.log('ok')"], cwd=SKILL, capture_output=True, text=True)
            report('ok' in r.stdout, 'node: playwright', f'cd "{SKILL}" && npm install && npx playwright install chromium')
            if any('three' in NEEDS.get(s, ([], 0, []))[2] for s in styles):
                ok = os.path.exists(os.path.join(SKILL, 'node_modules', 'three'))
                report(ok, 'node: three.js 0.160.0 (3D style)', f'cd "{SKILL}" && npm install')
    sys.path.insert(0, HERE)
    missing_fonts = [f for f in FONTS if not os.path.exists(os.path.join(SKILL, 'fonts', f))]
    report(not missing_fonts, 'bundled fonts in fonts/', 'restore the fonts/ folder from the skill zip')
    if any(s in styles for s in ('cutout-tales', 'infographics')):
        try:
            import cairo
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 10, 10); c = cairo.Context(s); c.select_font_face('Poppins'); ok = True
        except Exception: ok = False
        print('  note     cairo styles use installed system fonts (Poppins, DejaVu Sans): run setup once to install the bundled copies.')
    print('\nAll set.' if not bad else f'\n{len(bad)} thing(s) to fix. Run the skill\'s setup script, or the fix lines above.')
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
