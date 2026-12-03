#!/bin/sh
# gr_corridor.sh DIR NET VICTIMS [GRID] : clear a corridor for one open net of the handheld board.  The nets in its
# way (VICTIMS, comma separated: ask gridroute.py --only NET --reroute --victims) are taken up whole, NET is routed
# alone, the victims are laid again with rip-up (--reroute, history costs), then a plain pass over everything open.
# Prints the (errors, open) before and after; the board is left as it ends (keep a copy to go back).
D=$1; N=$2; V=$3; G=${4:-0.025}
S=$(cd "$(dirname "$0")" && pwd)
R="GR_VIA_IN_PAD=1 GR_BGA_VIAS=1 GR_FANOUT=0.7 VENV=${VENV:-$S/../../.venv}"
A0="--layers F.Cu,In2.Cu,In3.Cu,B.Cu --via 0.3 --drill 0.15 --edge 0.3 --width 0.1 --clearance 0.11 --power-width 0.2"
st() { kicad-cli pcb drc --format json -o $D/c.json $D/handheld.kicad_pcb >/dev/null 2>&1; python3 -c "import json;d=json.load(open('$D/c.json'));print(sum(v['severity']=='error' for v in d['violations']), len(d['unconnected_items']))"; }
B=$(st)
python3 $S/gr_io.py unroute $D/handheld.kicad_pcb $(echo $V | tr ',' ' ') 2>&1 | grep -v Debug
env $R $S/gridroute.sh $D handheld $A0 --grid $G --only $N --deadline 600 2>&1 | grep -E "^routed" | sed "s/^/  $N: /"
env $R $S/gridroute.sh $D handheld $A0 --grid $G --only $V --first $V --reroute --local-restamp --history 3 --rip-limit 12 --deadline 1500 2>&1 | grep -E "^routed" | sed "s/^/  $V (reroute): /"
env $R $S/gridroute.sh $D handheld $A0 --grid $G --deadline 900 2>&1 | grep -E "^routed" | sed "s/^/  all open: /"
A=$(st)
echo "corridor $N: errors, open before $B after $A"
