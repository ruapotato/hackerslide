"""Close the short gaps the grid router leaves at the ends of its routes (a track ending a fraction of a millimetre short of
its pad), with a straight track on the layer both ends share.  Any added track KiCad's DRC objects to is taken back.

  python3 handheld_close.py BOARD.kicad_pcb [MAX_MM]      (system python: pcbnew; kicad-cli)
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import pcbnew

MM, IU = pcbnew.ToMM, pcbnew.FromMM
VIA = tuple(float(v) for v in os.environ.get('HH_CLOSE_VIA', '0.30,0.15').split(','))    # the board's via (portrait)
LAYERS = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu, 'In2.Cu': pcbnew.In2_Cu, 'In3.Cu': pcbnew.In3_Cu}


def refill(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)


def drc(path):
    refill(path)
    out = os.path.join(tempfile.mkdtemp(), 'drc.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o', out, path], check=True, capture_output=True)
    return json.load(open(out))


def layer_of(desc):
    for name in LAYERS:
        if f' on {name}' in desc:
            return name
    return None


def main(path, maxd=1.6):
    d = drc(path)
    b = pcbnew.LoadBoard(path)
    nets = b.GetNetsByName()
    added = []
    for u in d['unconnected_items']:
        a, c = u['items'][0], u['items'][1]
        la, lc = layer_of(a['description']), layer_of(c['description'])
        if 'PTH' in a['description'] or 'PTH' in c['description']:
            continue
        la = la or lc
        lc = lc or la
        if la is None:
            continue
        pa, pc = (a['pos']['x'], a['pos']['y']), (c['pos']['x'], c['pos']['y'])
        if math.hypot(pa[0] - pc[0], pa[1] - pc[1]) > maxd:
            continue
        net = a['description'].split('[')[1].split(']')[0]
        if la != lc:
            # two tracks of the net on different layers, ends close together (a via the repair took up): a through
            # via at one end, and the gap closed on the other end's layer
            if math.hypot(pa[0] - pc[0], pa[1] - pc[1]) > 0.8 or 'Pad' in a['description'] or 'Pad' in c['description']:
                continue
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(IU(pa[0]), IU(pa[1]))); v.SetWidth(pcbnew.F_Cu, IU(VIA[0])); v.SetDrill(IU(VIA[1]))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets[net])
            b.Add(v)
            added.append(v)
            la = lc
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(IU(pa[0]), IU(pa[1]))); t.SetEnd(pcbnew.VECTOR2I(IU(pc[0]), IU(pc[1])))
        t.SetWidth(IU(0.12)); t.SetLayer(LAYERS[la]); t.SetNet(nets[net])
        b.Add(t)
        added.append(t)
    pcbnew.SaveBoard(path, b)
    for _ in range(3):
        d2 = drc(path)
        bad = set()
        for v in d2['violations']:
            if v['severity'] != 'error':
                continue
            for it in v['items']:
                bad.add(it['uuid'])
        b = pcbnew.LoadBoard(path)
        gone = 0
        ids = {str(t.m_Uuid.AsString()) for t in added}
        for t in list(b.GetTracks()):
            u = str(t.m_Uuid.AsString())
            if u in ids and u in bad:
                b.Remove(t)
                gone += 1
        pcbnew.SaveBoard(path, b)
        if not gone:
            break
    d3 = drc(path)
    print(f'closed gaps: {len(added)} tried; now {sum(v["severity"] == "error" for v in d3["violations"])} errors, '
          f'{len(d3["unconnected_items"])} unconnected')


if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.6)
