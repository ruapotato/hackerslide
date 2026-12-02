#!/bin/sh
# handheld_teensy_render.sh [OUT_DIR] [SAMPLES]   the Teensy-variant comparison stills (branch teensy-variant, a concept):
# today's 63 mm portrait handheld beside the variant, as JPEGs in OUT_DIR (default /var/tmp/hackerslide-agent/render/teensy-variant).
# Run handheld_teensy_assets.sh first.  Headless GPU Blender ($BLENDER, default ~/bin/blender-4.1.0-linux-x64/blender).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-/var/tmp/hackerslide-agent/render/teensy-variant}
N=${2:-160}
B=${BLENDER:-$HOME/bin/blender-4.1.0-linux-x64/blender}
mkdir -p "$OUT/frames"
for s in tv_hero tv_front tv_side tv_explode tv_xray; do
  timeout 900 "$B" -b --factory-startup -P "$HERE/handheld_teensy_scene.py" -- "$s" "$OUT/frames" --samples "$N" 2>&1 | grep -E "FRAME|Error|Traceback" || true
  python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], quality=92)" "$OUT/frames/$s.png" "$OUT/$s.jpg"
done
ls -la "$OUT"/*.jpg
