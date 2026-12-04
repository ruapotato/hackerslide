"""Key legends on the v2 board's top silkscreen (David, 2026-12-03): each key's name and its Alt character, as "Q/1".

Runs on the routed board in place (hardware/handheld/handheld.kicad_pcb), after routing; it touches only F.SilkS.
Idempotent: legends live in a group named key_legends, which is removed and redrawn each run.  The switches'
reference designators move from F.SilkS to F.Fab, because the legend takes their spot above each switch
(between the rows of lands, where the 5.6 mm pitch leaves 2.25 mm).

    python3 handheld_silk.py [board.kicad_pcb]
"""
import sys
import pcbnew
import handheld_portrait_layout as HL

GROUP = 'key_legends'
H, W, T = 1.0, 0.8, 0.15            # text height, width, stroke (JLCPCB: >= 1.0 mm tall, >= 0.15 mm stroke)
DY = 2.8                            # legend centre above the switch centre: midway between this row's lands and the next
MAXW = HL.CAP_W - 0.4               # stay inside the key's own cell
NUDGE = {'Q': -0.3}                 # Q: 0.3 mm toward its switch, clear of the Tag-Connect J3's front pad above it


def legend(k):
    alt = k['sym']
    sep = '/ ' if alt == '\\' else '/'     # "/\\" side by side reads as a caret
    return f"{k['name']}{sep}{alt}" if alt else k['name']


def main(path):
    b = pcbnew.LoadBoard(path)
    old = [g for g in b.Groups() if g.GetName() == GROUP]
    for d in list(b.GetDrawings()):
        pg = d.GetParentGroup()
        if pg is not None and pg.GetName() == GROUP:
            pg.RemoveItem(d)
            b.Delete(d)
    for g in old:
        b.Delete(g)
    for fp in b.GetFootprints():
        if fp.GetReference().startswith('SW') and not fp.IsFlipped() and fp.Reference().GetLayer() == pcbnew.F_SilkS:
            fp.Reference().SetLayer(pcbnew.F_Fab)     # key switches only; the back-side switches keep theirs
    g = pcbnew.PCB_GROUP(b)
    g.SetName(GROUP)
    b.Add(g)
    n = 0
    for k in HL.keys():
        x, y = HL.pcb(k['x'], k['y'] + DY + NUDGE.get(k['name'], 0.0))
        t = pcbnew.PCB_TEXT(b)
        t.SetText(legend(k))
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        t.SetTextThickness(pcbnew.FromMM(T))
        w = W
        while True:
            t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(w), pcbnew.FromMM(H)))
            bw = t.GetBoundingBox().GetWidth() / 1e6
            if bw <= MAXW * (k['w'] if k['w'] > 1 else 1) or w <= 0.45:
                break
            w -= 0.05
        b.Add(t)
        g.AddItem(t)
        n += 1
        print(f"{legend(k):10s} width {w:.2f} -> {bw:.2f} mm")
    b.Save(path)
    print(f'{n} legends on F.SilkS')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '../handheld/handheld.kicad_pcb')
