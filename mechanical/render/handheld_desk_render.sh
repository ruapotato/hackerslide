#!/bin/sh
# handheld_desk_render.sh [OUT_DIR]   the handheld beside a Librem 5 stand-in on a desk (handheld_desk_scene.py):
# desk_top, desk_34, desk_edge as 1920 x 1080 PNGs in OUT_DIR (default ~/Videos/hackerslide/handheld), JPEG copies
# (<= 300 KB) in docs/img/handheld.  Needs handheld_assets.sh to have run, Pillow, and Blender 4.1 with GPU Cycles.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
A=${HH_ASSETS:-/var/tmp/hackerslide-agent/render/handheld}
OUT=${1:-$HOME/Videos/hackerslide/handheld}
BL=${BLENDER:-$HOME/bin/blender-4.1.0-linux-x64/blender}
IMG=$HERE/../../docs/img/handheld
python3 "$HERE/handheld_desk_assets.py" "$A/desk"
for s in desk_top desk_34 desk_edge; do
  "$BL" -b --factory-startup -P "$HERE/handheld_desk_scene.py" -- $s "$OUT" | grep -E 'FRAME|Error' || true
  python3 - "$OUT/$s.png" "$IMG/$s.jpg" <<'PY'
import os, sys
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB')
for q in range(88, 40, -4):
    im.save(sys.argv[2], quality=q, optimize=True, progressive=True)
    if os.path.getsize(sys.argv[2]) <= 300_000:
        break
print(sys.argv[2], os.path.getsize(sys.argv[2]) // 1000, 'kB, quality', q)
PY
done
