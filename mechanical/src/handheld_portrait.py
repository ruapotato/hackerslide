"""Hamnix handheld, PORTRAIT CONCEPT: body model (CadQuery), collision check, thickness stack, scene files.

  VENV/bin/python handheld_portrait.py [--out DIR]       (default mechanical/handheld_portrait/)

For David to compare with the landscape design (docs/handheld/portrait-concept.md).  Dimensions from
hardware/scripts/handheld_portrait_layout.py.  THERE IS NO BOARD LAYOUT FOR THIS VERSION: the parts under the board are
blocks of the right size in plausible places, to show that they fit (heights from data sheets).  A concept of an unbuilt design.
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
USB_X, JACK_Y = W / 2, 7.0
# blocks under the board (x0, y0, x1, y1, height): concept placement, heights from the data sheets in the BOM
UNDER = {'RT1062': (17.0, 41.0, 29.0, 53.0, 1.52), 'PSRAM1': (8.0, 48.0, 11.0, 50.0, 0.55), 'PSRAM2': (8.0, 44.0, 11.0, 46.0, 0.55),
         'NOR': (4.0, 38.5, 9.0, 44.5, 0.8), 'charger+3V3+gauge': (33.0, 46.0, 43.0, 54.0, 1.45), 'panel FPC connector': (20.0, 54.0, 43.0, 57.2, 1.0),
         'ESP32-C6 module': (44.7, 16.0, 61.3, 29.2, 2.4), 'microSD': (1.7, 17.0, 13.6, 28.5, 1.42), 'USB-C': (USB_X - 4.47, 1.4, USB_X + 4.47, 7.55, 1.76),
         'jack': (2.4, JACK_Y - 3.0, 14.6, JACK_Y + 3.0, 2.15), 'audio': (17.0, 18.0, 24.0, 24.0, 0.9), 'backlight': (33.0, 39.0, 40.0, 44.0, 2.0),
         'cell plug (low, 1.2 mm type)': (46.0, 52.0, 52.0, 56.0, 1.2), 'power key': (W - WALL - 3.6, 44.0, W - WALL - 0.3, 47.5, 1.35)}


def board():
    b = L.BOARD
    s = box(b['x0'], b['y0'], L.Z_PCB, b['x1'], b['y1'], L.Z_PCB_TOP, R - WALL - 0.2)
    s = s.cut(box(USB_X - 4.6, 0, L.Z_PCB - 1, USB_X + 4.6, b['y0'] + 5.9, L.Z_PCB_TOP + 1))
    s = s.cut(box(0, JACK_Y - 3.8, L.Z_PCB - 1, b['x0'] + 13.4, JACK_Y + 3.8, L.Z_PCB_TOP + 1))
    return s


def parts_bottom():
    out = None
    for n, (x0, y0, x1, y1, h) in UNDER.items():
        z1 = L.Z_PCB_TOP + 1.15 if n == 'jack' else L.Z_PCB_TOP + 0.3 if n == 'USB-C' else L.Z_PCB - 0.01
        b = box(x0, y0, L.Z_PCB - h, x1, y1, z1)
        out = b if out is None else out.union(b)
    return out


def switches():
    out = None
    for k in L.keys():
        for (x, y) in k['switches']:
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
    s = s.cut(box(-1, 16.5, L.Z_PCB - 1.62, WALL + 1, 29.0, L.Z_PCB + 0.1, 0.4))           # microSD slot
    s = s.cut(box(W - WALL - 1, 43.75, L.Z_PCB - 1.6, W + 1, 47.75, L.Z_PCB - 0.1, 0.5))    # power key
    return s


def front_plate():
    s = box(0, 0, L.Z_DECK, W, H, L.Z_TOP, R)
    s = s.cut(box(L.PANEL_X0 - 0.1, L.PANEL_Y0 - 0.1, L.Z_DECK - 1, L.PANEL_X0 + L.PANEL['w'] + 0.1, L.PANEL_Y1 + 0.1, L.Z_TOP + 1, 0.5))
    for (k, x0, y0, x1, y1) in caps_layout():
        s = s.cut(box(x0 - 0.15, y0 - 0.15, L.Z_DECK - 1, x1 + 0.15, y1 + 0.15, L.Z_TOP + 1, 0.9))
    for i in range(5):                                       # speaker grille over the speaker
        x = L.SPK_X0 + 2.0 + i * 2.4
        s = s.cut(box(x, L.SPK_Y0 + 2.5, L.Z_DECK - 1, x + 1.0, L.SPK_Y0 + L.SPEAKER['h'] - 2.5, L.Z_TOP + 1, 0.45))
    s = s.cut(cyl_z(20.0, 5.0, L.Z_DECK - 1, L.Z_TOP + 1, 0.8))       # microphone
    for x in (24.0, 26.5):
        s = s.cut(cyl_z(x, 11.0, L.Z_DECK - 1, L.Z_TOP + 1, 1.2))      # status and charge LEDs
    return s


def build():
    spk = box(L.SPK_X0, L.SPK_Y0, L.Z_PCB_TOP + 0.01, L.SPK_X0 + L.SPEAKER['w'], L.SPK_Y0 + L.SPEAKER['h'], L.Z_PCB_TOP + 0.01 + L.SPEAKER['t'], 1.0)
    return dict(back_shell=back_shell(), front_plate=front_plate(), board=board(), parts_bottom=parts_bottom(), switches=switches(),
                membrane=sheet(), keycaps=keycaps(), speaker=spk,
                cell=box(L.CELL_X0, L.CELL_Y0, L.Z_CELL, L.CELL_X0 + L.CELL['w'], L.CELL_Y1, L.Z_CELL + L.CELL_T, 1.5),
                panel=box(L.PANEL_X0, L.PANEL_Y0, L.Z_PANEL, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP - 0.7, 0.3),
                lens=box(L.PANEL_X0, L.PANEL_Y0, L.Z_TOP - 0.7, L.PANEL_X0 + L.PANEL['w'], L.PANEL_Y1, L.Z_TOP, 0.6),
                power_button=box(W - WALL - 0.25, 44.0, L.Z_PCB - 1.5, W + 0.3, 47.5, L.Z_PCB - 0.2, 0.4))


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
                   screen=[L.AA_X0, L.AA_Y0, L.Z_TOP, L.AA['w'], L.AA['h']], keys=caps, stack=stack,
                   portrait=True), open(os.path.join(out, 'stack.json'), 'w'), indent=1)
    print('screen zone', sum(t for _n, t in stack['screen']), 'keyboard zone', round(sum(t for _n, t in stack['keys']), 3))
    assert not bad


if __name__ == '__main__':
    main()
