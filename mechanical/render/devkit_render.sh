#!/bin/sh
# devkit_render.sh OUT_DIR [SHOT...]   the development-kit shots of devkit_scene.py: stills as PNG, dk_pan as an .mp4.
# Frames go to WORK/frames/SHOT/ (FORCE=1 renders them again).  Textures first: python3 devkit_assets.py.
# BLENDER: use one with GPU Cycles (the official builds; about 3 s a frame on an RTX 3090).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$1; shift
WORK=${HS_WORK:-/var/tmp/hackerslide-agent/render/devkit}
BLENDER=${BLENDER:-blender}
SHOTS=${*:-dk_top dk_hero dk_screen dk_lineage dk_pan}
mkdir -p "$OUT"
for s in $SHOTS; do
    "$BLENDER" -b --factory-startup -P "$HERE/devkit_scene.py" -- "$s" "$WORK/frames/$s" --samples "${SAMPLES:-128}" ${FORCE:+--force} 2>&1 | grep -E "^FRAME|Traceback|Error" | awk 'NR%30==1'
    n=$(ls "$WORK/frames/$s" | wc -l)
    if [ "$n" -gt 1 ]; then
        ffmpeg -y -loglevel error -framerate 30 -i "$WORK/frames/$s/$s-%04d.png" -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p "$OUT/$s.mp4"
    else
        cp "$WORK/frames/$s/$s-0000.png" "$OUT/$s.png"
    fi
    echo "done $s"
done
