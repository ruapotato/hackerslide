#!/bin/sh
# hack_tablet_render.sh [OUT_DIR] [SAMPLES]   the hack-tablet stills (main; version 1 of the handheld, decision 0011) as JPEGs in OUT_DIR
# (default /var/tmp/hackerslide-agent/render/hack-tablet).  Run hack_tablet_assets.sh first.
# Headless GPU Blender ($BLENDER, default ~/bin/blender-4.1.0-linux-x64/blender).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-/var/tmp/hackerslide-agent/render/hack-tablet}
N=${2:-160}
B=${BLENDER:-$HOME/bin/blender-4.1.0-linux-x64/blender}
mkdir -p "$OUT/frames"
for s in ${SHOTS:-ht_hero ht_front ht_side ht_explode ht_xray ht_open ht_compare}; do
  KC_ASSETS=${KC_ASSETS:-$OUT/assets} timeout 900 "$B" -b --factory-startup -P "$HERE/hack_tablet_scene.py" -- "$s" "$OUT/frames" --samples "$N" 2>&1 | grep -E "FRAME|Error|Traceback|line [0-9]" || true
  python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], quality=92)" "$OUT/frames/$s.png" "$OUT/$s.jpg"
done
ls -la "$OUT"/*.jpg
