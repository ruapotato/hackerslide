"""Hamnix handheld main board: outline, placement, BGA fan-out, critical nets, planes; optional routing.

  python3 handheld_pcb.py ../handheld [--route]      (after handheld_design.py has written netlist.json)

Board (portrait, version 2 of decision 0011): 6 layers (David, 2026-12-02: "If we have to do six layers so be it"):
F.Cu key switches + signal / In1.Cu GND / In2.Cu signal / In3.Cu +3V3 with a VDD_SOC island, also signal / In4.Cu GND /
B.Cu every other part + signal.  Every signal layer lies next to a ground plane.  (The landscape layout stays 4 layers:
F.Cu signal + key switches / In1.Cu GND / In2.Cu +3V3 with a VDD_SOC island / B.Cu parts and signal.)  The board lies under the keyboard (handheld_layout.BOARD): key switches on the top (F) side, every other part on
the bottom (B) side, facing the back shell (6.6 mm of room there).  Rules: JLCPCB standard 4-layer, 0.1 mm track/space,
vias 0.45 mm on a 0.25 mm drill, no via in pad.

Also writes hardware/handheld/placement.json (every part's position, side, size and height) for the body model.
"""
import json
import math
import os
import sys

import pcbnew

import handheld_layout as HL_LANDSCAPE
import handheld_portrait_layout as HL_PORTRAIT
from pcbgen import Board, finish_routing, save_scripted, set_project_rules

VARIANT = os.environ.get('HH_VARIANT', 'portrait')       # the layout the build makes (see handheld_design.py)
HL = HL_PORTRAIT if VARIANT == 'portrait' else HL_LANDSCAPE
MM = pcbnew.ToMM            # internal units -> mm (pcbgen's MM goes the other way)
HERE = os.path.dirname(os.path.abspath(__file__))
NLAYERS = 4 if VARIANT == 'landscape' else 6
# vias: landscape 0.45/0.25; portrait (6 layers) 0.30/0.15, JLCPCB's multilayer minimum hole with the preferred 0.15 mm
# larger pad: between two BGA dog-bone vias (0.8 mm apart) a 0.1 mm track then keeps 0.15 mm (with 0.40 vias: 0.10 mm,
# which shut the channels under the BGA to every pass but the last)
VIA_D, VIA_DRILL = (0.45, 0.25) if VARIANT == 'landscape' else (0.30, 0.15)
VR = max(VIA_D / 2 + 0.11, VIA_DRILL / 2 + 0.21)      # a via's clearance reach: its pad, or its hole + the hole rule
RULES = {'min_clearance': 0.1, 'min_track_width': 0.1, 'min_via_diameter': VIA_D, 'min_through_hole_diameter': VIA_DRILL,
         'min_copper_edge_clearance': 0.25, 'min_hole_clearance': 0.2, 'min_hole_to_hole': 0.25, 'min_via_annular_width': 0.1 if VARIANT == 'landscape' else 0.075}
CLASSES = [{'name': 'Default', 'clearance': 0.1, 'track_width': 0.1, 'via_diameter': VIA_D, 'via_drill': VIA_DRILL},
           {'name': 'Power', 'clearance': 0.1, 'track_width': 0.4, 'via_diameter': 0.6, 'via_drill': 0.3},
           {'name': 'HV', 'clearance': 0.15, 'track_width': 0.3, 'via_diameter': 0.6, 'via_drill': 0.3},
           {'name': 'USB', 'clearance': 0.1, 'track_width': 0.13, 'via_diameter': VIA_D, 'via_drill': VIA_DRILL,
            'diff_pair_width': 0.13, 'diff_pair_gap': 0.15}]
# USB pair 0.13 / 0.15 mm on F.Cu over the In1 ground plane: 90.9 ohm (impedance.py) for 0.0994 mm 3313 prepreg, er 4.1
# between L1 and L2: JLCPCB's 3313 outer prepreg, as in its 4-layer 0.8 mm stack-up and its 6-layer JLC06161H-3313
# (see docs/handheld/stack.md for the 6-layer thickness question; confirm the stack name at order time)
PATTERNS = [('VBUS', 'Power'), ('VSYS', 'Power'), ('VBAT', 'Power'), ('BB_L?', 'Power'), ('DCDC_LP', 'Power'),
            ('BL_SW', 'HV'), ('LED_A', 'HV'), ('USB_D?', 'USB')]
GND_PINS = ('GND',)
FINE_BAND = float(os.environ.get('HH_FINE_BAND', '0.5'))   # portrait: mm kept free of passives round QFN/DFN parts
TP_SIDE = os.environ.get('HH_TP_SIDE', 'B')     # portrait: the side of the 44 bare test pads
# cap-only supply balls on the BGA's top edge that take a via (to their capacitors through an inner layer) instead of an
# escape stub, which keeps the edge above the crystal balls free for the crystal tracks (portrait)
VIA_BALLS = ('NVCC_PLL', 'VDD_HIGH_CAP') if VARIANT == 'portrait' else ()


def P(x, y):
    return HL.pcb(x, y)


# ---- explicit positions: (layout x, y, rotation, side); everything else is packed near an anchor.  NOTE: KiCad mirrors a
# bottom-side footprint in Y (seen from the top), so for B parts the rotation is the one that gives the stated direction
# after that mirror.  VDD_SOC capacitors sit in a column left of the BGA (VDD_SOC_COL, relative to it).
if VARIANT == 'landscape':
    # ---- explicit positions: (layout x, y, rotation, side).  NOTE: KiCad mirrors a bottom-side footprint in Y (seen from the
    # top), so for B parts the rotation below is the one that gives the stated direction after that mirror
    # ---- explicit positions: (layout x, y, rotation, side); everything else is packed near an anchor -------------------
    BGA = (46.0, 27.0)
    PLACE = {
        'U1': (*BGA, 0, 'B'),
        'J1': (HL.USB_X, 1.7 + 6.43, 180, 'B'),           # USB-C: datum line 6.43 mm in from the bottom edge
        'J5': (HL.JACK_X, HL.JACK_Y, 270, 'B'),                  # jack in a notch at the left edge, plug from the left
        'J7': (8.0, 31.5, 90, 'B'),                # microSD at the left edge, card from the left
        'U16': (82.0, 13.5, 0, 'B'),              # ESP32-C6: antenna at the bottom edge, bottom-right corner
        'J4': (70.0, 41.8, 0, 'B'),               # panel FPC, opening toward the top edge (the panel)
        'J2': (24.0, 42.0, 0, 'B'),               # cell plug at the top edge
        'J6': (86.0, 43.0, 0, 'B'),                 # speaker wire pads at the top-right corner
        'SW60': (88.0, 31.0, 270, 'B'),              # power key on the right edge
        'SW61': (20.0, 6.0, 0, 'B'), 'SW62': (25.0, 6.0, 0, 'B'),     # pin-hole keys (back shell)
        'J3': (31.0, 5.4, 90, 'B'),                 # Tag-Connect, bottom margin
        'MK1': (36.8, 4.6, 0, 'B'),                 # microphone, port hole to the front
        'D2': (53.5, 4.5, 0, 'F'), 'D3': (56.5, 4.5, 0, 'F'),        # LEDs on the top side, seen through the deck
        'U2': (32.5, 30.5, 90, 'B'),                # NOR flash, near SD_B1 (top-left of the BGA)
        'U3': (34.5, 21.5, 90, 'B'), 'U4': (34.5, 17.0, 90, 'B'),    # PSRAM, near EMC_22-29 (bottom-left of the BGA)
        'Y1': (55.0, 35.0, 0, 'B'), 'Y2': (50.5, 36.2, 0, 'B'),     # crystals at the BGA's top edge (row P)
        'L1': (37.8, 35.2, 0, 'B'),                 # core converter inductor at the DCDC corner
        'U8': (8.0, 41.5, 0, 'B'), 'U10': (14.0, 41.5, 0, 'B'), 'L2': (17.6, 41.5, 90, 'B'),   # charger, 3.3 V converter
        'U11': (29.5, 40.0, 0, 'B'), 'U9': (29.5, 43.0, 0, 'B'),    # SNVS LDO, fuel gauge
        'U7': (46.0, 11.6, 0, 'B'), 'D4': (55.0, 12.0, 90, 'B'),    # USB ESD, VBUS TVS
        'U5': (55.0, 31.0, 0, 'B'),                 # POR supervisor
        'U12': (59.5, 37.0, 0, 'B'), 'L3': (63.5, 36.5, 0, 'B'), 'D5': (59.5, 34.6, 0, 'B'),    # backlight boost
        'U13': (17.5, 14.5, 0, 'B'), 'U14': (12.5, 21.5, 0, 'B'), 'U15': (19.0, 21.5, 90, 'B'),  # amp, codec, codec LDO
        'U17': (70.5, 18.0, 90, 'B'),               # ESP load switch
        'U19': (18.5, 35.5, 90, 'B'),               # card supply switch
        'U20': (16.0, 29.0, 90, 'B'), 'U21': (19.5, 29.0, 90, 'B'),
    }
    # packed parts: ref prefix rules -> anchor (layout); parts are sorted to their anchor by the nets they share
    ANCHORS = {'U1': BGA, 'U2': (32.5, 30.5), 'U3': (34.5, 21.5), 'U4': (34.5, 17.0), 'Y1': (55.0, 35.0), 'Y2': (50.5, 36.2),
               'J1': (46.0, 10.0), 'U8': (8.0, 41.5), 'U10': (14.0, 41.5), 'U11': (29.5, 40.0), 'U9': (29.5, 43.0), 'U5': (55.0, 31.0),
               'U12': (59.5, 37.0), 'U13': (17.5, 14.5), 'U14': (12.5, 21.5), 'U15': (19.0, 21.5), 'U16': (72.0, 12.0),
               'U17': (70.5, 18.0), 'U19': (18.5, 35.5), 'J7': (16.0, 32.0), 'J4': (70.0, 40.0), 'J5': (8.0, 8.0), 'D2': (53.5, 4.5),
               'MK1': (36.8, 7.0)}
    HEIGHT = {   # mm above the board face, from data sheets (for the body model); default 0.6
        'U1': 1.52, 'U2': 0.8, 'U3': 0.55, 'U4': 0.55, 'J1': 1.76, 'J5': 2.15, 'J7': 1.42, 'U16': 2.4, 'J4': 1.0, 'J2': 2.9,
        'SW60': 1.35, 'L1': 1.2, 'L2': 1.2, 'L3': 3.0, 'Y1': 0.8, 'Y2': 0.9, 'U8': 1.0, 'U10': 1.0, 'U11': 1.45, 'U15': 1.45,
        'U5': 1.45, 'U17': 1.45, 'U19': 1.45, 'U12': 1.1, 'U13': 0.8, 'U14': 0.9, 'MK1': 0.98, 'D4': 1.1, 'D5': 1.1}
    ESP_KEEPOUT = None                          # the footprint's own keep-out (21.6 mm each side) applies
else:
    BGA = (31.0, 47.5)                              # room to escape on all four sides
    PLACE = {
        'U1': (*BGA, 0, 'B'),
        'J1': (HL.USB_X, 1.7 + 6.43, 180, 'B'),         # USB-C at the bottom edge, on key column 3
        'J5': (HL.JACK_X, HL.JACK_Y, 270, 'B'),         # jack in a notch at the left edge
        'J7': (8.0, 22.0, 90, 'B'),                     # microSD at the left edge, beside the keys
        'U16': (52.8, 13.6, 0, 'B'),                    # ESP32-C6: antenna at the bottom edge, bottom-right corner
        'J4': (41.5, HL.BOARD['y1'] - 3.2, 0, 'B'),                     # panel FPC at the top edge (the tail wraps round it: provisional)
        'J2': (57.6, HL.BOARD['y1'] - 3.2, 0, 'B'),                     # cell plug at the top edge, under the cell's lower end
        'J6': (31.0, 13.7, 0, 'F'),                     # speaker wire pads, top side, just above the speaker
        'SW60': (59.0, 40.5, 270, 'B'),                 # power key on the right edge
        'SW61': (6.5, 50.0, 0, 'B'), 'SW62': (6.5, 56.0, 0, 'B'),
        'J3': (5.0, 39.6, 90, 'B'),                     # Tag-Connect, below the panel's lower end
        'MK1': (31.5, 3.8, 0, 'B'),
        'D2': (28.2, 10.8, 0, 'F'), 'D3': (31.4, 10.8, 0, 'F'),
        # PSRAMs below the core-capacitor column (beside it they were walled off from their balls by the column and
        # the In3 VDD_SOC island); their balls are at the BGA's bottom-left corner
        'U2': (24.0, 61.2, 0, 'B'), 'U3': (15.8, 39.3, 90, 'B'), 'U4': (19.6, 39.3, 90, 'B'),
        # crystals straight above their balls (XTALI/XTALO P11/N11, RTC_XTALI/O N9/P9 at the BGA's top edge), just
        # outside the escape stubs: tracks of 2-3 mm, laid by crystals() and guarded (ground on every layer round them)
        'Y1': (35.3, 56.75, 0, 'B'), 'Y2': (30.9, 56.2, 0, 'B'),
        # their load capacitors (and the 24 MHz bias resistor) against the crystal pads, joined by crystals()
        'C80': (34.2, 59.75, 90, 'B'), 'R80': (33.1, 59.75, 90, 'B'), 'C81': (38.5, 55.9, 0, 'B'),
        'C82': (32.15, 58.5, 90, 'B'), 'C83': (29.65, 58.5, 90, 'B'),
        'L1': (BGA[0] - 9.0, BGA[1] + 4.6, 270, 'B'),
        # power section under the right-hand keys (beside the radio), clear of the BGA's escape area
        'U8': (53.5, 56.0, 0, 'B'), 'U10': (47.5, 56.0, 0, 'B'), 'L2': (47.5, 59.4, 0, 'B'),
        'U11': (57.6, 50.0, 90, 'B'), 'U9': (53.0, 51.5, 0, 'B'),
        'U7': (HL.USB_X, 15.2, 0, 'B'), 'D4': (26.6, 15.4, 90, 'B'),        # USB ESD and VBUS TVS: key zone above J1
        'U5': (45.0, 47.0, 0, 'B'),
        'U12': (46.5, 42.5, 0, 'B'), 'L3': (51.0, 43.5, 0, 'B'), 'D5': (46.5, 39.6, 0, 'B'),
        'U13': (30.5, 20.5, 0, 'B'), 'U14': (30.5, 27.0, 0, 'B'), 'U15': (36.0, 27.0, 90, 'B'),   # audio: centre, under the keys
        'U17': (45.0, 21.0, 90, 'B'),
        'U19': (20.2, 27.6, 90, 'B'), 'U20': (16.6, 24.0, 90, 'B'), 'U21': (16.6, 27.6, 90, 'B'),
    }
    ANCHORS = {'U1': BGA, 'U2': (24.0, 61.2), 'U3': (15.8, 39.3), 'U4': (19.6, 39.3), 'Y1': (35.3, 59.3), 'Y2': (30.9, 58.4),
               'J1': (HL.USB_X, 15.2), 'U8': (53.5, 56.0), 'U10': (47.5, 56.0), 'U11': (57.6, 50.0), 'U9': (53.0, 51.5),
               'U5': (45.0, 47.0), 'U12': (46.5, 42.5), 'U13': (30.5, 20.5), 'U14': (30.5, 27.0), 'U15': (36.0, 27.0),
               'U16': (44.0, 14.0), 'U17': (45.0, 21.0), 'U19': (20.2, 27.6), 'J7': (16.0, 24.0), 'J4': (41.5, 58.0),
               'J5': (16.0, 10.0), 'D2': (29.8, 12.5), 'MK1': (31.5, 6.5)}
    HEIGHT = {'U1': 1.52, 'U2': 0.8, 'U3': 0.55, 'U4': 0.55, 'J1': 1.76, 'J5': 2.15, 'J7': 1.42, 'U16': 2.4, 'J4': 1.0, 'J2': 2.2,
              'SW60': 1.35, 'L1': 1.2, 'L2': 1.2, 'L3': 1.5, 'Y1': 0.8, 'Y2': 0.9, 'U8': 1.0, 'U10': 1.0, 'U11': 1.45, 'U15': 1.45,
              'U5': 1.45, 'U17': 1.45, 'U19': 1.45, 'U12': 1.1, 'U13': 0.8, 'U14': 0.9, 'MK1': 0.98, 'D4': 1.1, 'D5': 1.1}
    # the radio's antenna: no copper on any layer under it (instead of the footprint's 43 x 20 mm area, most of which
    # would cover the keys); the module's PCB antenna ends at the board edge
    ESP_KEEPOUT = (PLACE['U16'][0] - 7.0, 1.4, 61.6, PLACE['U16'][1] - 5.6)
# VDD_SOC (core) capacitors in a column just left of the BGA, from L1 down: the In2 VDD_SOC island reaches them
VDD_SOC_CAPS = ['C305', 'C306', 'C307', 'C308', 'C309', 'C310', 'C311', 'C312']
SOC_TOP = 5.6 if VARIANT == 'landscape' else 2.6          # first capacitor's height above the BGA centre
for _i, _r in enumerate(VDD_SOC_CAPS):
    PLACE[_r] = (BGA[0] - (8.1 if VARIANT == 'landscape' else 8.6), BGA[1] + SOC_TOP - 1.25 * _i, 0, 'B')


def outline(B):
    """Board edge (handheld_layout.board_outline): rounded rectangle, USB-C cut-out, jack notch."""
    b = HL.BOARD
    x0, y0, x1, y1 = b['x0'], b['y0'], b['x1'], b['y1']
    pts = HL.board_outline()
    for a, c in zip(pts, pts[1:] + pts[:1]):
        B.line(P(*a), P(*c), pcbnew.Edge_Cuts, 0.05)
    B.region = (*P(x0 + 0.3, y1 - 0.3), *P(x1 - 0.3, y0 + 0.3))
    return pts


def bga_fanout(B, ref='U1'):
    """Dog-bone fan-out of the 0.8 mm BGA.  Ring-1 signal balls escape straight out on B.Cu; ring-2 signal balls step
    to an outward diagonal point and out between two ring-1 balls (those points are reserved first); every other connected
    ball (supplies, ground, inner signals) gets a via on one of its four diagonal points, inward first, never on a reserved
    point, never within reach of a top-side switch land.  Vias carry supplies to the planes and inner signals to the top
    layer or back to the bottom outside the package."""
    fp = B.fps[ref]
    c = fp.GetPosition()
    cx, cy = MM(c.x), MM(c.y)
    balls = {}
    for p in fp.Pads():
        net = p.GetNetname()
        if not net or net.startswith('unconnected-'):
            continue
        n = p.GetNumber()
        r_, col = 'ABCDEFGHJKLMNP'.index(n[0]), int(n[1:]) - 1
        ring = min(r_, col, 13 - r_, 13 - col) + 1
        balls[n] = (MM(p.GetPosition().x), MM(p.GetPosition().y), net, ring)
    top_pads = []
    for f in B.b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(pcbnew.F_Cu) and f.GetReference() != ref:
                bb = p.GetBoundingBox()
                top_pads.append((MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()), p.GetNetname()))

    def clear_of_top(x, y, net):
        m = max(VIA_D / 2 + 0.12, VIA_DRILL / 2 + 0.22)
        return all(net == pn or x + m < a or x - m > c_ or y + m < b_ or y - m > d for (a, b_, c_, d, pn) in top_pads)
    used, reserved, stubs = {}, set(), 0
    key = lambda x, y: (round(x, 2), round(y, 2))
    sgn = lambda v: 1 if v > 0 else -1
    # outward unit direction of an edge ball (the nearer package edge)
    def outward(x, y):
        dx, dy = x - cx, y - cy
        return (sgn(dx), 0) if abs(dx) >= abs(dy) else (0, sgn(dy))
    escapes = []
    for n, (x, y, net, ring) in balls.items():
        if net in GND_PINS or ring > 2 or net in ('+3V3', 'VDD_SOC') + VIA_BALLS:
            continue
        ox, oy = outward(x, y)
        if ring == 1:
            escapes.append((net, [(x, y), (x + ox * 1.2, y + oy * 1.2)]))
        else:
            # step to the diagonal on the side away from the centre line, then straight out
            side = sgn((y - cy) if ox else (x - cx)) or 1
            dx, dy = (ox * 0.4, side * 0.4) if ox else (side * 0.4, oy * 0.4)
            pt = (x + dx, y + dy)
            if key(*pt) in reserved:
                dx, dy = (ox * 0.4, -side * 0.4) if ox else (-side * 0.4, oy * 0.4)
                pt = (x + dx, y + dy)
            reserved.add(key(*pt))
            escapes.append((net, [(x, y), pt, (pt[0] + ox * 2.0, pt[1] + oy * 2.0)]))
    for net, pts in escapes:
        B.track(net, pts, 0.1, pcbnew.B_Cu)
    B.escape_end = {net: pts[-1] for net, pts in escapes}

    def seg_d(px, py, a, b_):
        (ax, ay), (bx2, by2) = a, b_
        L2 = (bx2 - ax) ** 2 + (by2 - ay) ** 2
        t = max(0, min(1, ((px - ax) * (bx2 - ax) + (py - ay) * (by2 - ay)) / L2)) if L2 else 0
        return math.hypot(px - ax - t * (bx2 - ax), py - ay - t * (by2 - ay))

    def near_escape(x, y, net):
        return any(n_ != net and seg_d(x, y, a, b_) < VIA_D / 2 + 0.05 + 0.1
                   for n_, pts in escapes for a, b_ in zip(pts, pts[1:]))
    stubs = len(escapes)
    # vias, inner balls first; the USB pair's two first, on the points usb_pair() runs to (portrait: D+ down-left,
    # D- down-right, seen from the top, so that the pair enters from below in two neighbouring ball columns, uncrossed)
    nvia, failed = 0, []
    first = {'USB_DP': (-1, 1), 'USB_DM': (1, 1)} if VARIANT == 'portrait' else {}
    for n, (x, y, net, ring) in sorted(balls.items(), key=lambda kv: (kv[1][2] not in first, VARIANT == 'portrait' and kv[1][2] in GND_PINS, -kv[1][3])):
        # (portrait: signal and supply balls before ground ones, which can share a neighbour's via if no point is left)
        if ring <= 2 and net not in GND_PINS and net not in ('+3V3', 'VDD_SOC') + VIA_BALLS:
            continue
        dx, dy = sgn(cx - x) if abs(cx - x) > 0.01 else 1, sgn(cy - y) if abs(cy - y) > 0.01 else 1
        cands = [(dx, dy), (dx, -dy), (-dx, dy), (-dx, -dy)]
        if net in first:
            cands = [first[net]]
        done = False
        for (ux, uy) in cands:
            vx, vy = x + 0.4 * ux, y + 0.4 * uy
            k = key(vx, vy)
            if k in used or k in reserved or not clear_of_top(vx, vy, net) or near_escape(vx, vy, net):
                continue
            used[k] = net
            B.track(net, [(x, y), (vx, vy)], 0.15 if net in ('GND', '+3V3', 'VDD_SOC') else 0.1, pcbnew.B_Cu)
            B.via(net, vx, vy, VIA_D, VIA_DRILL)
            nvia += 1
            done = True
            break
        if not done:
            failed.append((n, x, y, net))
    # a ball with no free via point joins a neighbouring ball of the same net on B.Cu (orthogonal first, then diagonal
    # through a diagonal point that holds no other net's via)
    left = []
    for (n, x, y, net) in failed:
        nb = [(bx_, by_) for (bx_, by_, bn, _r) in balls.values() if bn == net and 0.7 < math.hypot(bx_ - x, by_ - y) < 1.2]
        nb.sort(key=lambda q: math.hypot(q[0] - x, q[1] - y))
        ok = False
        for (bx_, by_) in nb:
            mid = key((x + bx_) / 2, (y + by_) / 2)
            if math.hypot(bx_ - x, by_ - y) > 0.9 and (used.get(mid, net) != net or mid in reserved):
                continue
            B.track(net, [(x, y), (bx_, by_)], 0.15, pcbnew.B_Cu)
            ok = True
            break
        if not ok:
            left.append((n, net))
    return stubs, nvia, left


def usb_pair(B):
    """USB D+/D- hand-laid: at the receptacle the two D- lands (B7, A7) join in front of the land row and the two D+ lands
    (A6, B6) behind it (B.Cu), one via each, then a 0.13 / 0.15 mm pair on F.Cu over the ground plane, straight up between
    the key-switch lands to the bottom edge of the BGA; the last millimetres into the BGA's own vias are routed."""
    q = {n: B.pad_xy('J1', n) for n in ('A6', 'B6', 'A7', 'B7')}
    o = B.fps['J1'].GetPosition()
    oy = MM(o.y)                                 # datum line; the land row is 1.2 mm into the board from it
    yrow = q['A6'][1]
    s_ = 1 if yrow > oy else -1                  # pcb direction from the datum into the board
    W = 0.13
    yf = yrow - s_ * 0.93                        # in front of the lands, 0.32 mm clear of them
    # D-: B7 and A7 joined in front of the land row; via in front of A6
    B.track('USB_DM', [q['B7'], (q['B7'][0], yf), (q['A7'][0], yf), q['A7']], W, pcbnew.B_Cu)
    vm = (q['A6'][0], yf - s_ * 0.3)
    B.track('USB_DM', [(vm[0], yf), vm], W, pcbnew.B_Cu)
    B.via('USB_DM', *vm, VIA_D, VIA_DRILL)
    # D+: A6 and B6 joined behind the land row; via behind B6
    yb = yrow + s_ * 1.17
    B.track('USB_DP', [q['A6'], (q['A6'][0], yb), (q['B6'][0], yb), q['B6']], W, pcbnew.B_Cu)
    vp = (q['B6'][0] + 0.35 * (1 if q['A7'][0] > q['B6'][0] else -1), yb + s_ * 0.5)
    B.track('USB_DP', [(vp[0], yb), vp], W, pcbnew.B_Cu)
    B.via('USB_DP', *vp, VIA_D, VIA_DRILL)
    # pair on F.Cu, centres 0.28 apart, straight up to the bottom edge of the BGA (between the lands of key "B")
    xm = vm[0] - 0.11 * (1 if vm[0] > vp[0] else -1)
    xp = xm - 0.28 * (1 if vm[0] > vp[0] else -1)
    if VARIANT != 'portrait':
        yend = P(0, BGA[1] - 5.0)[1]
        B.track('USB_DM', [vm, (xm, vm[1]), (xm, yend)], W, pcbnew.F_Cu)
        B.track('USB_DP', [vp, (xp, vp[1] + s_ * 0.26), (xp, yend)], W, pcbnew.F_Cu)
        return
    # portrait: the pair continues on F.Cu all the way to the BGA's own D+/D- vias (bga_fanout put them on the
    # inner diagonal points of L8 and M8): a 45-degree jog to the right above the keys, then up two neighbouring
    # ball columns between the via rows (one track per channel, 0.8 mm apart for the last 8 mm), into the vias.
    # D+ gets the trombones that match it to D- (D-'s via at the receptacle sits 2.9 mm further from the BGA).
    assert xm > xp, 'D- must be the right-hand track of the pair'
    lay = lambda q: (q[0] - HL.PCB_X0, HL.PCB_Y0 - q[1])
    vdp = lay(B.via_xy('USB_DP', P(BGA[0], BGA[1] + 2.4))); vdm = lay(B.via_xy('USB_DM', P(BGA[0] + 0.8, BGA[1] + 3.2)))
    cdp, cdm = vdp[0] - 0.4, vdm[0] - 0.4                 # the ball columns the tracks run up
    xpl, xml = xp - HL.PCB_X0, xm - HL.PCB_X0
    a = HL.KEY_Y1 + 2.7                                   # the jog, between the top key row and the BGA's escape area
    ydp0 = lay((0, vp[1] + s_ * 0.26))[1]
    dp = [(xpl, ydp0), (xpl, a), (xpl + 0.4, a + 0.4), (cdp - 0.4, a + 0.4), (cdp, a + 0.8), (cdp, vdp[1] - 0.4), vdp]
    dm = [(xml, lay(vm)[1]), (xml, a - 0.28), (xml + 0.4, a + 0.12), (cdm - 0.4, a + 0.12), (cdm, a + 0.52),
          (cdm, vdm[1] - 0.4), vdm]
    plen = lambda pts: sum(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(pts, pts[1:]))
    # B.Cu from the receptacle's lands to the via (mean over the two lands of each line)
    bdp = sum(abs(yb - q[k][1]) + abs(vp[0] - q[k][0]) + abs(vp[1] - yb) for k in ('A6', 'B6')) / 2
    bdm = sum(abs(yf - q[k][1]) + abs(vm[0] - q[k][0]) + abs(vm[1] - yf) for k in ('A7', 'B7')) / 2
    fdp0 = math.hypot(xp - vp[0], s_ * 0.26)              # the first short F.Cu jog of D+ (vp -> (xp, ...))
    fdm0 = abs(xm - vm[0])
    need = (plen(dm) + fdm0 + bdm) - (plen(dp) + fdp0 + bdp)
    # trombones on D+'s vertical run just above the keys, bulging left (away from D-)
    y0, y1 = HL.KEY_Y1 + 0.5, a - 0.3
    if need > 0.02:
        step = 0.32                                       # leg to leg: 0.13 track + 0.19 gap
        nb = max(1, math.ceil(need / (2 * 1.0)))
        amp = need / (2 * nb)
        assert nb * 2 * step <= y1 - y0, f'no room for {nb} trombones ({need:.2f} mm)'
        pts = [(xpl, ydp0), (xpl, y0)]
        y = y0
        for _ in range(nb):
            pts += [(xpl - amp, y), (xpl - amp, y + step), (xpl, y + step)]
            y += 2 * step
            pts.append((xpl, y))
        dp = pts + dp[1:]
    USB_REPORT.update(dp=plen(dp) + fdp0 + bdp, dm=plen(dm) + fdm0 + bdm)
    # the ESD array (U7, under the pair on the back): each line drops through a via on its own track, straight above
    # the array, into both of its pins (I/O in and out), so the protection sits on the line with no stub to speak of
    for net, x0_, x_ in (('USB_DP', xpl, xpl - 0.25), ('USB_DM', xml, xml + 0.25)):     # via just outside the pair
        pins = [p_ for p_ in B.fps['U7'].Pads() if p_.GetNetname() == net]
        ys = sorted({round(HL.PCB_Y0 - MM(p_.GetPosition().y), 3) for p_ in pins})
        y_ = ys[0] if net == 'USB_DP' else ys[-1]
        B.via(net, *P(x_, y_), VIA_D, VIA_DRILL)
        B.track(net, [P(x0_, y_), P(x_, y_)], W, pcbnew.F_Cu)
        for p_ in pins:
            px_, py_ = MM(p_.GetPosition().x), MM(p_.GetPosition().y)
            B.track(net, [P(x_, y_), (px_, P(x_, y_)[1]), (px_, py_)], W, pcbnew.B_Cu)
    B.track('USB_DM', [vm] + [P(*q) for q in dm], W, pcbnew.F_Cu)
    B.track('USB_DP', [vp] + [P(*q) for q in dp], W, pcbnew.F_Cu)


USB_REPORT = {}
XTAL_BOX = (29.4, BGA[1] + 6.15, 37.6, BGA[1] + 11.0)      # layout: the crystals, their tracks and the edge balls' stubs


def crystals(B):
    """Both crystals' tracks, laid from the escape stubs of their balls (P11/N11, P9/N9) straight into the pads, 1-4 mm
    each; Y1 pad 4 (ground) is passed on its left.  Guard: ground pour round them on B.Cu, the In4 ground plane under
    them, and no other net's tracks on F.Cu, In2 or In3 over the area (XTAL_BOX, a rule area)."""
    W = 0.12
    lay = lambda q: (q[0] - HL.PCB_X0, HL.PCB_Y0 - q[1])
    e = {n: lay(B.escape_end[n]) for n in ('XTAL24_I', 'XTAL24_O', 'XTAL32_I', 'XTAL32_O')}
    pad = lambda r, n: lay(B.pad_xy(r, n))
    p1, p3 = pad('Y1', '1'), pad('Y1', '3')
    p4 = pad('Y1', '4')
    q1, q2 = pad('Y2', '1'), pad('Y2', '2')
    xi, xo = e['XTAL24_I'], e['XTAL24_O']
    xl = p4[0] - 0.7 - 0.3                                # left of pad 4 (1.4 wide) with room
    paths = {
        'XTAL24_I': [xi, (xl, xi[1] + (xi[0] - xl)), (xl, p1[1]), p1],
        'XTAL24_O': [xo, (p3[0] - (p3[1] - xo[1]), xo[1]), p3],
        'XTAL32_I': [e['XTAL32_I'], (e['XTAL32_I'][0], q1[1] - 0.6)],
        'XTAL32_O': [e['XTAL32_O'], (e['XTAL32_O'][0] - (q2[1] - 0.5 - e['XTAL32_O'][1]), q2[1] - 0.5), (q2[0], q2[1] - 0.5)],
    }
    caps = {'XTAL24_I': [[p1, pad('C80', '1')], [pad('C80', '1'), pad('R80', '1')]], 'XTAL24_O': [[p3, pad('C81', '1')]],
            'XTAL32_I': [[q1, pad('Y2', '1'), pad('C82', '1')]], 'XTAL32_O': [[q2, pad('C83', '1')]]}
    for net, pts in paths.items():
        B.track(net, [P(*q) for q in pts], W, pcbnew.B_Cu)
        XTAL_REPORT[net] = sum(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(pts, pts[1:]))
        for c_ in caps[net]:                           # and on to the load capacitor, straight
            B.track(net, [P(*q) for q in c_], W, pcbnew.B_Cu)
            XTAL_REPORT[net] += sum(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(c_, c_[1:]))
    x0, y0, x1, y1 = XTAL_BOX
    z = pcbnew.ZONE(B.b)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu)]
    z.SetLayerSet(ls)
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(pcbnew.FromMM(P(x, y)[0]), pcbnew.FromMM(P(x, y)[1]))
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetZoneName('crystal_guard_no_tracks')
    B.b.Add(z)


XTAL_REPORT = {}


def plane_vias(B, nets=('GND', '+3V3', 'VDD_SOC')):
    """A via beside every SMD pad of a plane net (GND to In1, +3V3 to In2), at the first of 16 spots that is clear of
    everything placed so far on either side, joined to the pad by a short track.  Leaves the router only the signals."""
    global _PADS
    _PADS = None                     # every part is placed now: read the pads again
    n, miss, placed, shared = 0, [], [], 0
    for ref, fp in B.fps.items():
        if ref == 'U1':
            continue
        side = 'B' if fp.IsFlipped() else 'F'
        layer = pcbnew.B_Cu if side == 'B' else pcbnew.F_Cu
        own = B.bbox(ref)
        seen = set()
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net not in nets or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            x, y = MM(pad.GetPosition().x), MM(pad.GetPosition().y)
            if (net, round(x, 1), round(y, 1)) in seen:
                continue
            seen.add((net, round(x, 1), round(y, 1)))
            cx, cy = MM(fp.GetPosition().x), MM(fp.GetPosition().y)
            out = math.atan2(y - cy, x - cx) if (abs(x - cx) + abs(y - cy)) > 0.05 else 0.0
            ok = False
            # share a plane via already placed within reach (fewer vias leave the router its channels)
            for (vn, vx, vy) in sorted(placed, key=lambda t: math.hypot(t[1] - x, t[2] - y)):
                if vn == net and 0.3 < math.hypot(vx - x, vy - y) < 1.3 and path_clear(B, (x, y), (vx, vy), net, side) \
                        and not forbidden((x + vx) / 2, (y + vy) / 2):
                    B.track(net, [(x, y), (vx, vy)], 0.2, layer)
                    ok = True
                    shared += 1
                    break
            for dist in (() if ok else (0.7, 1.0, 1.4)):
                for k in (0, 1, -1, 2, -2, 3, -3, 4):
                    a_ = out + k * math.pi / 4
                    vx, vy = x + dist * math.cos(a_), y + dist * math.sin(a_)
                    m = VIA_D / 2 + 0.15
                    box = (vx - m, vy - m, vx + m, vy + m)
                    rx0, ry0, rx1, ry1 = B.region
                    if vx - m < rx0 or vy - m < min(ry0, ry1) or vx + m > rx1 or vy + m > max(ry0, ry1):
                        continue
                    hit = False
                    for (sd, *o) in B.occupied:
                        if tuple(o) == tuple(own) and sd == side:
                            continue
                        if not (box[2] <= o[0] or box[0] >= o[2] or box[3] <= o[1] or box[1] >= o[3]):
                            hit = True
                            break
                    if hit or not path_clear(B, (x, y), (vx, vy), net, side) or forbidden(vx, vy) or forbidden((x + vx) / 2, (y + vy) / 2):
                        continue
                    B.track(net, [(x, y), (vx, vy)], 0.2, layer)
                    B.via(net, vx, vy, VIA_D, VIA_DRILL)
                    placed.append((net, vx, vy))
                    n += 1
                    ok = True
                    break
                if ok:
                    break
            if not ok:
                miss.append((ref, pad.GetNumber(), net))
    print(f'plane vias shared by {shared} pads')
    return n, miss


def plane_vias_wide(B, miss):
    """Second, wider search for the plane pads plane_vias() could not serve: spots out to 2.4 mm in 16 directions,
    checked against the real copper (pads of other nets, every via and track already on the board) instead of the
    parts' courtyards; an existing via of the same net within 2 mm is shared when the stub to it is clear."""
    W = 0.2
    def segs():
        out = []
        for t in B.b.GetTracks():
            a, e = t.GetStart(), t.GetEnd()
            out.append((MM(a.x), MM(a.y), MM(e.x), MM(e.y), t.GetNetname(), t.Type() == pcbnew.PCB_VIA_T,
                        MM(t.GetWidth()) if t.Type() != pcbnew.PCB_VIA_T else VIA_D, t.GetLayer()))
        return out
    def sd(px, py, x0, y0, x1, y1):
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
        t = max(0, min(1, ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / L2)) if L2 else 0
        return math.hypot(px - x0 - t * (x1 - x0), py - y0 - t * (y1 - y0))
    def seg_seg(a, b_, c, d_):
        return min(sd(*a, *c, *d_), sd(*b_, *c, *d_), sd(*c, *a, *b_), sd(*d_, *a, *b_))
    n, left = 0, []
    for (ref, num, net) in miss:
        fp = B.fps[ref]
        pad = [q for q in fp.Pads() if q.GetNumber() == num and q.GetNetname() == net][0]
        x, y = MM(pad.GetPosition().x), MM(pad.GetPosition().y)
        layer = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
        side = 'B' if fp.IsFlipped() else 'F'
        S = segs()
        vias = [(t[0], t[1], t[4]) for t in S if t[5]]
        def ok_stub(v):
            for (x0, y0, x1, y1, tn, isv, w, ly) in S:
                if tn == net:
                    continue
                if isv:
                    if sd(x0, y0, x, y, *v) < max(w / 2 + 0.11, VIA_DRILL / 2 + 0.21) + W / 2:
                        return False
                elif ly == layer and seg_seg((x, y), v, (x0, y0), (x1, y1)) < w / 2 + W / 2 + 0.11:
                    return False
            return path_clear(B, (x, y), v, net, side) or False
        done = False
        for (vx, vy, vn) in sorted(vias, key=lambda t: math.hypot(t[0] - x, t[1] - y)):
            if vn == net and math.hypot(vx - x, vy - y) < 2.0 and ok_stub((vx, vy)) and not forbidden((x + vx) / 2, (y + vy) / 2):
                B.track(net, [(x, y), (vx, vy)], W, layer)
                done = True
                break
        if not done:
            for dist in [0.6 + 0.3 * i for i in range(7)]:
                for k in range(16):
                    a_ = 2 * math.pi * k / 16
                    v = (x + dist * math.cos(a_), y + dist * math.sin(a_))
                    if forbidden(*v):
                        continue
                    clear = all(math.hypot(v[0] - (x0 + x1) / 2, v[1] - (y0 + y1) / 2) >= 0 and
                                (sd(*v, x0, y0, x1, y1) >= (VR + w / 2) or tn == net)
                                for (x0, y0, x1, y1, tn, isv, w, ly) in S)
                    if clear and ok_stub(v):
                        B.track(net, [(x, y), v], W, layer)
                        B.via(net, *v, VIA_D, VIA_DRILL)
                        done = True
                        n += 1
                        break
                if done:
                    break
        if not done:
            left.append((ref, num, net))
    return n, left


_PADS = None


def path_clear(B, a, v, net, side):
    """the stub (0.2 mm, on the pad's side) and the via (both sides) keep 0.12 mm from every pad of another net"""
    global _PADS
    if _PADS is None:
        _PADS = []
        for f in B.b.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                _PADS.append((MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()), p.GetNetname(),
                              p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu), p.GetDrillSize().x > 0))
    def d_box(px, py, b):
        dx = max(b[0] - px, 0, px - b[2]); dy = max(b[1] - py, 0, py - b[3])
        return math.hypot(dx, dy)
    for b in _PADS:
        if b[4] == net and b[4]:
            continue
        if d_box(*v, b) < max(VIA_D / 2 + 0.12, VIA_DRILL / 2 + 0.22) or (b[7] and d_box(*v, b) < VIA_D / 2 + 0.35):
            return False
        if (side == 'F' and b[5]) or (side == 'B' and b[6]) or b[7]:
            for t in [i / 12 for i in range(1, 12)]:
                if d_box(a[0] + t * (v[0] - a[0]), a[1] + t * (v[1] - a[1]), b) < 0.1 + (0.23 if b[7] else 0.13):
                    return False
    if side == 'F' and VARIANT == 'portrait':        # the crystal guard keeps other nets' tracks off the front there
        x0, y0, x1, y1 = XTAL_BOX
        for (px, py) in (a, v, ((a[0] + v[0]) / 2, (a[1] + v[1]) / 2)):
            lx, ly = px - HL.PCB_X0, HL.PCB_Y0 - py
            if x0 - 0.3 < lx < x1 + 0.3 and y0 - 0.3 < ly < y1 + 0.3:
                return False
    return True


def forbidden(vx, vy):
    """the ESP32-C6 antenna keep-out, the USB-C cut-out and the jack notch (with edge clearance)"""
    x, y = vx - HL.PCB_X0, HL.PCB_Y0 - vy
    ex, ey = PLACE['U16'][0], PLACE['U16'][1]
    if ESP_KEEPOUT is None and x > ex - 21.6 - 0.5 and y < ey - 5.6 + 0.5:   # the footprint's keep-out
        return True
    if ESP_KEEPOUT and ESP_KEEPOUT[0] - 0.5 < x < ESP_KEEPOUT[2] + 0.5 and y < ESP_KEEPOUT[3] + 0.5:
        return True
    if abs(x - PLACE['J1'][0]) < 4.6 + 0.6 and y < 1.7 + 5.9 + 0.6:
        return True
    if x < 1.7 + HL.JACK_NOTCH[1] + 0.6 and abs(y - PLACE['J5'][1]) < 3.8 + 0.6:
        return True
    return False


def pad_clear(fp, vx, vy, net, m):
    """the via spot keeps clear of the part's own pads of other nets"""
    for p in fp.Pads():
        if p.GetNetname() == net:
            continue
        bb = p.GetBoundingBox()
        if not (vx + m <= MM(bb.GetLeft()) or vx - m >= MM(bb.GetRight()) or vy + m <= MM(bb.GetTop()) or vy - m >= MM(bb.GetBottom())):
            return False
    return True


def antenna_keepout(B):
    """replace the ESP32-C6 footprint's keep-out zone with one under the module's antenna end only, on every copper layer"""
    fp = B.fps['U16']
    for z in list(fp.Zones()):
        fp.Remove(z)
    x0, y0, x1, y1 = ESP_KEEPOUT
    z = pcbnew.ZONE(B.b)
    z.SetIsRuleArea(True)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(pcbnew.FromMM(P(x, y)[0]), pcbnew.FromMM(P(x, y)[1]))
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetZoneName('esp_antenna_no_copper')
    B.b.Add(z)


def key_matrix(B, sw_xy):
    """Scripted part of the key matrix (portrait).  Each physical key column KCn is one vertical F.Cu track 2.45 mm left of
    its switches' centres, every switch's land 1 joined to it; the column ends above the key field, where the router takes
    it on to the RT1062.  Each switch's land 2 (its node) drops through a via just inside the switch, where its diode (on
    the bottom side) is packed.  Rows (4 nets on the bottom side) and the diodes' links are left to the router.  Returns
    {node net: via position}."""
    W = 0.15
    cols = {}
    nodes = {}
    for ref, (x, y) in sw_xy.items():
        p1 = B.pad_xy(ref, '1')
        p2 = B.pad_xy(ref, '2')
        kc = [p.GetNetname() for p in B.fps[ref].Pads() if p.GetNumber() == '1'][0]
        node = [p.GetNetname() for p in B.fps[ref].Pads() if p.GetNumber() == '2'][0]
        X, Y = P(x, y)
        cols.setdefault(kc, []).append((X, Y, p1))
        for v in ((p2[0], Y + 0.45), (p2[0], Y - 0.25), (X + 0.5, Y + 0.45), (p2[0] + 0.9, Y + 0.45), (X, Y + 0.45)):
            if path_clear(B, p2, v, node, 'F') and not forbidden(*v):
                B.track(node, [p2, (v[0], p2[1]), v] if v[0] != p2[0] else [p2, v], W, pcbnew.F_Cu)
                B.via(node, *v, VIA_D, VIA_DRILL)
                nodes.setdefault(node, v)
                break
        else:
            nodes.setdefault(node, (X, Y))         # no room under this key: the router brings the node down
    top = P(0, HL.KEY_Y1 + 1.3)[1]
    for kc, sws in cols.items():
        # the line of the column whose first (top-row) switch decides x; switches of other columns on the same net
        # (the second Space switch) are joined along the gap above their row
        sws.sort(key=lambda t: t[1])
        X0 = sws[0][0] - 2.45
        low = max(t[1] for t in sws if abs(t[0] - sws[0][0]) < 0.5)
        B.track(kc, [(X0, top), (X0, low - 1.375)], W, pcbnew.F_Cu)
        for (X, Y, p1) in sws:
            if abs(X - sws[0][0]) < 0.5:            # the second Space switch (another column) is left to the router
                B.track(kc, [p1, (X0, p1[1])], W, pcbnew.F_Cu)
    return nodes


def build(bdir, do_route=False):
    B = Board(os.path.join(bdir, 'netlist.json'), layers=NLAYERS, thickness=HL.PCB_T)
    B.margin = float(os.environ.get('HH_MARGIN', '0.25'))   # room between packed parts for the router's tracks
    pts = outline(B)
    # ---- top side: key switches
    L = HL
    n = 0
    sw_xy = {}
    for k in L.keys():
        for (x, y) in k['switches']:
            n += 1
            B.place(f'SW{n}', *P(x, y), 0, 'F')
            sw_xy[f'SW{n}'] = (x, y)
    # ---- explicit bottom/top parts
    for ref, (x, y, rot, side) in PLACE.items():
        B.place(ref, *P(x, y), rot, side)
    # USB-C cut-out and jack notch are in the outline; keep them free for packing
    keep = [(*P(40.8, 9.0)[:1], 0, 0, 0)]
    if ESP_KEEPOUT:
        antenna_keepout(B)
    if VARIANT == 'portrait' and os.environ.get('HH_IN2_KEEP', '0') == '1':      # tried 2026-12-01: costs too many routes
        z = pcbnew.ZONE(B.b)
        z.SetIsRuleArea(True)
        z.SetLayer(pcbnew.In2_Cu)
        ol = z.Outline(); ol.NewOutline()
        for (x, y) in ((HL.BOARD['x0'], HL.KEY_Y1 + 0.3), (HL.BOARD['x1'], HL.KEY_Y1 + 0.3), (HL.BOARD['x1'], HL.BOARD['y1']), (HL.BOARD['x0'], HL.BOARD['y1'])):
            ol.Append(pcbnew.FromMM(P(x, y)[0]), pcbnew.FromMM(P(x, y)[1]))
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetZoneName('in2_plane_kept_whole')
        B.b.Add(z)
    # ---- BGA fan-out before the passives, so they keep clear of its vias
    stubs, nvia, failed = bga_fanout(B)
    usb_pair(B)
    if VARIANT == 'portrait':
        crystals(B)
    node_via = key_matrix(B, sw_xy) if VARIANT == 'portrait' else {}
    def pack_key_diodes():
        # key diodes, each as close as the parts under the keys allow to its key's node via
        comp0 = B.comp
        for ref in [r for r in B.unplaced() if r.startswith('D') and comp0[r]['value'] == '1N4148W4']:
            node = [v for v in comp0[ref]['pads'].values() if v.startswith('K') and '_' in v][0]
            if node in node_via:
                B.pack([ref], *node_via[node], side='B', rot=90)
    if VARIANT != 'portrait':
        pack_key_diodes()
    # ---- passives: each packed near the part it serves (the first explicit part it shares a non-power net with,
    # else the part whose power net it decouples), keyboard diodes near their switch
    comp = B.comp
    nets_of = {r: set(c['pads'].values()) for r, c in comp.items()}
    common = {'GND', '+3V3', 'VSYS', 'VBAT', 'VBUS', 'VDD_SOC', 'ESP_3V3', 'SD_3V3', '+1V8A'}
    def owner(ref):
        mine = nets_of[ref]
        for a in ANCHORS:
            if a != ref and (mine - common) & (nets_of[a] - common):
                return a
        for a in ('U1', 'U16', 'U14', 'U13', 'U10', 'U8'):
            if mine & nets_of[a] - {'GND'}:
                return a
        return 'U1'
    unplaced = [r for r in B.unplaced()]
    diodes = [r for r in unplaced if r.startswith('D') and comp[r]['value'] == '1N4148W4']
    rest = [r for r in unplaced if r not in diodes]
    # decoupling of the BGA first (closest), then the rest
    rest.sort(key=lambda r: (owner(r) != 'U1', r))
    # nothing is packed inside the BGA's escape ring (package edge + 2.8 mm): its decoupling goes to the far side of the
    # ring of ball vias and escape stubs (portrait; the core-capacitor column is placed explicitly)
    ring = []
    if VARIANT == 'portrait':
        (ex0, ey0), (ex1, ey1) = P(BGA[0] - 8.8, BGA[1] + 8.8), P(BGA[0] + 8.8, BGA[1] - 8.8)
        ring = [(min(ex0, ex1), min(ey0, ey1), max(ex0, ex1), max(ey0, ey1))]
    # (portrait) a part that serves the RT1062 is packed on the side of the BGA where its balls are, just outside the
    # escape ring, instead of at the BGA's centre (which put the last-packed decoupling 15 mm from its ball)
    bga_xy = {}
    if VARIANT == 'portrait':
        u1 = comp['U1']['pads']
        bx_, by_ = P(*BGA)
        for pad in B.fps['U1'].Pads():
            if pad.GetNetname() and pad.GetNetname() not in ('GND',):
                bga_xy.setdefault(pad.GetNetname(), []).append((MM(pad.GetPosition().x), MM(pad.GetPosition().y)))

    def bga_anchor(ref):
        pts = [q for n in nets_of[ref] - {'GND'} for q in bga_xy.get(n, [])]
        if not pts or len(pts) > 6:                 # a supply of many balls: no side
            return None
        bx_, by_ = P(*BGA)
        mx = sum(q[0] for q in pts) / len(pts) - bx_; my = sum(q[1] for q in pts) / len(pts) - by_
        L_ = math.hypot(mx, my) or 1.0
        return bx_ + mx / L_ * 9.6, by_ + my / L_ * 9.6
    # (portrait) a free band round each fine-pitch IC (QFN/DFN, 0.4-0.5 mm pins) so its pins can get out on B.Cu
    # before the first passive: packing right against them sealed charger and codec pins (2026-12-02)
    fine_ring = []
    if VARIANT == 'portrait':
        for r_, fp_ in B.fps.items():
            if not r_.startswith('U') or r_ in ('U1', 'U16') or not fp_.IsFlipped() or fp_.GetPadCount() < 10:
                continue
            ps_ = sorted((MM(q.GetPosition().x), MM(q.GetPosition().y)) for q in fp_.Pads())
            pitch = min((math.hypot(a_[0] - b_[0], a_[1] - b_[1]) for a_, b_ in zip(ps_, ps_[1:])), default=1.0)
            if pitch <= 0.55:
                x0_, y0_, x1_, y1_ = B.bbox(r_, 0)
                fine_ring.append((x0_ - FINE_BAND, y0_ - FINE_BAND, x1_ + FINE_BAND, y1_ + FINE_BAND))
    def ic_anchor(ref, a):
        """a passive of an IC is packed on the side of the IC where the pins it connects to are"""
        if not a.startswith('U') or a not in B.fps:
            return None
        fp_ = B.fps[a]
        pts = [(MM(q.GetPosition().x), MM(q.GetPosition().y)) for q in fp_.Pads()
               if q.GetNetname() in nets_of[ref] - {'GND', '+3V3'}]
        if not pts:
            return None
        x0_, y0_, x1_, y1_ = B.bbox(a, 0)
        cx_, cy_ = (x0_ + x1_) / 2, (y0_ + y1_) / 2
        mx = sum(q[0] for q in pts) / len(pts) - cx_; my = sum(q[1] for q in pts) / len(pts) - cy_
        L_ = math.hypot(mx, my)
        if L_ < 0.3:
            return None
        R_ = max(x1_ - x0_, y1_ - y0_) / 2 + FINE_BAND + 0.8
        return cx_ + mx / L_ * R_, cy_ + my / L_ * R_
    for ref in rest:
        a = owner(ref)
        ax, ay = ANCHORS.get(a, BGA)
        if ref.startswith('TP'):
            continue
        q = bga_anchor(ref) if a == 'U1' else ic_anchor(ref, a) if VARIANT == 'portrait' else None
        B.pack([ref], *(q or P(ax, ay)), side='B', keepout=ring + fine_ring)
    if VARIANT == 'portrait':
        # (portrait) after the ICs' passives: those need to sit by their pins, a key diode can sit a little off its
        # key (its node via and row line reach it)
        pack_key_diodes()
        diodes = [r for r in diodes if r in B.unplaced()]
    for ref in diodes:
        node = [v for v in comp[ref]['pads'].values() if v.startswith('K') and '_' in v][0]
        sws = [s for s in sw_xy if node in nets_of[s]]
        x, y = sw_xy[sws[0]]
        B.pack([ref], *P(x, y), side='B', rot=90)
    tps = [r for r in B.unplaced() if r.startswith('TP')]
    B.margin = min(B.margin, 0.25)      # test pads are packed tighter (one pad, entered from one side)
    for ref in tps:
        net = list(comp[ref]['pads'].values())[0]
        a = next((a for a in ANCHORS if net in nets_of[a]), 'U1')
        if VARIANT == 'portrait' and TP_SIDE == 'F':
            # bare copper test pads on the front under the panel (no part there; reached with the panel lifted)
            x0, y1 = P(HL.BOARD['x0'] + 1.0, HL.KEY_Y1 + 2.2)
            x1, y0 = P(HL.BOARD['x1'] - 1.0, HL.BOARD['y1'] - 1.0)
            ax, ay = ANCHORS[a]
            B.pack([ref], *P(ax, max(ay, HL.KEY_Y1 + 3.0)), side='F', region=(x0, y0, x1, y1))
        elif VARIANT == 'portrait':
            # test pads on the back with every other part (keys-front / parts-back split, 2026-12-02), near the part
            # they serve, outside the BGA's escape ring; reached with the back shell off
            B.pack([ref], *P(*ANCHORS[a]), side='B', keepout=ring)
        else:
            B.pack([ref], *P(*ANCHORS[a]), side='B')
    nv, miss = plane_vias(B)
    n2, miss = plane_vias_wide(B, miss)
    print(f'plane vias: {nv} + {n2} in the wide search; pads left to the router: {len(miss)}')
    # ---- planes
    poly = [P(*q) for q in pts]
    # planes at 0.1 mm clearance and 0.12 mm minimum width, so they stay joined between the 0.8 mm BGA via grid
    B.zone('GND', pcbnew.In1_Cu, poly, clearance=0.1, min_width=0.12)
    PWR = pcbnew.In3_Cu if NLAYERS == 6 else pcbnew.In2_Cu
    if NLAYERS == 6:
        B.zone('GND', pcbnew.In4_Cu, poly, clearance=0.1, min_width=0.12)
    B.zone('+3V3', PWR, poly, clearance=0.1, min_width=0.12)
    bx, by = P(*BGA)
    # VDD_SOC island on In2: under the BGA's core balls, a corridor out to the left and the capacitor column with L1
    bxx, byy = BGA
    ytop, ybot = (9.4, -4.4) if VARIANT == 'landscape' else (6.0, -7.4)
    soc = [P(bxx + dx, byy + dy) for (dx, dy) in ((-10.2, ytop), (-6.6, ytop), (-6.6, 2.4), (2.2, 2.4), (2.2, -2.4),
                                                  (-6.6, -2.4), (-6.6, ybot), (-10.2, ybot))]
    B.zone('VDD_SOC', PWR, soc, priority=2, clearance=0.1, min_width=0.12)
    # and the capacitor column joined on B.Cu, with L1's output (landscape; on the portrait board that track was a
    # wall between the BGA and the PSRAMs, so there each capacitor reaches the island through its own via)
    if VARIANT != 'portrait':
        B.track('VDD_SOC', [B.pad_xy('C312', '1'), B.pad_xy('C305', '1'), B.pad_xy('L1', '2')], 0.4, pcbnew.B_Cu)
    B.zone('GND', pcbnew.B_Cu, poly, clearance=0.15)
    B.zone('GND', pcbnew.F_Cu, poly, clearance=0.15)
    # ESP32-C6 antenna: no copper under it on any layer (the footprint's own keep-out covers the area past the edge)
    path = B.save(os.path.join(bdir, 'handheld.kicad_pcb'))
    set_project_rules(path.replace('.kicad_pcb', '.kicad_pro'), RULES, CLASSES, PATTERNS)
    # the jack's lands sit 0.1 mm from its own notch (repo footprint, lands widened outward): allowed for J5 only
    open(path.replace('.kicad_pcb', '.kicad_dru'), 'w').write(
        '(version 1)\n(rule "jack_lands_at_notch"\n  (condition "A.memberOfFootprint(\'J5\')")\n'
        '  (constraint edge_clearance (min 0.05mm)))\n'
        '(rule "esp_courtyard_is_its_antenna_area"\n  (condition "A.Reference == \'U16\' || B.Reference == \'U16\'")\n'
        '  (constraint courtyard_clearance (min -50mm)))\n')
    write_placement(path, bdir)
    print(f'BGA: {stubs} escape stubs, {nvia} vias, no room for {failed}')
    if USB_REPORT:
        print(f"USB pair as laid: D+ {USB_REPORT['dp']:.2f} mm, D- {USB_REPORT['dm']:.2f} mm (receptacle land to via at the BGA)")
    if XTAL_REPORT:
        print('crystal tracks: ' + ', '.join(f'{n} {v:.1f} mm' for n, v in XTAL_REPORT.items()))
    save_scripted(path)
    return path


def write_placement(path, bdir):
    b = pcbnew.LoadBoard(path)
    out = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        # the part's body: its Fab outline where it has one (the ESP32 module's courtyard includes the antenna keep-out),
        # else its courtyard less 0.1 mm
        fab = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
        xs, ys = [], []
        for g in fp.GraphicalItems():
            if g.GetLayer() == fab and g.GetClass() != 'PCB_TEXT' and g.GetClass() != 'PCB_FIELD':
                gb = g.GetBoundingBox()
                xs += [MM(gb.GetLeft()), MM(gb.GetRight())]; ys += [MM(gb.GetTop()), MM(gb.GetBottom())]
        if xs and ref not in ('J1', 'J5'):
            l_, r_, t_, b_ = min(xs), max(xs), min(ys), max(ys)
        else:
            bb = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox()
            if bb.GetWidth() == 0:
                bb = fp.GetBoundingBox(False)
            l_, r_, t_, b_ = MM(bb.GetLeft()) + 0.1, MM(bb.GetRight()) - 0.1, MM(bb.GetTop()) + 0.1, MM(bb.GetBottom()) - 0.1
        x0, y0 = l_ - HL.PCB_X0, HL.PCB_Y0 - b_
        x1, y1 = r_ - HL.PCB_X0, HL.PCB_Y0 - t_
        h = HEIGHT.get(ref, 0.35 if ref.startswith('SW') and not fp.IsFlipped() else 0.6)
        out.append(dict(ref=ref, value=fp.GetValue(), side='B' if fp.IsFlipped() else 'F', x0=round(x0, 3), y0=round(y0, 3),
                        x1=round(x1, 3), y1=round(y1, 3), h=h))
    json.dump(sorted(out, key=lambda d: d['ref']), open(os.path.join(bdir, 'placement.json'), 'w'), indent=0)


def route(bdir, passes=None):
    """Finish the routing with the repo's grid router (gridroute.py) on F.Cu and B.Cu (In1 is the ground plane, In2 the
    3.3 V plane, so the router leaves those alone), then close the loop with KiCad's DRC (pcbgen.finish_routing)."""
    import subprocess
    board = os.path.join(os.path.abspath(bdir), 'handheld.kicad_pcb')
    gr = os.path.join(HERE, 'gridroute.sh')
    if NLAYERS == 6:
        # 6-layer board: vias may land in SMD pads (filled and capped, JLCPCB's default from 6 layers), the BGA's
        # diagonal dog-bone points take vias, 0.7 mm no-via ring round fine-pitch pads (0.30 mm vias), RT1062 nets first
        for k, v in (('GR_VIA_IN_PAD', '1'), ('GR_BGA_VIAS', '1'), ('GR_FANOUT', '0.7'), ('HH_FIRST_BGA', '1')):
            os.environ.setdefault(k, v)
    # In2 (the 3.3 V plane) is also a routing layer: the plane keeps its connection through the stitching vias, and
    # the BGA's inner balls need a third layer to get out
    lay = 'F.Cu,In2.Cu,In3.Cu,B.Cu' if NLAYERS == 6 else 'F.Cu,In2.Cu,B.Cu'
    common = ['--layers', os.environ.get('HH_ROUTE_LAYERS', lay), '--via', str(VIA_D), '--drill', str(VIA_DRILL), '--edge', '0.3']
    first = ','.join(['FLASH_SCK', 'FLASH_CS', 'FLASH_D0', 'FLASH_D1', 'FLASH_D2', 'FLASH_D3', 'PSRAM_SCK', 'PSRAM_CS0', 'PSRAM_CS1',
                      'PSRAM_D0', 'PSRAM_D1', 'PSRAM_D2', 'PSRAM_D3', 'XTAL24_I', 'XTAL24_O', 'XTAL32_I', 'XTAL32_O', 'USB_DP', 'USB_DM'])
    if os.environ.get('HH_FIRST_BGA') == '1':
        # every net of the RT1062 before the rest: its escape is the hard part, local nets have room to go round
        nl = json.load(open(os.path.join(os.path.abspath(bdir), 'netlist.json')))
        u1 = [c for c in nl['components'] if c['ref'] == 'U1'][0]['pads'].values()
        first = ','.join(sorted(set(first.split(',')) | {n for n in u1 if n not in ('GND', '+3V3', 'VDD_SOC') and not n.startswith('unconnected')}))
    # every pass has a deadline (seconds; it then checks and writes what it has), so a run can never stall for hours
    common += ['--deadline', os.environ.get('HH_DEADLINE', '2400')]
    fast = ','.join(n for n in first.split(',') if n.startswith(('FLASH_', 'PSRAM_')))
    for extra in passes or (['--width', '0.12', '--clearance', '0.15', '--power-width', '0.3', '--first', first]
                            + (['--very-first', fast] if NLAYERS == 6 else []),
                            ['--width', '0.1', '--clearance', '0.13', '--power-width', '0.25', '--stitch'],
                            ['--width', '0.1', '--clearance', '0.12', '--power-width', '0.2', '--stitch']):
        subprocess.run([gr, os.path.abspath(bdir), 'handheld'] + common + extra, check=True)
    set_project_rules(board.replace('.kicad_pcb', '.kicad_pro'), RULES, CLASSES, PATTERNS)
    if NLAYERS == 6:
        endgame(board, common + ['--width', '0.1', '--power-width', '0.2', '--stitch'])
        state = finish_routing(board, common + ['--width', '0.1', '--power-width', '0.2', '--stitch'], (0.12,), rounds=1)
        set_project_rules(board.replace('.kicad_pcb', '.kicad_pro'), RULES, CLASSES, PATTERNS)
        return state
    state = finish_routing(board, common + ['--width', '0.1', '--power-width', '0.2', '--stitch'], (0.13, 0.12))
    set_project_rules(board.replace('.kicad_pcb', '.kicad_pro'), RULES, CLASSES, PATTERNS)
    return state


def endgame(board, args, rounds=int(os.environ.get('HH_ENDGAME', '24'))):
    """After the plain passes (6-layer board): a keep-the-best local search instead of pcbgen.finish_routing's repair
    loop, whose --reroute passes took up good routes and left more open than they closed.  Each round: take up what the
    design-rule check objects to, route what is open (nothing else is touched), close short gaps (handheld_close);
    if the board got worse it goes back to the best one.  When a round does not help, the next ones take the open nets
    one at a time and let each take up any earlier route in its way (gridroute --only NET --reroute, with history costs
    and the victims laid again in the same run), each result kept only if the board as a whole got better.  Score:
    open connections + 3 x errors."""
    import shutil
    import subprocess
    import tempfile
    gr_io = os.path.join(HERE, 'gr_io.py')
    bdir, name = os.path.dirname(board), os.path.basename(board)[:-len('.kicad_pcb')]

    def check():
        out = os.path.join(tempfile.mkdtemp(), 'drc.json')
        subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o', out, board], check=True, capture_output=True)
        d = json.load(open(out))
        return out, d, (sum(v['severity'] == 'error' for v in d['violations']), len(d['unconnected_items']))
    score = lambda st: st[1] + float(os.environ.get('HH_EG_ERRW', '3')) * st[0]
    drc, d, best = check()
    shutil.copy(board, board + '.best')
    clean = best if best[0] == 0 else None              # the best board with no errors: what is written at the end
    if clean:
        shutil.copy(board, board + '.clean')
    print('endgame start: errors, open', best, flush=True)
    stuck, cycle = 0, int(os.environ.get('HH_EG_CYCLE0', '0'))     # where the cycle over open nets starts
    for i in range(rounds):
        if best == (0, 0) or (clean and clean[1] == 0):
            break
        shutil.copy(board + '.best', board)
        drc, d, st = check()
        if st[0]:
            if subprocess.run(['python3', gr_io, 'ripdrc', board, drc]).returncode:
                print('endgame: ripdrc crashed (pcbnew), round skipped', flush=True)
                stuck += 1
                continue
            drc, d, st = check()
        extra = []
        nets = sorted({m.group(1) for u in d['unconnected_items'] for it in u['items']
                       for m in [__import__('re').search(r'\[(.*?)\]', it['description'])] if m})
        mode = 'plain'
        if stuck and nets and os.environ.get('HH_EG_NETRIP') == '1' and stuck % 3 == 0:
            # an open connection and the nets routed across its way are all taken up (whole nets, not pieces), the
            # open one is routed first, the others after it
            u = d['unconnected_items'][cycle % len(d['unconnected_items'])]
            cycle += 1
            (pa, pb) = [(it['pos']['x'], it['pos']['y']) for it in u['items']]
            net = __import__('re').search(r'\[(.*?)\]', u['items'][0]['description']).group(1)
            near = subprocess.run(['python3', gr_io, 'nearnets', board, *map(str, (*pa, *pb)), '1.2', '10'],
                                  capture_output=True, text=True).stdout.strip().splitlines()
            near = [n_ for n_ in (near[-1].split(',') if near else []) if n_ and n_ != net]
            subprocess.run(['python3', gr_io, 'unroute', board, net, *near])
            mode = f'net rip-up {net} + {len(near)} nets'
            extra = ['--first', net]
        elif stuck and nets and stuck % 2 == 1:
            # corridor: ask the router which nets lie in the cheapest path of one open net, take those nets up whole,
            # route the open net alone, then lay the taken-up nets again (they may push each other, not it)
            net = nets[cycle % len(nets)]
            cycle += 1
            r_ = subprocess.run([os.path.join(HERE, 'gridroute.sh'), bdir, name] + args +
                                ['--clearance', '0.12', '--only', net, '--reroute', '--victims'],
                                capture_output=True, text=True)
            vic = [l_.split(' ', 1)[1].strip() for l_ in r_.stdout.splitlines() if l_.startswith('VICTIMS ')]
            vic = [v_ for v_ in (vic[0].split(',') if vic and vic[0] else []) if v_ and v_ != net][:6]
            mode = f'corridor {net} (taking up {",".join(vic) or "nothing"})'
            if vic:
                subprocess.run(['python3', gr_io, 'unroute', board, *vic])
                subprocess.run([os.path.join(HERE, 'gridroute.sh'), bdir, name] + args +
                               ['--clearance', '0.12', '--only', net, '--first', net] + os.environ.get('HH_EG_ARGS', '').split())
            extra = ['--first', ','.join(vic)] if vic else ['--only', net]
        elif stuck and nets:
            # one open net at a time, allowed to take up any earlier route in its way (those are laid again in the
            # same run, with history costs on the cells fought over); kept only if the whole board got better
            net = nets[cycle % len(nets)]
            cycle += 1
            mode = f'reroute {net}'
            extra = ['--only', net, '--first', net, '--reroute', '--history', '3', '--rip-limit', '12']
        clrs = os.environ.get('HH_EG_CLR', '0.12,0.13').split(',')
        clr = clrs[i % len(clrs)]
        extra += os.environ.get('HH_EG_ARGS', '').split()      # e.g. '--grid 0.025 --local-restamp' for the last few
        if subprocess.run([os.path.join(HERE, 'gridroute.sh'), bdir, name] + args + ['--clearance', clr] + extra).returncode:
            print('endgame: gridroute pass failed, round skipped', flush=True)
            stuck += 1
            continue
        shutil.copy(board, board + '.preclose')
        if subprocess.run(['python3', os.path.join(HERE, 'handheld_close.py'), board, '1.6']).returncode:
            shutil.copy(board + '.preclose', board)       # pcbnew 9.0.2 sometimes crashes there: go without it
        os.remove(board + '.preclose')
        drc, d, st = check()
        print(f'endgame round {i} ({mode}): errors, open {st}; best {best}', flush=True)
        if st[0] == 0 and (clean is None or st[1] < clean[1]):
            clean = st
            shutil.copy(board, board + '.clean')
        if score(st) < score(best) or (score(st) == score(best) and st[0] < best[0]) or \
                (st[1] < best[1] and st[0] <= 2 and score(st) <= score(best)):
            best = st
            shutil.copy(board, board + '.best')
            stuck = 0
        elif score(st) == score(best) and st[0] == best[0] and mode != 'plain':
            shutil.copy(board, board + '.best')    # a sideways move (as good, other nets open): kept, to move on
            stuck += 1
        else:
            stuck += 1
    shutil.copy(board + ('.clean' if clean else '.best'), board)
    os.remove(board + '.best')
    if clean:
        os.remove(board + '.clean')
    print('endgame best: errors, open', clean or best, flush=True)
    return clean or best


if __name__ == '__main__':
    if '--endgame-only' in sys.argv:          # more endgame rounds on a routed board (same options as route())
        for k, v in (('GR_VIA_IN_PAD', '1'), ('GR_BGA_VIAS', '1'), ('GR_FANOUT', '0.7')):
            os.environ.setdefault(k, v)
        bd = os.path.join(os.path.abspath(sys.argv[1]), 'handheld.kicad_pcb')
        args = ['--layers', 'F.Cu,In2.Cu,In3.Cu,B.Cu', '--via', str(VIA_D), '--drill', str(VIA_DRILL), '--edge', '0.3',
                '--deadline', os.environ.get('HH_DEADLINE', '2400'), '--width', '0.1', '--power-width', '0.2', '--stitch']
        endgame(bd, args)
        set_project_rules(bd.replace('.kicad_pcb', '.kicad_pro'), RULES, CLASSES, PATTERNS)
        print('errors, unconnected:', finish_routing(bd, args + ['--clearance', '0.12'], (0.12,), rounds=1))
    elif '--route-only' in sys.argv:
        print('errors, unconnected:', route(sys.argv[1]))
    else:
        print(build(sys.argv[1]))
        if '--route' in sys.argv:
            print('errors, unconnected:', route(sys.argv[1]))
