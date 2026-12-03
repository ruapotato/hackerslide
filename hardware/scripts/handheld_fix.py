"""Hand-made finishing steps for the routed handheld board (portrait, 6 layers), applied after the router.

  python3 handheld_fix.py BOARD.kicad_pcb           (system python: pcbnew)

Each step names what the router could not do on its own.  Coordinates are layout millimetres (handheld_layout frame:
X across, Y up from the USB-C edge), as in handheld_pcb.py.  A step that is already on the board is skipped, so the
script can run again.
"""
import math
import sys

import pcbnew

import handheld_portrait_layout as HL

MM, IU = pcbnew.ToMM, pcbnew.FromMM
VIA = (0.30, 0.15)
KEEP = []            # removed items stay referenced until os._exit (freeing their proxies crashes pcbnew 9.0.2)


def P(x, y):
    return HL.pcb(x, y)


def lay(v):
    return round(MM(v.x) - HL.PCB_X0, 3), round(HL.PCB_Y0 - MM(v.y), 3)


class Fix:
    def __init__(self, path):
        self.path = path
        self.b = pcbnew.LoadBoard(path)
        self.nets = self.b.GetNetsByName()
        self.lid = {self.b.GetLayerName(l): l for l in self.b.GetEnabledLayers().CuStack()}

    def clear(self, net, x, y, r):
        """take up the net's track pieces and vias within r mm of (x, y) (router debris round a spot)"""
        gone = []
        for t in list(self.b.GetTracks()):
            if t.GetNetname() != net:
                continue
            pts = [lay(t.GetPosition())] if t.Type() == pcbnew.PCB_VIA_T else [lay(t.GetStart()), lay(t.GetEnd())]
            if any(math.hypot(px - x, py - y) < r for px, py in pts):
                gone.append(t)
        for t in gone:
            self.b.Remove(t)
        return len(gone)

    def floating(self, net):
        """take up the net's tracks and vias that no longer reach any pad (islands left behind)"""
        self.b.BuildConnectivity()
        c = self.b.GetConnectivity()
        seen, todo = set(), []
        for fp in self.b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == net:
                    todo += list(c.GetConnectedTracks(p))
        while todo:
            t = todo.pop()
            k = t.m_Uuid.AsString()
            if k in seen:
                continue
            seen.add(k)
            todo += list(c.GetConnectedTracks(t))
        gone = [t for t in self.b.GetTracks() if t.GetNetname() == net and t.m_Uuid.AsString() not in seen]
        KEEP.extend(gone)
        for t in gone:
            self.b.Remove(t)
        return len(gone)

    added = None

    def mark(self, key):
        """record a hand-made item in scripted.json beside the board, so gr_io never takes it up as router copper"""
        if self.added is None:
            self.added = {'vias': [], 'segs': []}
        self.added['vias' if len(key) == 2 else 'segs'].append(key)

    def track(self, net, layer, pts, w=0.12):
        for a, c in zip(pts, pts[1:]):
            A, C = P(*a), P(*c)
            self.mark((net, layer, round(A[0], 3), round(A[1], 3), round(C[0], 3), round(C[1], 3)))
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(pcbnew.VECTOR2I(IU(P(*a)[0]), IU(P(*a)[1]))); t.SetEnd(pcbnew.VECTOR2I(IU(P(*c)[0]), IU(P(*c)[1])))
            t.SetWidth(IU(w)); t.SetLayer(self.lid[layer]); t.SetNet(self.nets[net])
            self.b.Add(t)

    def via(self, net, x, y):
        self.mark((round(P(x, y)[0], 3), round(P(x, y)[1], 3)))
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pcbnew.VECTOR2I(IU(P(x, y)[0]), IU(P(x, y)[1])))
        v.SetWidth(pcbnew.F_Cu, IU(VIA[0])); v.SetDrill(IU(VIA[1]))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(self.nets[net])
        self.b.Add(v)

    def pad(self, ref, num):
        fp = self.b.FindFootprintByReference(ref)
        return [lay(p.GetPosition()) for p in fp.Pads() if p.GetNumber() == num][0]

    def save(self):
        if self.added:
            import json
            import os
            sp = os.path.join(os.path.dirname(os.path.abspath(self.path)), 'scripted.json')
            d = json.load(open(sp))
            d['vias'] += self.added['vias']; d['segs'] += self.added['segs']
            json.dump(d, open(sp, 'w'))
        # save, then fill the zones on a reloaded copy (filling the edited in-memory board crashes pcbnew 9.0.2)
        pcbnew.SaveBoard(self.path, self.b)
        import subprocess
        subprocess.run(['python3', '-c', 'import pcbnew,sys; b=pcbnew.LoadBoard(sys.argv[1]); '
                        'pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b)', self.path], check=True)


def tag_connect_3v3(f):
    """J3 (Tag-Connect TC2030) pad 1 is +3V3 and lies in the connector's own no-via area: a short B.Cu stub out of
    that area to a plane via above the pad (clear of the alignment hole)"""
    x, y = f.pad('J3', '1')
    f.clear('+3V3', x + 0.3, y - 0.1, 0.45)
    f.track('+3V3', 'B.Cu', [(x, y), (x + 0.18, y - 0.53)], 0.2)   # below the pad, between ESP_BOOT and the
    f.via('+3V3', x + 0.18, y - 0.53)                                 # alignment hole


def dropped_test_pads(f):
    """test pads the schematic no longer has (handheld_design.DROPPED_TPS): take their footprints off the board, and
    the router's copper that only led to them"""
    import handheld_design
    nets = set()
    for ref in sorted(handheld_design.DROPPED_TPS):
        fp = f.b.FindFootprintByReference(ref)
        if fp:
            nets |= {p.GetNetname() for p in fp.Pads()}
            KEEP.append(fp)
            f.b.Remove(fp)
    for net in nets:
        f.floating(net)


def relocate(f, ref, target, rot=0, reach=4.0, give=()):
    """Move a two-pin part to the free back-side spot nearest `target` (layout mm): its courtyard clear of every other
    back-side courtyard, the board edge and rule areas.  The router's copper under its new pads is taken up (those
    connections open again, for the router), and the copper that only served its old position goes."""
    fp = f.b.FindFootprintByReference(ref)
    nets = {p.GetNetname() for p in fp.Pads()}
    old_pos, old_rot = fp.GetPosition(), fp.GetOrientationDegrees()
    def cy(q):
        q.BuildCourtyardCaches()
        return q.GetCourtyard(pcbnew.B_CrtYd).BBox()
    others = [cy(q) for q in f.b.GetFootprints() if q.IsFlipped() and q.GetReference() != ref and cy(q).GetWidth() > 0]
    edge = f.b.GetBoardEdgesBoundingBox()
    m = IU(0.05)
    import gr_io
    sc = gr_io.Scripted(f.path, f.b)
    plane = ('GND', '+3V3')
    # scripted copper (key nodes, BGA fan-out, USB, crystals) stays; scripted plane vias may go (the router gives
    # their pads a way to the plane again)
    fixed = [t for t in f.b.GetTracks() if not sc.routed(t) and t.GetNetname() not in plane + tuple(give)]
    fixed = [t for t in fixed if t.GetNetname() not in nets]

    def blocked(fp_):
        """a spot is no good where a pad would land on a via (any net) or on scripted copper"""
        for p in fp_.Pads():
            pb = p.GetBoundingBox()
            pb.Inflate(IU(0.2))
            if any(pb.Intersects(t.GetBoundingBox()) for t in fixed if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu):
                return True
        return False
    best = None
    for k in range(0, int(reach / 0.1) + 1):
        r = 0.1 * k
        n = max(1, int(2 * math.pi * r / 0.1))
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = target[0] + r * math.cos(a), target[1] + r * math.sin(a)
            fp.SetPosition(pcbnew.VECTOR2I(IU(P(x, y)[0]), IU(P(x, y)[1])))
            fp.SetOrientationDegrees(rot)
            bb = cy(fp)
            bb.Inflate(m)
            if bb.GetLeft() < edge.GetLeft() + IU(0.5) or bb.GetRight() > edge.GetRight() - IU(0.5) or \
                    bb.GetTop() < edge.GetTop() + IU(0.5) or bb.GetBottom() > edge.GetBottom() - IU(0.5):
                continue
            if any(bb.Intersects(o) for o in others):
                continue
            if blocked(fp):
                continue
            best = (x, y)
            break
        if best:
            break
    if not best:
        raise RuntimeError(f'no room for {ref} near {target}')
    # the part's old plane-via stubs (scripted) go with it: a stub from an old pad position and its via, when
    # nothing else uses that via
    fp.SetPosition(old_pos); fp.SetOrientationDegrees(old_rot)
    old = [(p.GetNetname(), p.GetPosition()) for p in fp.Pads()]
    stubs, ends = [], []
    for t in f.b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        for net_, q in old:
            if t.GetNetname() != net_:
                continue
            for e_, o_ in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
                if (e_ - q).EuclideanNorm() < IU(0.05):
                    stubs.append(t); ends.append((net_, o_))
    for t in stubs:
        f.b.Remove(t)
    KEEP.extend(stubs)
    lone = []
    for v in [t for t in f.b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]:
        for net_, o_ in ends:
            if v.GetNetname() == net_ and (v.GetPosition() - o_).EuclideanNorm() < IU(0.05):
                users = [t for t in f.b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == net_ and
                         min((t.GetStart() - o_).EuclideanNorm(), (t.GetEnd() - o_).EuclideanNorm()) < IU(0.05)]
                if not users:
                    lone.append(v)
    for v in lone:
        f.b.Remove(v)
    KEEP.extend(lone)
    fp.SetPosition(pcbnew.VECTOR2I(IU(P(*best)[0]), IU(P(*best)[1])))
    fp.SetOrientationDegrees(rot)
    # router copper (tracks on B.Cu, vias on all layers) touching the part's new pads, other nets: taken up
    gone = []
    for p in fp.Pads():
        pb = p.GetBoundingBox()
        pb.Inflate(IU(0.25))
        for t in f.b.GetTracks():
            if t.GetNetname() == p.GetNetname() or (not sc.routed(t) and t.GetNetname() not in plane + tuple(give)):
                continue
            if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == pcbnew.B_Cu:
                if pb.Intersects(t.GetBoundingBox()):
                    gone.append(t)
    hit = set()
    KEEP.extend(gone)
    for t in gone:
        hit.add(t.GetNetname())
        f.b.Remove(t)
    # (the old position's copper stays as dead ends; the router reconnects, gr_io tidy clears dead ends at the end)
    print(f'  {ref} -> {best[0]:.2f}, {best[1]:.2f}; took up {len(gone)} pieces of {sorted(hit)}', flush=True)


# three passives the packer left far from their pins (10-17 mm), moved beside them
def move_r56(f):
    """R56, CODEC_GPIO3's pull-down, beside the codec's pin 12"""
    relocate(f, 'R56', (30.3, 30.4), 90, give=('K0_4',))      # SW5's node via moves (k0_4_via)


def move_r53(f):
    """R53, HP_R's series resistor, beside the codec's pin 19"""
    relocate(f, 'R53', (33.9, 27.6), 0)


def move_r82(f):
    """R82, BOOT_MODE1's pull-up, at the BGA's right edge by ball G14"""
    relocate(f, 'R82', (40.6, 47.1), 0)


def drc_json(path):
    import subprocess
    import tempfile
    out = tempfile.mktemp(suffix='.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o', out, path], check=True, capture_output=True)
    return out


def drc_state(path):
    import json
    import subprocess
    import tempfile
    out = tempfile.mktemp(suffix='.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o', out, path], check=True, capture_output=True)
    d = json.load(open(out))
    return sum(v['severity'] == 'error' for v in d['violations']), len(d['unconnected_items'])


def try_plans(path, name, plans, escape=False):
    import os
    """apply each plan (a function of a Fix) to a fresh copy of the board; keep the first that adds no design-rule
    error and leaves fewer connections open"""
    import shutil
    import subprocess
    base = drc_state(path)
    shutil.copy(path, path + '.plan')
    for k in range(len(plans)):
        shutil.copy(path + '.plan', path)
        sp = os.path.join(os.path.dirname(os.path.abspath(path)), 'scripted.json')
        shutil.copy(sp, sp + '.plan')
        subprocess.run([sys.executable, __file__, path, f'{name}:{k}'], check=True)
        if escape:                                  # the router's copper in the way is taken up (it routes it again)
            out = drc_json(path)
            subprocess.run(['python3', os.path.join(os.path.dirname(__file__), 'gr_io.py'), 'ripdrc', path, out])
        st = drc_state(path)
        print(f'  {name} plan {k}: errors, open {st} (was {base})', flush=True)
        if st[0] <= base[0] and (st[1] < base[1] or (escape and st[1] <= base[1] + 5)):
            os.remove(path + '.plan'); os.remove(sp + '.plan')
            return True
        shutil.copy(sp + '.plan', sp)
    shutil.copy(path + '.plan', path)
    os.remove(path + '.plan'); os.remove(sp + '.plan')
    return False


def k0_4_via_plans():
    """key SW5's node (K0_4) gets its via back beside its land 2, clear of R56"""
    def plan(dx, dy):
        def f_(f):
            x, y = f.pad('SW5', '2')
            f.track('K0_4', 'F.Cu', [(x, y), (x + dx, y + dy)], 0.15)
            f.via('K0_4', x + dx, y + dy)
        return f_
    return [plan(dx, dy) for dx, dy in ((-0.45, 0.0), (-0.45, 0.45), (0.0, -0.45), (-0.45, -0.45), (0.45, -0.45),
                                         (-0.9, 0.0), (0.0, 0.9))]


def straight_plans(net, ref_a, pin_a, ref_b, pin_b, mids):
    """a hand-laid B.Cu track from pad to pad through the given middle points (layout mm, relative to pad a);
    router copper in the way is taken up and laid again by the router"""
    def plan(mid):
        def f_(f):
            x, y = f.pad(ref_a, pin_a)
            pts = [(x, y)] + [(x + dx, y + dy) for dx, dy in mid] + [f.pad(ref_b, pin_b)]
            for net_, cx, cy in CLEAR.get(net, ()):         # leftovers in the way (an orphaned plane via)
                f.clear(net_, cx, cy, 0.1)
            f.track(net, 'B.Cu', pts, 0.1)
        return f_
    return [plan(m) for m in mids]


# R82's old plane via above the codec (its stub went with R82; the router had hung two short +3V3 stubs on it)
CLEAR = {'CODEC_GPIO3': [('+3V3', 30.51, 30.82)]}
STRAIGHT = {'b_codec_gpio3': ('CODEC_GPIO3', 'U14', '12', 'R56', '1', [[(0, 3.0)], [(0, 2.8)],
                                                                         [(0, 0.56), (0.55, 1.11), (0.55, 2.91)]])}
PLANS = {'k0_4_via': k0_4_via_plans}
PLANS.update({k: (lambda v=v: straight_plans(*v)) for k, v in STRAIGHT.items()})


# the order used on the committed board (see docs/handheld/README.md, "How to regenerate", for the router passes
# between them)
STEPS = [tag_connect_3v3, dropped_test_pads]


if __name__ == '__main__':
    import os
    names = sys.argv[2:] or [s.__name__ for s in STEPS]
    if len(names) == 1 and ':' in names[0]:          # one plan of a planned step, in its own process
        n, k = names[0].split(':')
        f = Fix(sys.argv[1])
        PLANS[n]()[int(k)](f)
        f.save()
        os._exit(0)
    if len(names) == 1 and names[0] in PLANS:
        ok = try_plans(sys.argv[1], names[0], PLANS[names[0]](), escape=names[0] in STRAIGHT)
        print('fix:', names[0], 'done' if ok else 'no plan fits', flush=True)
        sys.exit(0)
    if len(names) > 1:                    # one process per step: pcbnew 9.0.2 objects go bad after Remove()
        import subprocess
        for n in names:
            subprocess.run([sys.executable, __file__, sys.argv[1], n], check=True)
        sys.exit(0)
    f = Fix(sys.argv[1])
    globals()[names[0]](f)
    print('fix:', names[0], flush=True)
    f.save()
    import os
    os._exit(0)          # (see KEEP)          # pcbnew 9.0.2 crashes on interpreter exit after Remove()
