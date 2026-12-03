"""Hamnix handheld, PORTRAIT layout (David's choice): body model (CadQuery), collision check, thickness stack, scene files.

  VENV/bin/python handheld_portrait.py [--out DIR]       (default mechanical/handheld_portrait/)

Dimensions from hardware/scripts/handheld_portrait_layout.py; the parts on the board from hardware/handheld/placement.json
(written by handheld_pcb.py), as boxes of their body outline and data-sheet height.  A model of an unbuilt design.
"""
import argparse
import json
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'hardware', 'scripts'))
sys.path.insert(0, HERE)
import handheld_portrait_layout as L  # noqa: E402
from handheld import box, cyl_x, cyl_z, collisions  # noqa: E402

W, H, R, WALL = L.BODY_W, L.BODY_H, L.CORNER_R, L.WALL
USB_X, JACK_Y = L.USB_X, L.JACK_Y
PLACEMENT = json.load(open(os.path.join(ROOT, 'hardware', 'handheld', 'placement.json')))
PART = {p['ref']: p for p in PLACEMENT}
UP = {'J5': 1.15, 'J1': 0.30}        # sunk parts on the bottom that also stand above the top face (data sheets)


def cxy(ref):
    p = PART[ref]
    return (p['x0'] + p['x1']) / 2, (p['y0'] + p['y1']) / 2


def board():
    pts = L.board_outline()
    return cq.Workplane('XY').polyline(pts).close().extrude(L.PCB_T).translate((0, 0, L.Z_PCB))


def parts_on_board(side):
    out = None
    for p in PLACEMENT:
        if p['side'] != side or p['ref'].startswith(('TP', 'SW')) or p['value'] in ('SWD', 'SPEAKER'):
            continue
        x0, y0, x1, y1 = p['x0'], p['y0'], p['x1'], p['y1']
        if side == 'B':
            z0, z1 = L.Z_PCB - p['h'], L.Z_PCB - 0.01
            if p['ref'] == 'J5':
                x0, y0, x1, y1, z1 = L.JACK_X + 0.05, JACK_Y - 3.0, L.JACK_X + 12.2, JACK_Y + 3.0, L.Z_PCB_TOP + UP['J5']
            if p['ref'] == 'J1':
                x0, y0, x1, y1, z1 = USB_X - 4.47, 1.4, USB_X + 4.47, 1.7 + 5.85, L.Z_PCB_TOP + UP['J1']
        else:
            z0, z1 = L.Z_PCB_TOP + 0.01, L.Z_PCB_TOP + p['h']
        b = box(x0, y0, z0, x1, y1, z1)
        out = b if out is None else out.union(b)
    return out


def switches():
    out = None
    for p in PLACEMENT:
        if p['side'] == 'F' and p['ref'].startswith('SW'):
            x, y = cxy(p['ref'])
            b = box(x - 1.85, y - 1.85, L.Z_PCB_TOP, x + 1.85, y + 1.85, L.Z_PCB_TOP + L.SWITCH_H)
            out = b if out is None else out.union(b)
    return out


def caps_layout():
    out = []
    for k in L.keys():
        w = k['w'] * L.PITCH_X - (L.PITCH_X - L.CAP_W)
        out.append((k, k['x'] - w / 2, k['y'] - L.CAP_H / 2, k['x'] + w / 2, k['y'] + L.CAP_H / 2))
    return out


def keycaps():
    """caps flush with the deck, each on a plunger (2 mm) down to its switch: the 5.5 mm key stack of this version"""
    out = None
    for (k, x0, y0, x1, y1) in caps_layout():
        c = box(x0, y0, L.Z_SHEET + L.SHEET, x1, y1, L.Z_TOP, 0.9).faces('>Z').edges().fillet(0.3)
        for (x, y) in k['switches']:
            c = c.union(cyl_z(x, y, L.Z_PCB_TOP + L.SWITCH_H, L.Z_SHEET + 0.01, 2.0))
        out = c if out is None else out.union(c)
    return out


def sheet():
    xs = [c[1] for c in caps_layout()] + [c[3] for c in caps_layout()]
    ys = [c[2] for c in caps_layout()] + [c[4] for c in caps_layout()]
    s = box(min(xs) - 0.4, min(ys) - 0.4, L.Z_SHEET, max(xs) + 0.4, max(ys) + 0.4, L.Z_SHEET + L.SHEET, 1.0)
    for (k, *_r) in caps_layout():
        for (x, y) in k['switches']:
            s = s.cut(cyl_z(x, y, L.Z_SHEET - 1, L.Z_SHEET + 1, 2.0))
    return s


def back_shell():
    s = box(0, 0, 0, W, H, L.Z_DECK, R)
    s = s.cut(box(WALL, WALL, L.BACK, W - WALL, H - WALL, L.Z_DECK + 1, R - WALL))
    s = s.cut(box(USB_X - 4.9, -1, L.Z_PCB - 1.76 - 0.4, USB_X + 4.9, WALL + 1, L.Z_PCB_TOP + 0.3 + 0.4, 1.3))
    s = s.cut(cyl_x(-1, WALL + 1, JACK_Y, L.Z_PCB - 0.1, 5.2))
    sx, sy = cxy('J7')
    s = s.cut(box(-1, sy - 6.2, L.Z_PCB - 1.62, WALL + 1, sy + 6.2, L.Z_PCB + 0.1, 0.4))     # microSD slot
    px, py = cxy('SW60')
    s = s.cut(box(W - WALL - 1, py - 2.0, L.Z_PCB - 1.6, W + 1, py + 2.0, L.Z_PCB - 0.1, 0.5))   # power key
    for ref in ('SW61', 'SW62'):                                                              # RESET, RECOVERY pin holes
        s = s.cut(cyl_z(*cxy(ref), -1, L.BACK + 0.1, 1.0))
    return s


def front_plate():
    s = box(0, 0, L.Z_DECK, W, H, L.Z_TOP, R)
    s = s.cut(box(L.PANEL_X0 - 0.1, L.PANEL_Y0 - 0.1, L.Z_DECK - 1, L.PANEL_X0 + L.PANEL['w'] + 0.1, L.PANEL_Y1 + 0.1, L.Z_TOP + 1, 0.5))
    for (k, x0, y0, x1, y1) in caps_layout():
        s = s.cut(box(x0 - 0.15, y0 - 0.15, L.Z_DECK - 1, x1 + 0.15, y1 + 0.15, L.Z_TOP + 1, 0.9))
    for i in range(5):                                       # speaker grille over the speaker
        x = L.SPK_X0 + 2.0 + i * 2.4
        s = s.cut(box(x, L.SPK_Y0 + 2.5, L.Z_DECK - 1, x + 1.0, L.SPK_Y0 + L.SPEAKER['h'] - 2.5, L.Z_TOP + 1, 0.45))
    s = s.cut(cyl_z(*cxy('MK1'), L.Z_DECK - 1, L.Z_TOP + 1, 0.8))      # microphone
    for ref in ('D2', 'D3'):
        s = s.cut(cyl_z(*cxy(ref), L.Z_DECK - 1, L.Z_TOP + 1, 1.2))     # status and charge LEDs
    return s


def build():
    spk = box(L.SPK_X0, L.SPK_Y0, L.Z_PCB_TOP + 0.01, L.SPK_X0 + L.SPEAKER['w'], L.SPK_Y0 + L.SPEAKER['h'], L.Z_PCB_TOP + 0.01 + L.SPEAKER['t'], 1.0)
    py = cxy('SW60')[1]
    return dict(back_shell=back_shell(), front_plate=front_plate(), board=board(), parts_bottom=parts_on_board('B'),
                parts_top=parts_on_board('F'), switches=switches(),
                membrane=sheet(), keycaps=keycaps(), speaker=spk,
                cell=box(L.CELL_X0, L.CELL_Y0, L.Z_CELL, L.CELL_X0 + L.CELL['w'], L.CELL_Y1, L.Z_CELL + L.CELL_T, 1.5),
                panel=box(L.PANEL_X0, L.PANEL_Y0, L.Z_PANEL, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP - 0.7, 0.3),
                lens=box(L.PANEL_X0, L.PANEL_Y0, L.Z_TOP - 0.7, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP, 0.6),
                power_button=box(W - WALL - 0.25, py - 1.8, L.Z_PCB - 1.5, W + 0.3, py + 1.8, L.Z_PCB - 0.2, 0.4))


# 6-layer board (David, 2026-12-02: "If we have to do six layers so be it"), JLCPCB as the reference fab, read from its
# public pages on 2026-12-02 (jlcpcb.com/impedance, jlcpcb.com/6-layer-pcb, jlcpcb.com/capabilities/pcb-capabilities):
# 6-layer boards are listed at 0.8 / 1.0 / 1.2 / 1.6 / 2.0 mm finished thickness, but impedance-controlled 6-layer
# stack-ups only at 1.2 / 1.6 / 2.0 mm; the 1.6 mm ones are published layer by layer (JLC06161H-3313: 35 um copper,
# 3313 prepreg 0.0994, 0.55 core, 2116 prepreg 0.1088, 0.55 core, 3313 prepreg 0.0994, 35 um copper); the 1.2 mm
# tables are only served by the site's calculator.  Via in pad is free on 6 layers.
LAYERS6 = [('F.Cu', 'key switches, LEDs, speaker pads; signal (USB pair)'), ('In1.Cu', 'ground plane'),
           ('In2.Cu', 'signal'), ('In3.Cu', '+3V3 plane with the VDD_SOC island; signal'), ('In4.Cu', 'ground plane'),
           ('B.Cu', 'every other part; signal (BGA escape, crystals)')]


def board_stackup_rows():
    """the board's layer use and what each 6-layer thickness does to the body (the body thickness is David's call)"""
    gap, under = L.Z_PANEL - L.Z_PCB_TOP, L.UNDER
    plunger = L.Z_SHEET - L.Z_PCB_TOP - L.SWITCH_H
    panel_zone = [p for p in PLACEMENT if p['side'] == 'B' and p['y1'] > L.PANEL_Y0]
    out = ['## Board: 6 layers', '',
           'Layer use (every signal layer lies next to a ground plane):', '', '| Layer | Use |', '|---|---|']
    out += [f'| {n} | {u} |' for n, u in LAYERS6]
    out += ['', 'USB pair 0.13 / 0.15 mm on F.Cu over In1: 90.9 ohm with 3313 prepreg (0.0994 mm, er 4.1) between L1 and L2, '
            'the outer prepreg of JLCPCB\'s JLC06161H-3313 (and of its 0.8 mm 4-layer stack-up). Through vias 0.30 / 0.15 mm '
            '(JLCPCB\'s multilayer minimum hole); vias in SMD pads are used and must be ordered filled and capped (free on '
            '6 layers, their default there).', '',
            '**Thickness options** (JLCPCB, public pages read 2026-12-02). **Chosen: 0.8 mm** (David, 2026-12-03: "v2 as thin '
            'as we can, with still good battery life"), so the USB pair is not impedance-controlled (accepted). '
            f'The model is drawn with a {L.PCB_T:.1f} mm board.', '',
            '| Board | Impedance-controlled stack-up published | Body if nothing else changes | To stay at 10.10 mm |', '|---|---|---|---|']
    for t, imp in ((0.8, 'no (6 layers listed at 0.8 mm, impedance stack-ups start at 1.2 mm)'),
                   (1.2, 'yes (thinnest; layer table only in their calculator)'),
                   (1.6, 'yes (JLC06161H-3313, layer by layer)')):
        d = t - L.PCB_T
        body = L.Z_TOP + d
        room = under - d - 0.2
        tall = [f"{p['ref']} {p['h']}" for p in sorted(panel_zone, key=lambda p: -p['h']) if p['h'] > room + 1e-6]
        keep = 'as drawn' if d <= 0 else (f'parts under the board below the panel at most {room:.1f} mm '
                                          f'({", ".join(tall) or "all fit"} over), key plunger {plunger - d:.1f} mm instead of {plunger:.1f}')
        out.append(f'| {t:.1f} mm | {imp} | {body:.2f} mm | {keep} |')
    out += ['', 'The keyboard zone absorbs a thicker board in the key plungers; the strip where the board runs under the panel '
            f'({gap:.1f} mm gap, {under:.1f} mm under the board) does not. A board that stops at the panel\'s edge (keys-only '
            'footprint) would leave only the keyboard zone, so any of the three thicknesses would keep 10.10 mm; see '
            '[README](README.md#board-footprint-keys-only-or-20-mm-under-the-panel).', '']
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'handheld_portrait'))
    out = ap.parse_args().out
    os.makedirs(os.path.join(out, 'scene'), exist_ok=True)
    d = build()
    bad = collisions(d)
    print('collisions:', bad or 'none')
    json.dump(dict(pairs_checked=len(d) * (len(d) - 1) // 2, collisions=bad), open(os.path.join(out, 'collision-report.json'), 'w'), indent=1)
    for n, p in d.items():
        cq.exporters.export(p, os.path.join(out, 'scene', f'{n}.stl'), tolerance=0.03, angularTolerance=0.15)
    caps = [dict(name=k['name'], sym=k['sym'], x=(x0 + x1) / 2, y=(y0 + y1) / 2, w=x1 - x0, h=y1 - y0) for (k, x0, y0, x1, y1) in caps_layout()]
    stack = dict(screen=[['Back shell', L.BACK], ['Cell (turned)', L.CELL_T], ['Swelling allowance', L.CELL_SWELL], ['Gap', L.PANEL_GAP],
                         ['Panel with touch and lens', L.PANEL_T]],
                 keys=[['Back shell', L.BACK], ['Parts under the board (ESP32-C6 2.4) + air', L.UNDER], ['Board', L.PCB_T],
                       ['Switch', L.SWITCH_H], ['Key plunger', L.Z_SHEET - L.Z_PCB_TOP - L.SWITCH_H], ['Key sheet', L.SHEET],
                       ['Clearance', 0.05], ['Deck, caps flush', L.DECK]])
    json.dump(dict(body=[W, H, L.Z_TOP], z=dict(back=L.BACK, panel=L.Z_PANEL, pcb=L.Z_PCB, pcb_top=L.Z_PCB_TOP, sheet=L.Z_SHEET,
                                                 deck=L.Z_DECK, top=L.Z_TOP),
                   screen=[L.AA_X0, L.AA_Y0, L.Z_TOP, L.AA['w'], L.AA['h']], keys=caps, stack=stack, pcb_origin=[L.PCB_X0, L.PCB_Y0],
                   portrait=True), open(os.path.join(out, 'stack.json'), 'w'), indent=1)
    ts, tk = sum(t for _n, t in stack['screen']), sum(t for _n, t in stack['keys'])
    tall = sorted((p for p in PLACEMENT if p['side'] == 'B'), key=lambda p: -p['h'])[:5]
    rows = ['# Hamnix handheld (portrait): thickness stack', '',
            'Generated by `mechanical/src/handheld_portrait.py` from `hardware/scripts/handheld_portrait_layout.py` and the board '
            'placement. A model of an unbuilt design: heights from data sheets, the rest estimates. (The landscape layout\'s stack '
            'is in the git history of this file.)', '',
            f'**Body: {W:.1f} x {H:.1f} x {max(ts, tk):.2f} mm** (David\'s target: about 10.1 mm), one flat slab.', '',
            '## Screen zone (panel over the cell)', '', '| Layer, back to front | mm |', '|---|---|']
    rows += [f'| {n} | {t:.2f} |' for n, t in stack['screen']] + [f'| **Total** | **{ts:.2f}** |', '',
             '## Board under the panel\'s lower 20 mm', '', '| Layer | mm |', '|---|---|',
             f'| Back shell | {L.BACK:.2f} |', f'| Parts under the board, with air | {L.UNDER:.2f} |', f'| Board | {L.PCB_T:.2f} |',
             f'| Gap to the panel\'s back | {L.Z_PANEL - L.Z_PCB_TOP:.2f} |', f'| Panel with touch and lens | {L.PANEL_T:.2f} |',
             f'| **Total** | **{L.Z_TOP:.2f}** |', '',
             '## Keyboard zone', '', '| Layer, back to front | mm |', '|---|---|']
    rows += [f'| {n} | {t:.2f} |' for n, t in stack['keys']] + [f'| **Total** | **{tk:.2f}** |', '',
             f'Tallest parts under the board: ' + ', '.join(f'{p["ref"]} {p["h"]}' for p in tall) + ' mm (room 2.4 mm plus 0.2 mm air;'
             ' J2 counts the mated plug, estimated).', '',
             f'Collision check: {len(d) * (len(d) - 1) // 2} pairs of parts, ' + ('no overlaps.' if not bad else f'overlaps: {bad}.'), '']
    rows += board_stackup_rows()
    open(os.path.join(ROOT, 'docs', 'handheld', 'stack.md'), 'w').write('\n'.join(rows))
    print('screen zone', ts, 'keyboard zone', round(tk, 3))
    assert not bad


if __name__ == '__main__':
    main()
