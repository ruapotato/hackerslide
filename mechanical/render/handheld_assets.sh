#!/bin/sh
# handheld_assets.sh [ASSETS_DIR]   everything handheld_scene.py loads, made from the design files:
# the body STLs (mechanical/src/handheld.py), the board as GLB with its parts and its textures, the screen picture.
# Needs KiCad 9 (kicad-cli, pcbnew), rsvg-convert, Pillow, and VENV (CadQuery).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
A=${1:-${HH_ASSETS:-/var/tmp/hackerslide-agent/render/handheld}}
V=${VENV:-/var/tmp/hackerslide-agent/venv}
HW=$HERE/../../hardware
mkdir -p "$A"
"$V/bin/python" "$HW/scripts/models3d.py" >/dev/null
python3 "$HW/scripts/attach_models.py" "$HW/handheld/handheld.kicad_pcb"
"$V/bin/python" "$HERE/../src/handheld.py" >/dev/null
python3 "$HW/scripts/board_texture.py" "$HW/handheld/handheld.kicad_pcb" "$A/board" green >/dev/null 2>&1
kicad-cli pcb export glb --subst-models --no-dnp -f -o "$A/board.glb" "$HW/handheld/handheld.kicad_pcb" >/dev/null 2>&1
python3 "$HERE/handheld_screen.py" "$A/screen.png"
ls "$A"
