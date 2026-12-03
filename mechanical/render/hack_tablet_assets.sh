#!/bin/sh
# hack_tablet_assets.sh [ASSETS_DIR]   what hack_tablet_scene.py loads (main; version 1 of the handheld, decision 0011):
#   the tablet's STLs and stack.json (mechanical/src/hack_tablet.py -> mechanical/kit_case_tablet/, print STLs -> OUT/stl),
#   the keyboard kit case's (for ht_compare), the Teensy 4.1 and keyboard textures, and the screen picture (a Flick frame).
# Needs Pillow, VENV (CadQuery).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=/var/tmp/hackerslide-agent/render/hack-tablet
A=${1:-$OUT/assets}
V=${VENV:-/var/tmp/hackerslide-agent/venv}
DK=${DK_ASSETS:-/var/tmp/hackerslide-agent/render/devkit}
SHOT=${FLICK_PNG:-/var/tmp/hackerslide-agent/os/firmware/docs/img/flick-home.png}
mkdir -p "$A"
timeout 600 "$V/bin/python" "$HERE/../src/hack_tablet.py" --stl "$OUT/stl" >/dev/null
[ -d "$HERE/../kit_case/scene" ] || timeout 600 "$V/bin/python" "$HERE/../src/kit_case.py" --stl /var/tmp/hackerslide-agent/render/kit-case/stl >/dev/null
[ -f "$DK/teensy-top.png" ] && [ -f "$DK/keyboard-top.png" ] || python3 "$HERE/devkit_assets.py" "$DK"
cp "$DK/teensy-top.png" "$DK/teensy-bottom.png" "$DK/keyboard-top.png" "$A/"
python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((960, 1440), Image.NEAREST).save(sys.argv[2])" "$SHOT" "$A/screen.png"
ls "$A" "$OUT/stl"
