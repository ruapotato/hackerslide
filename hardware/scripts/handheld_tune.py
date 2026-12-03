"""Length-match the handheld's FlexSPI buses on the routed board: measure, then add trombones (meanders) to the short nets.

  python3 handheld_tune.py BOARD.kicad_pcb [--check]      (system python: pcbnew; kicad-cli for the design-rule check)

Length of a net = its routed copper: all its segments, a via counted as 0.8 mm (the board thickness).  Buses: the NOR
flash (6 nets) and the PSRAM pair (7 nets, two chips on one bus: both branches count, for every net alike).  Each net shorter than its bus's longest by more than
the tolerance gets trombones on its longest straight run that has room; every insertion is checked with KiCad's DRC and
taken back if the check objects, and the next run is tried.  --check only reports.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
import heapq

import pcbnew

MM, IU = pcbnew.ToMM, pcbnew.FromMM
# chip selects are not matched (excluded by the routing brief of 2026-12-01)
BUSES = {'NOR': ['FLASH_SCK', 'FLASH_D0', 'FLASH_D1', 'FLASH_D2', 'FLASH_D3'],
         'PSRAM': ['PSRAM_SCK', 'PSRAM_D0', 'PSRAM_D1', 'PSRAM_D2', 'PSRAM_D3']}
TARGETS = {'NOR': ('U2',), 'PSRAM': ('U3', 'U4')}
TOL = 1.0          # mm: allowed spread within a bus (133 MHz, about 7 ps/mm: 1 mm is far inside the timing budget)
PITCH, HMAX = 0.5, 1.0


def key(x, y):
    return (round(x, 3), round(y, 3))


def graph(b, net):
    g = defaultdict(list)
    pts = []
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            # a through via joins its point on every copper layer (6-layer board: F, In1-In4, B)
            ns = [(key(MM(p.x), MM(p.y)), l) for l in b.GetEnabledLayers().CuStack()]
            for a in ns:
                for c in ns:
                    if a != c:
                        g[a].append((c, 0.8))
        else:
            l = t.GetLayer()
            s, e = t.GetStart(), t.GetEnd()
            a, c = (key(MM(s.x), MM(s.y)), l), (key(MM(e.x), MM(e.y)), l)
            L = MM(t.GetLength())
            g[a].append((c, L)); g[c].append((a, L))
            pts += [a, c]
    return g


def pad_nodes(b, g, ref, net):
    """graph nodes lying on a pad of `ref` with `net` (track ends inside the pad)"""
    out = []
    fp = b.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNetname() != net:
            continue
        l = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
        bb = p.GetBoundingBox()
        x0, y0, x1, y1 = MM(bb.GetLeft()) - 0.02, MM(bb.GetTop()) - 0.02, MM(bb.GetRight()) + 0.02, MM(bb.GetBottom()) + 0.02
        for n in g:
            if n[1] == l and x0 <= n[0][0] <= x1 and y0 <= n[0][1] <= y1:
                out.append(n)
    return out


def dijkstra(g, src):
    d = {s: 0.0 for s in src}
    q = [(0.0, s) for s in src]
    while q:
        c, n = heapq.heappop(q)
        if c > d.get(n, 1e9):
            continue
        for m, w in g[n]:
            if c + w < d.get(m, 1e9):
                d[m] = c + w
                heapq.heappush(q, (c + w, m))
    return d


def length(b, net, targets):
    """routed copper of the net: every segment, 0.8 mm per via (the router joins tracks mid-segment, so a path search
    over end points would miss connections; total copper is the measure handheld_lengths.py uses too)"""
    L = 0.0
    for t in b.GetTracks():
        if t.GetNetname() == net:
            L += 0.8 if t.Type() == pcbnew.PCB_VIA_T else MM(t.GetLength())
    return L or None


def path_length(b, net, targets):
    g = graph(b, net)
    src = pad_nodes(b, g, 'U1', net)
    if not src:
        return None
    d = dijkstra(g, src)
    ls = []
    for ref in targets:
        tn = pad_nodes(b, g, ref, net)
        if tn:
            ls.append(min(d.get(n, 1e9) for n in tn))
    ls = [x for x in ls if x < 1e8]
    return max(ls) if ls else None


def drc_errors(path):
    """(errors, unconnected) of the board with its zones filled again (a meander changes what the pours may cover)"""
    import shutil
    tmp = tempfile.mkdtemp()
    cp = os.path.join(tmp, os.path.basename(path))
    for f in os.listdir(os.path.dirname(os.path.abspath(path))):
        if f.endswith(('.kicad_pro', '.kicad_dru')):
            shutil.copy(os.path.join(os.path.dirname(os.path.abspath(path)), f), tmp)
    shutil.copy(path, cp)
    bb = pcbnew.LoadBoard(cp)
    pcbnew.ZONE_FILLER(bb).Fill(bb.Zones())
    pcbnew.SaveBoard(cp, bb)
    out = os.path.join(tmp, 'drc.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o', out, cp], check=True, capture_output=True)
    d = json.load(open(out))
    return sum(v['severity'] == 'error' for v in d['violations']), len(d['unconnected_items'])


def trombone(b, seg, extra, side):
    """replace segment `seg` by a meander adding `extra` mm; returns the new tracks"""
    s, e = seg.GetStart(), seg.GetEnd()
    ax, ay, bx, by = MM(s.x), MM(s.y), MM(e.x), MM(e.y)
    L = math.hypot(bx - ax, by - ay)
    if L < 1e-6:
        return None
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy * side, ux * side
    k = max(1, math.ceil(extra / (2 * HMAX)))
    h = extra / (2 * k)
    need = k * 2 * PITCH + 1.0
    if L < need or h < 0.15:
        return None
    s0 = (L - k * 2 * PITCH) / 2
    pts = [(ax, ay)]
    p = s0
    for _ in range(k):
        x, y = ax + ux * p, ay + uy * p
        pts += [(x, y), (x + nx * h, y + ny * h), (x + ux * PITCH + nx * h, y + uy * PITCH + ny * h), (x + ux * PITCH, y + uy * PITCH)]
        p += 2 * PITCH
    pts.append((bx, by))
    new = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if abs(x1 - x0) + abs(y1 - y0) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(IU(x0), IU(y0))); t.SetEnd(pcbnew.VECTOR2I(IU(x1), IU(y1)))
        t.SetWidth(seg.GetWidth()); t.SetLayer(seg.GetLayer()); t.SetNet(seg.GetNet())
        b.Add(t)
        new.append(t)
    b.Remove(seg)
    return new


def report(b):
    out = {}
    for bus, nets in BUSES.items():
        out[bus] = {n: length(b, n, TARGETS[bus]) for n in nets}
    return out


def main(path, check_only=False):
    b = pcbnew.LoadBoard(path)
    rep = report(b)
    for bus, d in rep.items():
        vals = [v for v in d.values() if v]
        print(bus, {k: (round(v, 2) if v else None) for k, v in d.items()}, 'spread', round(max(vals) - min(vals), 2) if vals else '-')
    if check_only:
        return rep
    base = drc_errors(path)
    for bus, nets in BUSES.items():
        d = rep[bus]
        if any(v is None for v in d.values()):
            print(bus, 'not fully routed: no tuning')
            continue
        top = max(d.values())
        for net in nets:
            extra = top - d[net]
            if extra <= TOL * 0.5:
                continue
            segs = sorted((t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net),
                          key=lambda t: -t.GetLength())
            done = False
            for seg in segs[:12]:
                for side in (1, -1):
                    saved = (seg.GetStart(), seg.GetEnd(), seg.GetWidth(), seg.GetLayer(), seg.GetNet())
                    new = trombone(b, seg, extra, side)
                    if not new:
                        break
                    pcbnew.SaveBoard(path, b)
                    if drc_errors(path)[0] <= base[0]:
                        print(f'{net}: +{extra:.2f} mm on a {MM(saved[0].x):.1f},{MM(saved[0].y):.1f} run')
                        done = True
                        break
                    for t in new:                     # take it back
                        b.Remove(t)
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(saved[0]); t.SetEnd(saved[1]); t.SetWidth(saved[2]); t.SetLayer(saved[3]); t.SetNet(saved[4])
                    b.Add(t)
                    seg = t
                    pcbnew.SaveBoard(path, b)
                if done:
                    break
            if not done:
                print(f'{net}: no room for +{extra:.2f} mm')
    b = pcbnew.LoadBoard(path)
    rep = report(b)
    for bus, d in rep.items():
        vals = [v for v in d.values() if v]
        print('after', bus, {k: (round(v, 2) if v else None) for k, v in d.items()}, 'spread', round(max(vals) - min(vals), 2) if vals else '-')
    return rep


if __name__ == '__main__':
    main(sys.argv[1], '--check' in sys.argv)
