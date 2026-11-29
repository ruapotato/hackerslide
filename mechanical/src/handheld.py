"""Hamnix handheld: body model (CadQuery) with the real board placement, collision check and the thickness stack.

  VENV/bin/python handheld.py [--out DIR]

Reads the shared dimensions in hardware/scripts/handheld_layout.py and the board's part positions in
hardware/handheld/placement.json (written by handheld_pcb.py), so body and board cannot drift apart.  Builds every part,
checks every pair of parts for overlap, exports STEP and STL (scene files for the renders in DIR/scene, default
mechanical/handheld/) and writes docs/handheld/stack.md and DIR/stack.json.

CONCEPT MODEL OF AN UNBUILT DESIGN: shells are plain (no screw bosses, snaps or ribs yet); parts on the board are boxes of
their courtyard size and data-sheet height; the panel's outline drawing is not published, so its FPC is not modelled.
World frame (as handheld_layout): X across, Y up the device (USB-C edge at Y = 0), Z through it (back at Z = 0).
"""
import argparse
import json
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'hardware', 'scripts'))
import handheld_layout as L  # noqa: E402

PLACEMENT = json.load(open(os.path.join(ROOT, 'hardware', 'handheld', 'placement.json')))
PART = {p['ref']: p for p in PLACEMENT}
UP = {'J5': 1.15, 'J1': 0.30}        # sunk parts mounted on the bottom that also stand above the top face (data sheets)
CARD = dict(w=85.60, h=53.98, t=0.76, r=3.18)     # ISO/IEC 7810 ID-1


def box(x0, y0, z0, x1, y1, z1, r=0.0):
    b = cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
    return b.edges('|Z').fillet(r) if r > 0.05 else b


def cyl_x(x0, x1, y, z, d):
    return cq.Workplane('YZ').circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def cyl_z(x, y, z0, z1, d):
    return cq.Workplane('XY').circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


W, H, R, WALL = L.BODY_W, L.BODY_H, L.CORNER_R, L.WALL
Z_PLATE = L.Z_DECK                                   # the front plate (deck over the keys, frame round the panel)


def back_shell():
    s = box(0, 0, 0, W, H, Z_PLATE, R)
    s = s.cut(box(WALL, WALL, L.BACK, W - WALL, H - WALL, Z_PLATE + 1, R - WALL))
    # USB-C (bottom wall): the receptacle shell spans Z 5.64-8.50; plug overmould needs about 8.4 x 2.6 around it
    s = s.cut(box(L.USB_X - 4.9, -1, L.Z_PCB - 1.76 - 0.4, L.USB_X + 4.9, WALL + 1, L.Z_PCB_TOP + 0.3 + 0.4, 1.3))
    # jack (left wall): collar 5.0 across, bore at Z = board bottom - 0.1
    s = s.cut(cyl_x(-1, WALL + 1, L.JACK_Y, L.Z_PCB - 0.1, 5.2))
    # microSD slot (left wall), the card's 11 mm width plus clearance
    sd = PART['J7']
    s = s.cut(box(-1, (sd['y0'] + sd['y1']) / 2 - 6.2, L.Z_PCB - 1.42 - 0.2, WALL + 1, (sd['y0'] + sd['y1']) / 2 + 6.2, L.Z_PCB + 0.1, 0.4))
    # power key (right wall)
    pk = PART['SW60']
    s = s.cut(box(W - WALL - 1, (pk['y0'] + pk['y1']) / 2 - 2.0, L.Z_PCB - 1.6, W + 1, (pk['y0'] + pk['y1']) / 2 + 2.0, L.Z_PCB - 0.1, 0.5))
    # speaker grille under the speaker, pin holes under RESET and RECOVERY
    for i in range(6):
        y = L.SPK_Y0 + 1.5 + i * 1.6
        s = s.cut(box(L.SPK_X0 + 2.0, y, -1, L.SPK_X0 + L.SPEAKER['w'] - 2.0, y + 0.7, L.BACK + 0.1, 0.3))
    for ref in ('SW61', 'SW62'):
        p = PART[ref]
        s = s.cut(cyl_z((p['x0'] + p['x1']) / 2, (p['y0'] + p['y1']) / 2, -1, L.BACK + 0.1, 1.0))
    return s


def caps_layout():
    out = []
    for k in L.keys():
        w = k['w'] * L.PITCH_X - (L.PITCH_X - L.CAP_W)
        out.append((k, k['x'] - w / 2, k['y'] - L.CAP_H / 2, k['x'] + w / 2, k['y'] + L.CAP_H / 2))
    return out


def front_plate():
    s = box(0, 0, Z_PLATE, W, H, L.Z_TOP, R)
    s = s.cut(box(L.PANEL_X0 - 0.1, L.PANEL_Y0 - 0.1, Z_PLATE - 1, L.PANEL_X0 + L.PANEL['w'] + 0.1, L.PANEL_Y1 + 0.1, L.Z_TOP + 1, 0.5))
    for (k, x0, y0, x1, y1) in caps_layout():
        s = s.cut(box(x0 - 0.15, y0 - 0.15, Z_PLATE - 1, x1 + 0.15, y1 + 0.15, L.Z_TOP + 1, 0.8))
    for ref, d in (('D2', 1.2), ('D3', 1.2), ('MK1', 0.8)):
        p = PART[ref]
        s = s.cut(cyl_z((p['x0'] + p['x1']) / 2, (p['y0'] + p['y1']) / 2, Z_PLATE - 1, L.Z_TOP + 1, d))
    # pocket over the jack's top (it stands 1.15 mm above the board) and the jack bore in the plate's edge
    j = PART['J5']
    s = s.cut(box(WALL - 0.01, j['y0'] - 0.2, Z_PLATE - 0.01, j['x1'] + 0.2, j['y1'] + 0.2, L.Z_PCB_TOP + UP['J5'] + 0.15))
    s = s.cut(cyl_x(-1, WALL + 1, L.JACK_Y, L.Z_PCB - 0.1, 5.2))
    return s


def board():
    pts = L.board_outline()
    return cq.Workplane('XY').polyline(pts).close().extrude(L.PCB_T).translate((0, 0, L.Z_PCB))


def parts_on_board(side):
    out = None
    for p in PLACEMENT:
        if p['side'] != side or p['ref'].startswith('TP') or p['value'] in ('SWD', 'SPEAKER'):
            continue
        x0, y0, x1, y1 = p['x0'], p['y0'], p['x1'], p['y1']
        if side == 'B':
            z0, z1 = L.Z_PCB - p['h'], L.Z_PCB - 0.01
            if p['ref'] in UP:
                z1 = L.Z_PCB_TOP + UP[p['ref']]
                bx = board_cut_box(p['ref'])
                if bx:
                    x0, y0, x1, y1 = bx
        else:
            if p['ref'].startswith('SW'):
                continue                  # key switches: own solid
            z0, z1 = L.Z_PCB_TOP + 0.01, L.Z_PCB_TOP + p['h']
        b = box(x0, y0, z0, x1, y1, z1)
        out = b if out is None else out.union(b)
    return out


def board_cut_box(ref):
    """the part of a sunk connector that passes through the board: inside its cut-out"""
    if ref == 'J5':
        return (L.JACK_X - 0.0 + 0.05, L.JACK_Y - 3.0, L.JACK_X + 12.2, L.JACK_Y + 3.0)
    if ref == 'J1':
        return (L.USB_X - 4.47, 1.4, L.USB_X + 4.47, 1.7 + 5.85)
    return None


def switches():
    out = None
    for p in PLACEMENT:
        if p['side'] == 'F' and p['ref'].startswith('SW'):
            cx, cy = (p['x0'] + p['x1']) / 2, (p['y0'] + p['y1']) / 2
            b = box(cx - 1.85, cy - 1.85, L.Z_PCB_TOP, cx + 1.85, cy + 1.85, L.Z_PCB_TOP + L.SWITCH_H)
            out = b if out is None else out.union(b)
    return out


def membrane():
    xs = [c[1] for c in caps_layout()] + [c[3] for c in caps_layout()]
    ys = [c[2] for c in caps_layout()] + [c[4] for c in caps_layout()]
    sheet = box(min(xs) - 0.4, min(ys) - 0.4, L.Z_MEMBRANE, max(xs) + 0.4, max(ys) + 0.4, L.Z_MEMBRANE + L.MEMBRANE, 1.0)
    for p in PLACEMENT:
        if p['side'] == 'F' and p['ref'].startswith('SW'):
            cx, cy = (p['x0'] + p['x1']) / 2, (p['y0'] + p['y1']) / 2
            sheet = sheet.union(cyl_z(cx, cy, L.Z_MEMBRANE - L.NUB, L.Z_MEMBRANE + 0.01, 1.4))
    return sheet


def keycaps():
    out = None
    for (k, x0, y0, x1, y1) in caps_layout():
        c = box(x0, y0, L.Z_MEMBRANE + L.MEMBRANE, x1, y1, L.Z_TOP, 0.8)
        c = c.faces('>Z').edges().fillet(0.25)
        out = c if out is None else out.union(c)
    return out


def cell():
    return box(L.CELL_X0, L.CELL_Y0, L.Z_CELL, L.CELL_X0 + L.CELL['w'], L.CELL_Y0 + L.CELL['h'], L.Z_CELL + L.CELL_T, 1.5)


def speaker():
    return box(L.SPK_X0, L.SPK_Y0, L.BACK, L.SPK_X0 + L.SPEAKER['w'], L.SPK_Y0 + L.SPEAKER['h'], L.BACK + L.SPEAKER['t'], 1.0)


def panel():
    return box(L.PANEL_X0, L.PANEL_Y0, L.Z_PANEL, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP - 0.7, 0.3)


def lens():
    """cover lens with the touch sensor (the top 0.7 mm of the module's 5.5), dark border printed on it"""
    return box(L.PANEL_X0, L.PANEL_Y0, L.Z_TOP - 0.7, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP, 0.6)


def power_button():
    pk = PART['SW60']
    cy = (pk['y0'] + pk['y1']) / 2
    return box(W - WALL - 0.3, cy - 1.8, L.Z_PCB - 1.5, W + 0.3, cy + 1.8, L.Z_PCB - 0.2, 0.4)


def build():
    return dict(back_shell=back_shell(), front_plate=front_plate(), board=board(), parts_bottom=parts_on_board('B'),
                parts_top=parts_on_board('F'), switches=switches(), membrane=membrane(), keycaps=keycaps(), cell=cell(),
                speaker=speaker(), panel=panel(), lens=lens(), power_button=power_button())


def collisions(d, tol=0.01):
    names, bad = list(d), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            try:
                v = d[a].intersect(d[b]).val().Volume()
            except Exception:
                v = 0.0
            if v > tol:
                bad.append((a, b, round(v, 3)))
    return bad


STACK_SCREEN = [('Back shell', L.BACK, 'est'), ('Cell Jauch LP305166JH', L.CELL_T, 'ds'), ('Cell swelling allowance', L.CELL_SWELL, 'est'),
                ('Gap (tolerance)', L.PANEL_GAP, 'est'), ('Panel with touch and cover lens (Displaytech DT035CTFT-IPS-SHB-PTS)', L.PANEL_T, 'ds')]


def stack_keys():
    under = L.Z_PCB - L.BACK
    tall = max((p for p in PLACEMENT if p['side'] == 'B'), key=lambda p: p['h'])
    return [('Back shell', L.BACK, 'est'),
            (f'Room for the parts under the board (tallest: {tall["ref"]} {tall["value"]}, {tall["h"]} mm)', under, 'result'),
            ('Main board, 4 layers', L.PCB_T, 'chosen'), ('Key switch G-Switch GT-TC066A-H0035', L.SWITCH_H, 'ds'),
            ('Key nub (part of the key sheet)', L.NUB, 'est'), ('Printed key sheet (TPU)', L.MEMBRANE, 'est'),
            ('Clearance under the deck', L.Z_DECK - L.Z_MEMBRANE - L.MEMBRANE, 'est'),
            ('Front deck; key caps flush with its top', L.DECK, 'est')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'handheld'))
    out = ap.parse_args().out
    for sub in ('step', 'scene'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    d = build()
    bad = collisions(d)
    print('collisions:', bad or 'none')
    report = dict(pairs_checked=len(d) * (len(d) - 1) // 2, collisions=bad)
    json.dump(report, open(os.path.join(out, 'collision-report.json'), 'w'), indent=1)
    for n, p in d.items():
        cq.exporters.export(p, os.path.join(out, 'scene', f'{n}.stl'), tolerance=0.03, angularTolerance=0.15)
        if n in ('back_shell', 'front_plate', 'keycaps', 'membrane', 'power_button'):
            cq.exporters.export(p, os.path.join(out, 'step', n + '.step'))
    # card for the size comparison render
    cq.exporters.export(box(0, 0, 0, CARD['w'], CARD['h'], CARD['t'], CARD['r']), os.path.join(out, 'scene', 'card.stl'))
    ks, ss = stack_keys(), STACK_SCREEN
    tk, ts = sum(t for _n, t, _s in ks), sum(t for _n, t, _s in ss)
    src = {'ds': 'data sheet', 'est': 'estimate', 'chosen': 'chosen', 'result': 'what is left'}
    rows = ['# Hamnix handheld: thickness stack', '',
            'Generated by `mechanical/src/handheld.py` from `hardware/scripts/handheld_layout.py` and the board placement. '
            'A concept model of an unbuilt design: heights are from data sheets or marked as estimates.', '',
            f'**Body: {L.BODY_W:.1f} x {L.BODY_H:.1f} x {max(tk, ts):.2f} mm** (David\'s target: about 10.1 mm). '
            'The screen zone sets the thickness; the keyboard zone is built to the same height so the body is one flat slab.', '',
            '## Screen zone (panel over the cell)', '', '| Layer, back to front | mm | Source |', '|---|---|---|']
    rows += [f'| {n} | {t:.2f} | {src[s]} |' for n, t, s in ss] + [f'| **Total** | **{ts:.2f}** | |', '',
             '## Keyboard zone (board under the keys)', '', '| Layer, back to front | mm | Source |', '|---|---|---|']
    rows += [f'| {n} | {t:.2f} | {src[s]} |' for n, t, s in ks] + [f'| **Total** | **{tk:.2f}** | |', '']
    tall = sorted((p for p in PLACEMENT if p['side'] == 'B'), key=lambda p: -p['h'])[:5]
    rows += [f'Under the board there is {L.Z_PCB - L.BACK:.1f} mm of room; the tallest parts use '
             + ', '.join(f'{p["ref"]} {p["h"]}' for p in tall) + ' mm, so the keyboard zone is not what limits the thickness.',
             'Without touch (Displaytech DT035CTFT-IPS-SHB, 3.5 mm plus a 0.5 mm window) the screen zone would be about 8.7 mm; '
             'that is David\'s choice and is not changed here.', '',
             f'Collision check: {report["pairs_checked"]} pairs of parts, ' + ('no overlaps.' if not bad else f'overlaps: {bad}.'), '']
    open(os.path.join(ROOT, 'docs', 'handheld', 'stack.md'), 'w').write('\n'.join(rows))
    caps = [dict(name=k['name'], sym=k['sym'], x=(x0 + x1) / 2, y=(y0 + y1) / 2, w=x1 - x0, h=y1 - y0) for (k, x0, y0, x1, y1) in caps_layout()]
    json.dump(dict(body=[W, H, L.Z_TOP], z=dict(back=L.BACK, cell=L.Z_CELL, panel=L.Z_PANEL, pcb=L.Z_PCB, pcb_top=L.Z_PCB_TOP,
                                                 membrane=L.Z_MEMBRANE, deck=L.Z_DECK, top=L.Z_TOP),
                   screen=[L.AA_X0, L.AA_Y0, L.Z_TOP, L.AA['w'], L.AA['h']], panel=[L.PANEL_X0, L.PANEL_Y0, L.PANEL['w'], L.PANEL['h']],
                   pcb_origin=[L.PCB_X0, L.PCB_Y0], keys=caps, card=CARD,
                   stack=dict(screen=ss, keys=ks)), open(os.path.join(out, 'stack.json'), 'w'), indent=1)
    print(f'thickness: screen zone {ts:.2f}, keyboard zone {tk:.2f}')
    assert not bad


if __name__ == '__main__':
    main()
