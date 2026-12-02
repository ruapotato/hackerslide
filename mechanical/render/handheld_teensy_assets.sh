#!/bin/sh
# handheld_teensy_assets.sh [ASSETS_DIR]   what handheld_teensy_scene.py loads (branch teensy-variant, a concept):
#   the variant's STLs and stack.json (mechanical/src/handheld_teensy.py -> mechanical/handheld_teensy/),
#   today's board as KiCad's GLB with its textures (read-only export of hardware/handheld/handheld.kicad_pcb),
#   the Teensy 4.1 textures of the development-kit scene, and the screen picture (a frame of the Flick-style shell).
# Today's portrait body is read from its committed STLs (mechanical/handheld_portrait/), not rebuilt.
# Needs KiCad 9, Pillow, VENV (CadQuery).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
A=${1:-/var/tmp/hackerslide-agent/render/teensy-variant/assets}
V=${VENV:-/var/tmp/hackerslide-agent/venv}
HW=$HERE/../../hardware
DK=${DK_ASSETS:-/var/tmp/hackerslide-agent/render/devkit}
SHOT=${FLICK_PNG:-/var/tmp/hackerslide-agent/os/firmware/docs/img/flick-home.png}
mkdir -p "$A"
"$V/bin/python" "$HERE/../src/handheld_teensy.py" >/dev/null
python3 "$HW/scripts/board_texture.py" "$HW/handheld/handheld.kicad_pcb" "$A/board" green >/dev/null 2>&1
kicad-cli pcb export glb --subst-models --no-dnp -f -o "$A/board.glb" "$HW/handheld/handheld.kicad_pcb" >/dev/null 2>&1
[ -f "$DK/teensy-top.png" ] || python3 "$HERE/devkit_assets.py" "$DK"
cp "$DK/teensy-top.png" "$DK/teensy-bottom.png" "$A/"
# the 320 x 480 frame scaled 3x (nearest: the shell draws on a pixel grid) - composited, the handheld is not built
python3 -I -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((960, 1440), Image.NEAREST).save(sys.argv[2])" "$SHOT" "$A/screen.png"
ls "$A"
