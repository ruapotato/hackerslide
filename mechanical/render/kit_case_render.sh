#!/bin/sh
# kit_case_render.sh [OUT_DIR] [SAMPLES]   the kit-case stills (branch kit-case, a concept) as JPEGs in OUT_DIR
# (default /var/tmp/hackerslide-agent/render/kit-case).  Run kit_case_assets.sh first.
# Headless GPU Blender ($BLENDER, default ~/bin/blender-4.1.0-linux-x64/blender).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:-/var/tmp/hackerslide-agent/render/kit-case}
N=${2:-160}
B=${BLENDER:-$HOME/bin/blender-4.1.0-linux-x64/blender}
mkdir -p "$OUT/frames"
for s in ${SHOTS:-kc_hero kc_front kc_side kc_explode kc_xray kc_compare}; do
  timeout 900 "$B" -b --factory-startup -P "$HERE/kit_case_scene.py" -- "$s" "$OUT/frames" --samples "$N" 2>&1 | grep -E "FRAME|Error|Traceback|line [0-9]" || true
  python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], quality=92)" "$OUT/frames/$s.png" "$OUT/$s.jpg"
done
ls -la "$OUT"/*.jpg
