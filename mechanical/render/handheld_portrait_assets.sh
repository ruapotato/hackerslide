#!/bin/sh
# handheld_portrait_assets.sh [ASSETS_DIR]   what handheld_portrait_scene.py loads: the body STLs
# (mechanical/src/handheld_portrait.py), the board as GLB with its parts and textures, the 53 x 36 screen picture,
# and a link to the desk textures of handheld_desk_assets.py.  Needs KiCad 9, rsvg-convert, Pillow, VENV (CadQuery).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
A=${1:-/var/tmp/hackerslide-agent/render/handheld_portrait}
V=${VENV:-/var/tmp/hackerslide-agent/venv}
HW=$HERE/../../hardware
mkdir -p "$A"
"$V/bin/python" "$HW/scripts/models3d.py" >/dev/null
python3 "$HW/scripts/attach_models.py" "$HW/handheld/handheld.kicad_pcb"
"$V/bin/python" "$HERE/../src/handheld_portrait.py" >/dev/null
python3 "$HW/scripts/board_texture.py" "$HW/handheld/handheld.kicad_pcb" "$A/board" green >/dev/null 2>&1
kicad-cli pcb export glb --subst-models --no-dnp -f -o "$A/board.glb" "$HW/handheld/handheld.kicad_pcb" >/dev/null 2>&1
python3 "$HERE/handheld_portrait_screen.py" "$A/screen.png"
D=${HH_DESK:-/var/tmp/hackerslide-agent/render/handheld/desk}
[ -d "$D" ] || python3 "$HERE/handheld_desk_assets.py" "$D"
ln -sfn "$D" "$A/desk"
ls "$A"
