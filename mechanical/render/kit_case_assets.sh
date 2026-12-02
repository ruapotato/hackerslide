#!/bin/sh
# kit_case_assets.sh [ASSETS_DIR]   what kit_case_scene.py loads (branch kit-case, a concept):
#   the case's STLs and stack.json (mechanical/src/kit_case.py -> mechanical/kit_case/, print STLs -> OUT/stl),
#   the Teensy 4.1 and keyboard textures of the development-kit scene, and the screen picture (a Flick-style frame).
# The 63 mm portrait handheld (comparison shot) is read from its STLs in mechanical/handheld_portrait/scene/.
# Needs Pillow, VENV (CadQuery).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=/var/tmp/hackerslide-agent/render/kit-case
A=${1:-$OUT/assets}
V=${VENV:-/var/tmp/hackerslide-agent/venv}
DK=${DK_ASSETS:-/var/tmp/hackerslide-agent/render/devkit}
SHOT=${FLICK_PNG:-/var/tmp/hackerslide-agent/os/firmware/docs/img/flick-home.png}
mkdir -p "$A"
timeout 600 "$V/bin/python" "$HERE/../src/kit_case.py" --stl "$OUT/stl" >/dev/null
[ -f "$DK/teensy-top.png" ] && [ -f "$DK/keyboard-top.png" ] || python3 "$HERE/devkit_assets.py" "$DK"
cp "$DK/teensy-top.png" "$DK/teensy-bottom.png" "$DK/keyboard-top.png" "$A/"
# the 320 x 480 frame scaled 3x (nearest: the shell draws on a pixel grid) - composited, nothing is built yet
python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((960, 1440), Image.NEAREST).save(sys.argv[2])" "$SHOT" "$A/screen.png"
ls "$A" "$OUT/stl"
