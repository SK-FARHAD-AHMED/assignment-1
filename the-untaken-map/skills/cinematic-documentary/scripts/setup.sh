#!/usr/bin/env bash
# One-time setup: Python packages + Natural Earth map data. Safe to re-run.
set -e
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
PIPX=""; pip install --help 2>/dev/null | grep -q break-system-packages && PIPX="--break-system-packages"
python3 -c "import numpy, scipy, PIL, shapely" 2>/dev/null || pip install -q numpy scipy pillow shapely $PIPX
python3 -c "import faster_whisper" 2>/dev/null || pip install -q faster-whisper $PIPX
which ffmpeg >/dev/null || { echo "ffmpeg is required (apt-get install ffmpeg / brew install ffmpeg)"; exit 1; }
MAP="${DOC_MAP_DIR:-$SKILL/assets/map}"; mkdir -p "$MAP"
for f in ne_10m_land ne_50m_admin_0_countries; do
  [ -s "$MAP/$f.geojson" ] || curl -sSL --max-time 300 -o "$MAP/$f.geojson" \
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$f.geojson"
done
python3 -c "import json,sys; [json.load(open('$MAP/'+f+'.geojson')) for f in ['ne_10m_land','ne_50m_admin_0_countries']]; print('map data ok')"
python3 -c "from PIL import ImageFont; ImageFont.truetype('$SKILL/assets/fonts/Oswald.ttf', 20).set_variation_by_axes([600]); print('fonts ok')"
echo "setup complete"
