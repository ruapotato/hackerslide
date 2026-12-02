"""Hamnix handheld, TEENSY VARIANT (a concept for David to look at, branch teensy-variant): the portrait design with a
real Teensy 4.1 module as the brain instead of the bare i.MX RT1062, memory and crystals on the main board.

  VENV/bin/python handheld_teensy.py [--out DIR]       (default mechanical/handheld_teensy/)

The Teensy lies ACROSS the body, in the same plane as the main board, in a cut-out where the processor, memory and
crystals are today (between the keys and the cell).  Short soldered wires join its edge pins to pads on the main board.
Its micro-USB reaches the RIGHT wall and becomes the only USB port (data and charging); the main board's USB-C goes.

Nothing on main changes: this script takes the portrait design's numbers (hardware/scripts/handheld_portrait_layout.py,
hardware/handheld/placement.json), widens and thickens the body only as far as the Teensy needs, and writes its own
STLs and stack.json.  Teensy sizes: mechanical/render/devkit_parts.py (PJRC's dimension drawing; socket and chip
heights approx.).  Width and thickness are worked out below from the rules in WIDTH and THICKNESS; nothing is typed in.
"""
import argparse
import json
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'hardware', 'scripts'))
sys.path.insert(0, os.path.join(ROOT, 'mechanical', 'render'))
sys.path.insert(0, HERE)
import handheld_portrait_layout as L  # noqa: E402
import devkit_parts as DK  # noqa: E402

# ------------------------------------------------------------------------------------------------ variant parameters
T41 = DK.TEENSY
T41_TOP = [  # parts on the Teensy's top face, in its own frame (x along, USB at -x; y across): (name, cx, cy, l, w, h)
    ('usb', T41['usb']['x'] - T41['usb']['over'] + T41['usb']['d'] / 2, 0.0, T41['usb']['d'], T41['usb']['w'], T41['usb']['h']),
    ('sd', T41['sd']['x1'] - T41['sd']['l'] / 2, 0.0, T41['sd']['l'], T41['sd']['w'], T41['sd']['h']),
    ('mcu', T41['mcu']['x'], T41['mcu']['y'], T41['mcu']['s'], T41['mcu']['s'], T41['mcu']['h']),
    ('button', T41['button']['x'], T41['button']['y'], T41['button']['l'], T41['button']['w'], T41['button']['h']),
    ('crystal', T41['crystal']['x'], T41['crystal']['y'], T41['crystal']['l'], T41['crystal']['w'], T41['crystal']['h']),
] + [(f'chip{i}', c['x'], c['y'], c['l'], c['w'], c['h']) for i, c in enumerate(T41['chips'])]
PSRAM_H = 1.75                 # underside: SOP-8 (150 mil) PSRAM, 1.75 mm max (JEDEC MS-012; APS6404L data sheet: SOP-8L(150))
T41_BOT = [(f'psram{i}', p['x'], p['y'], p['l'], p['w'], PSRAM_H) for i, p in enumerate(T41['psram'])]
USB_FACE = T41['usb']['x'] - T41['usb']['over']          # -31.08: the receptacle's mouth, in the Teensy frame
SD_END = T41['sd']['x1']                                 # +30.90: the socket stands 0.42 past the PCB's far end

USB_INSET = 0.5        # receptacle mouth this far inside the body's outer face (micro-USB plugs reach ~1 mm)
BRIDGE = 2.0           # least main-board width left of the Teensy (joins the strip above it to the board below: power, a few signals)
CLR = 0.4              # Teensy (and its socket) to the main board's cut-out edge
PAD_ROW = 1.6          # between the top key row's switch lands and the cut-out edge: one row of wire pads
PANEL_CLR = 0.3        # the micro-USB body beside the panel's edge
AIR_UNDER, AIR_OVER = 0.15, 0.3   # under the PSRAM; between the tallest Teensy part under the panel and the panel's back
WIRE_D = 0.5           # insulated 30 AWG

OLD_W = L.BODY_W
PANEL_W = L.PANEL['w']

# WIDTH: (1) the micro-USB (3.07 tall) must lie outside the panel's footprint or the panel would have to rise over it;
#        (2) the Teensy, its socket overhang, the cut-out clearance and a bridge of main board must fit between the walls.
W_USB = 2 * (PANEL_W / 2 + PANEL_CLR + T41['usb']['d'] + USB_INSET)
W_FIT = L.WALL + 0.2 + BRIDGE + CLR + (SD_END - USB_FACE) + USB_INSET
W_MIN = max(W_USB, W_FIT)
W = math.ceil(W_MIN * 2 - 1e-9) / 2                     # rounded up to 0.5 mm
DX = (W - OLD_W) / 2                                    # the panel, cell, keys and middle parts stay centred


def part_dx(p):
    """left-wall parts (jack, card slot) stay on the left wall, right-wall parts (radio corner, battery plug) on the right"""
    if p['x0'] < 3.0:
        return 0.0
    if p['x1'] > OLD_W - 4.0:
        return 2 * DX
    return DX


# Teensy placement: turned 180 degrees (USB toward +x), its frame's origin at (TCX, TCY)
TCX = W - USB_INSET + USB_FACE                          # body x = TCX - teensy x
PLACEMENT = json.load(open(os.path.join(ROOT, 'hardware', 'handheld', 'placement.json')))
KEY_TOP = max(p['y1'] for p in PLACEMENT if p['ref'].startswith('SW') and p['value'] in ('Q', 'P', 'T'))   # top key row's lands
CUT_Y0 = KEY_TOP + PAD_ROW                              # cut-out edges (main board)
TY0 = CUT_Y0 + CLR
TCY = TY0 + T41['W'] / 2                                # body y = TCY - teensy y
TY1 = TCY + T41['W'] / 2
CUT_Y1 = TY1 + CLR
TX0 = TCX - SD_END                                      # leftmost point of the Teensy (its socket)
CUT_X0 = TX0 - CLR


def t2b(x, y):
    return TCX - x, TCY - y


def rect(name, cx, cy, l, w):
    (ax, ay), (bx, by) = t2b(cx - l / 2, cy - w / 2), t2b(cx + l / 2, cy + w / 2)
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


# THICKNESS: the Teensy sits on the back shell (PSRAM underneath), the panel goes over its tallest top part that lies
# under the panel (the micro-USB does not, by the width rule).  The cell zone is not the limit any more.
Z_T41 = L.BACK + PSRAM_H + AIR_UNDER
Z_T41_TOP = Z_T41 + T41['T']
PANEL_RECT = (L.PANEL_X0 + DX, L.PANEL_Y0, L.PANEL_X0 + DX + PANEL_W, L.PANEL_Y1)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


UNDER_PANEL = [(n, h) for (n, cx, cy, l, w, h) in T41_TOP if overlaps(rect(n, cx, cy, l, w), PANEL_RECT)]
TALL_NAME, TALL_H = max(UNDER_PANEL, key=lambda t: t[1])
Z_PANEL = max(L.Z_PANEL, Z_T41_TOP + TALL_H + AIR_OVER)
assert 'usb' not in [n for n, _h in UNDER_PANEL]

# patch the shared layout module so the portrait model's own functions (keys, key sheet, front plate) build the variant
OLD = dict(Z_PANEL=L.Z_PANEL, Z_TOP=L.Z_TOP, KEY_X0=L.KEY_X0, PANEL_X0=L.PANEL_X0)
L.BODY_W = W
for k in ('KEY_X0', 'PANEL_X0', 'AA_X0', 'CELL_X0', 'SPK_X0', 'USB_X', 'USB_PAIR_X'):
    setattr(L, k, getattr(L, k) + DX)
L.BOARD = dict(L.BOARD, x1=W - L.WALL - 0.2)
L.Z_PANEL = Z_PANEL
L.Z_TOP = Z_PANEL + L.PANEL_T
L.Z_DECK = L.Z_TOP - L.DECK
L.Z_SHEET = L.Z_DECK - 0.05 - L.SHEET
import handheld_portrait as P  # noqa: E402  (reads the patched layout at import)
from handheld import box, cyl_x, cyl_z, collisions  # noqa: E402

# main-board parts: moved with their zone, or left out (in the cut-out, or done by the Teensy / its USB)
DROP_ALWAYS = {'U1', 'U2', 'U3', 'U4', 'Y1', 'Y2', 'J3', 'SW61', 'SW62', 'J1'}   # RT1062, flash, 2 PSRAM, crystals, SWD, RESET, RECOVERY, USB-C
CUT = (CUT_X0, CUT_Y0, W, CUT_Y1)
POWER_KEY_Y = CUT_Y1 + 1.0                              # the power key moves above the Teensy (its old place is the USB end)
MOVED, DROPPED = {}, []
for p in P.PLACEMENT:                                   # P's own copy: P.PART, the switches and the front plate's holes use it
    dx, dy = part_dx(p), 0.0
    if p['ref'] == 'SW60':
        dy = POWER_KEY_Y - p['y0']
    b = (p['x0'] + dx, p['y0'] + dy, p['x1'] + dx, p['y1'] + dy)
    if p['ref'] in DROP_ALWAYS or overlaps(b, CUT):
        DROPPED.append(p['ref'])
        continue
    MOVED[p['ref']] = (dx, dy)
    p['x0'], p['y0'], p['x1'], p['y1'] = b
KEPT = [p for p in P.PLACEMENT if p['ref'] in MOVED]


def pins():
    """Teensy edge pins (PJRC's pinout card, top view, USB at the left), as (label, body x, body y, side)"""
    row_a = ['GND'] + [str(i) for i in range(13)] + ['3V3'] + [str(i) for i in range(24, 33)]
    row_b = ['VIN', 'GND', '3V3'] + [str(i) for i in range(23, 12, -1)] + ['GND'] + [str(i) for i in range(41, 32, -1)]
    out = []
    for (x, y) in DK.teensy_pins():
        i = round(x / DK.P + (T41['pins'] - 1) / 2)
        lab = (row_a if y < 0 else row_b)[i]
        bx, by = t2b(x, y)
        out.append((lab, bx, by, 'low' if by < TCY else 'high'))
    return out


def wires():
    """one wire per edge pin, from the pin's hole over the gap to a pad on the main board (a row each side)"""
    out = []
    for lab, x, y, side in pins():
        pad_y = CUT_Y0 - PAD_ROW / 2 if side == 'low' else CUT_Y1 + 0.9
        out.append(dict(pin=lab, x=x, y0=y, y1=pad_y, z0=Z_T41_TOP, z1=L.Z_PCB_TOP))
    return out


def board():
    b = L.BOARD
    x0, y0, x1, y1, r = b['x0'], b['y0'], b['x1'], b['y1'], b['r']
    s = box(x0, y0, L.Z_PCB, x1, y1, L.Z_PCB + L.PCB_T, r).union(box(x0, y0 + r, L.Z_PCB, x1, y1, L.Z_PCB + L.PCB_T))
    s = s.cut(box(CUT_X0, CUT_Y0, L.Z_PCB - 1, x1 + 1, CUT_Y1, L.Z_PCB + 2, 0.5))
    jw, jd = L.JACK_NOTCH
    s = s.cut(box(x0 - 1, L.JACK_Y - jw / 2, L.Z_PCB - 1, x0 + jd, L.JACK_Y + jw / 2, L.Z_PCB + 2))
    return s


def parts_on_board(side):
    out = None
    for p in KEPT:
        if p['side'] != side or p['ref'].startswith(('TP', 'SW')) or p['value'] in ('SWD', 'SPEAKER'):
            continue
        x0, y0, x1, y1 = p['x0'], p['y0'], p['x1'], p['y1']
        if side == 'B':
            z0, z1 = L.Z_PCB - p['h'], L.Z_PCB - 0.01
            if p['ref'] == 'J5':
                x0, y0, x1, y1, z1 = L.JACK_X + 0.05, L.JACK_Y - 3.0, L.JACK_X + 12.2, L.JACK_Y + 3.0, L.Z_PCB_TOP + P.UP['J5']
        else:
            z0, z1 = L.Z_PCB_TOP + 0.01, L.Z_PCB_TOP + p['h']
        bx = box(x0, y0, z0, x1, y1, z1)
        out = bx if out is None else out.union(bx)
    return out


def teensy():
    """PCB, top parts, PSRAM underneath (boxes; the render draws it in more detail)"""
    ax, ay, bx, by = rect('pcb', 0, 0, T41['L'], T41['W'])
    s = box(ax, ay, Z_T41, bx, by, Z_T41_TOP)
    for (n, cx, cy, l, w, h) in T41_TOP:
        r = rect(n, cx, cy, l, w)
        s = s.union(box(r[0], r[1], Z_T41_TOP, r[2], r[3], Z_T41_TOP + h))
    for (n, cx, cy, l, w, h) in T41_BOT:
        r = rect(n, cx, cy, l, w - 0.3)
        s = s.union(box(r[0], r[1], Z_T41 - h, r[2], r[3], Z_T41))
    return s


def usb_opening():
    """the plug's metal shell (6.85 x 1.8) plus clearance through the right wall, and the pocket the Teensy's end sits in"""
    zc = Z_T41_TOP + T41['usb']['h'] / 2
    s = box(W - L.WALL - 1, TCY - 4.3, zc - 2.1, W + 1, TCY + 4.3, zc + 2.1, 1.2)
    return s.union(box(W - L.WALL - 0.5, TY0 - 0.2, Z_T41 - 0.2, W - USB_INSET - T41['usb']['over'] + 0.2, TY1 + 0.2, Z_T41_TOP + 0.2))


def back_shell():
    R, WALL = L.CORNER_R, L.WALL
    s = box(0, 0, 0, W, L.BODY_H, L.Z_DECK, R)
    s = s.cut(box(WALL, WALL, L.BACK, W - WALL, L.BODY_H - WALL, L.Z_DECK + 1, R - WALL))
    s = s.cut(cyl_x(-1, WALL + 1, L.JACK_Y, L.Z_PCB - 0.1, 5.2))
    sx, sy = P.cxy('J7')
    s = s.cut(box(-1, sy - 6.2, L.Z_PCB - 1.62, WALL + 1, sy + 6.2, L.Z_PCB + 0.1, 0.4))     # microSD slot (main board's, kept)
    px, py = P.cxy('SW60')
    s = s.cut(box(W - WALL - 1, py - 2.0, L.Z_PCB - 1.6, W + 1, py + 2.0, L.Z_PCB - 0.1, 0.5))   # power key, now above the USB
    return s.cut(usb_opening())


def build():
    spk = box(L.SPK_X0, L.SPK_Y0, L.Z_PCB_TOP + 0.01, L.SPK_X0 + L.SPEAKER['w'], L.SPK_Y0 + L.SPEAKER['h'], L.Z_PCB_TOP + 0.01 + L.SPEAKER['t'], 1.0)
    py = P.cxy('SW60')[1]
    return dict(back_shell=back_shell(), front_plate=P.front_plate(), board=board(), parts_bottom=parts_on_board('B'),
                parts_top=parts_on_board('F'), switches=P.switches(), membrane=P.sheet(), keycaps=P.keycaps(), speaker=spk,
                cell=box(L.CELL_X0, L.CELL_Y0, L.Z_CELL, L.CELL_X0 + L.CELL['w'], L.CELL_Y1, L.Z_CELL + L.CELL_T, 1.5),
                panel=box(L.PANEL_X0, L.PANEL_Y0, L.Z_PANEL, L.PANEL_X0 + PANEL_W, L.PANEL_Y1, L.Z_TOP - 0.7, 0.3),
                lens=box(L.PANEL_X0, L.PANEL_Y0, L.Z_TOP - 0.7, L.PANEL_X0 + PANEL_W, L.PANEL_Y1, L.Z_TOP, 0.6),
                power_button=box(W - L.WALL - 0.25, py - 1.8, L.Z_PCB - 1.5, W + 0.3, py + 1.8, L.Z_PCB - 0.2, 0.4),
                teensy=teensy())


def numbers():
    return dict(
        width=dict(chosen=W, minimum=round(W_MIN, 2), usb_beside_panel=round(W_USB, 2), teensy_and_bridge=round(W_FIT, 2),
                   bridge=round(CUT_X0 - L.BOARD['x0'], 2), today=OLD_W),
        thickness=dict(chosen=round(L.Z_TOP, 2), today=OLD['Z_TOP'], panel_back=round(Z_PANEL, 2), teensy_pcb=[round(Z_T41, 2), round(Z_T41_TOP, 2)],
                       tallest_under_panel=[TALL_NAME, TALL_H], under_panel=UNDER_PANEL,
                       spare_over_cell=round(Z_PANEL - (L.BACK + L.CELL_T + L.CELL_SWELL + L.PANEL_GAP), 2)),
        length=L.BODY_H, cell=dict(w=L.CELL['w'], h=L.CELL['h'], t=L.CELL_T, mAh=1200),
        teensy=dict(cx=round(TCX, 3), cy=round(TCY, 3), z=round(Z_T41, 3), turned=180, x0=round(TX0, 2), y0=round(TY0, 2), y1=round(TY1, 2),
                    usb_face=round(W - USB_INSET, 2)),
        cutout=[round(v, 2) for v in (CUT_X0, CUT_Y0, W - L.WALL - 0.2, CUT_Y1)], upper_strip=round(L.BOARD['y1'] - CUT_Y1, 2),
        dropped=sorted(DROPPED), power_key_y=round(P.cxy('SW60')[1], 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'handheld_teensy'))
    out = ap.parse_args().out
    os.makedirs(os.path.join(out, 'scene'), exist_ok=True)
    d = build()
    bad = collisions(d)
    print('collisions:', bad or 'none')
    for n, p in d.items():
        cq.exporters.export(p, os.path.join(out, 'scene', f'{n}.stl'), tolerance=0.03, angularTolerance=0.15)
    caps = [dict(name=k['name'], sym=k['sym'], x=(x0 + x1) / 2, y=(y0 + y1) / 2, w=x1 - x0, h=y1 - y0) for (k, x0, y0, x1, y1) in P.caps_layout()]
    num = numbers()
    json.dump(dict(body=[W, L.BODY_H, L.Z_TOP],
                   z=dict(back=L.BACK, panel=L.Z_PANEL, pcb=L.Z_PCB, pcb_top=L.Z_PCB_TOP, sheet=L.Z_SHEET, deck=L.Z_DECK, top=L.Z_TOP),
                   screen=[L.AA_X0, L.AA_Y0, L.Z_TOP, L.AA['w'], L.AA['h']], keys=caps, pcb_origin=[L.PCB_X0, L.PCB_Y0], portrait=True,
                   part_offsets=MOVED, wires=wires(), switches=[xy for k in L.keys() for xy in k['switches']], numbers=num, collisions=bad), open(os.path.join(out, 'stack.json'), 'w'), indent=1)
    print(json.dumps(num, indent=1))
    assert not bad


if __name__ == '__main__':
    main()
