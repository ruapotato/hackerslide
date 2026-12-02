"""HACK TABLET (a concept for David, branch kit-case): the kit case cut down to a phone-like slab.  The 3.5" screen fills
the front; one layer behind it holds the Teensy 4.1 (turned over, along the long axis, micro-USB out the top wall) and,
beside it, a flat LiPo pouch; the charger, the headphone jack and an optional Grove socket share the Teensy's strip
below its far end.  Nothing sits beside the screen, so the body is the screen outline plus walls.

  VENV/bin/python hack_tablet.py [--out DIR] [--stl DIR]       (also: kit_case.py --variant tablet ...)

    DIR (default mechanical/kit_case_tablet/): stack.json (every number the renders use, plus the thickness table)
        and scene/*.stl (the modules as boxes, for the collision check and the renders)
    --stl DIR (default /var/tmp/hackerslide-agent/render/hack-tablet/stl): the two shells ORIENTED FOR PRINTING (front
        shell face down, back shell back down), each checked watertight; copied to DIR/stl as well

Frame as kit_case.py: x across (0 = left wall's outer face), y up the device (0 = bottom), z thickness (0 = back,
T = front face).  Module sizes are named parameters from published drawings or estimates (EST); correct them after
measuring and run again: the body, the layer, the cell and every opening follow.

Thickness, from the back: FLOOR + the LAYER (the deepest of: the Teensy as it lies, the jack, the charger, the cell +
swell) + AIR + the screen's back parts (its microSD socket, or what is left once it is taken off) + screen PCB + glass
stack + SKIN.  The Grove socket stands taller than the layer but sits in a floor pocket under the screen's bare corner;
if even that is not enough it lifts the screen (stack.json says what sets T for each case).

Audio: the Teensy's MQS output (pins 10 and 12) through an RC filter to a Same Sky SJ-3523-SMT jack (published drawing:
6.0 x 5.0 x 14.5 with its nose, nose 5.0 dia).  It is the thinnest orderable route: the UDA1334A breakout (#3678,
40 x 25 x 7.1) or a PCM5102A board with its own jack would each make the layer ~7 mm and do not fit the strip.

Fastening: the screen PCB's four holes.  Three (the two on the left, the bottom right) take M2 screws from the back
through back-shell posts and the PCB into heat-set inserts in front-shell posts; that clamps everything.  The top-right
hole is over the Teensy's USB end, where a post cannot stand: a low-head M2 x 4 from inside holds the PCB to its insert
there, and a hook ridge along the right wall keeps the back shell's lip in the front shell (hook in on the right,
swing shut, screw on the left).
"""
import argparse
import json
import math
import os
import shutil
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit_case as KC  # noqa: E402  (geometry helpers, STL check, the Teensy drawing)

box, cyl, stl_watertight, T41 = KC.box, KC.cyl, KC.stl_watertight, KC.T41
USB_FACE, SD_END = KC.USB_FACE, KC.SD_END

# ============================================================================================== PARAMETERS (mm)
P = dict(
    # --- print / shell (as the kit case)
    WALL=1.8, FLOOR=1.6, SKIN=1.2, CLR=0.25, AIR=0.2, CORNER_R=5.0, INNER_R=0.8, CHAMFER=0.8, LIP=1.0, LIP_CLR=0.15,
    POCKET=1.0,           # floor pockets under the Teensy's USB and microSD sockets, the jack and the Grove socket (0.6 left)
    # --- screws: M2 heat-set inserts in the front shell's posts on the screen's holes
    BOSS_D=5.5, INSERT_D=3.2, INSERT_L=3.0, SCREW_D=2.4, HEAD_D=4.2, SCREW_LENGTHS=(4, 5, 6, 8, 10, 12, 14, 16),
    LOWHEAD_D=3.8, LOWHEAD_H=1.6,      # DIN 7984 M2 low-head cap screw (top-right hole, from inside)
    HOOK=(0.4, 0.5, 40.0, 92.0),       # right-wall hook ridge: depth, height, from y, to y
    # --- screen: as kit_case.py (Hosyond 3.5" ST7796U, lcdwiki MSP3526 drawing)
    SCR_W=55.5, SCR_H=98.0, SCR_PCB_T=1.6, SCR_FRONT=4.3,
    SCR_BACK_PARTS=1.9,               # EST: tallest part on the PCB's back with the header off (its microSD socket)
    SD_REMOVED=False,                 # True: the screen's microSD socket desoldered ...
    SCR_BACK_PARTS_NOSD=1.1,          # EST: ... leaving SOT-23-class parts (measure!)
    SCR_GLASS_FROM_FAR=6.54, SCR_GLASS_L=84.96, SCR_AA_FROM_FAR=9.65, SCR_AA_W=48.96, SCR_AA_H=73.44,
    SCR_VA_W=49.56, SCR_VA_H=74.04, SCR_HOLES=(49.5, 92.0), SCR_HOLE_D=3.2,
    SCR_HEADER_FROM_END=2.0, SCR_PINS=14, SCR_PITCH=2.54, WINDOW_MARGIN=0.15,
    # --- Teensy 4.1 (PJRC drawing via devkit_parts), headers off, turned over (parts to the floor, button reachable
    #     through a pin hole in the back), along y against the right wall, micro-USB out the top wall
    PSRAM=True,                       # the PSRAM chip(s) under the far end fitted (they then face the screen)
    PSRAM_H=1.75,
    USB_INSET=0.5,
    PROG_HOLE_D=1.8,
    # --- charger: Adafruit LiIon/LiPoly Backpack #2124 (15 x 17 x 2, 7 with its JST: JST off, cell leads soldered);
    #     takes 5 V from the Teensy's VUSB pad, cell out to VIN through the switch
    CHG_W=15.0, CHG_L=17.0, CHG_T=2.0,
    SWITCH_SLOT=(8.5, 3.6),           # right-wall slot for a sub-miniature slide switch in the cell lead
    SWITCH_BODY=(8.6, 3.5, 3.6),      # EST: along the wall, inward, high
    # --- jack: Same Sky SJ-3523-SMT (drawing 04/15/2025): body 6 wide x 5 high x 12 long + nose 5.0 dia x 2.5
    JACK_W=6.0, JACK_H=5.0, JACK_L=12.0, JACK_NOSE_D=5.0, JACK_NOSE_L=2.5, JACK_CZ=2.5,
    # --- optional Grove socket for a CardKB (M5Stack's HY2.0-4P right-angle socket: 10.1 x 11.8 x 6.5, EST reading)
    GROVE_PORT='socket',              # 'socket' (right wall, above the bottom-right post) or None
    GROVE_W=10.1, GROVE_D=11.8, GROVE_H=6.5, GROVE_MOUTH=(9.0, 5.0),   # mouth: EST, the plug's outline + clearance
    # --- cell: flat LiPo pouch beside the Teensy
    CELL_T=None,                      # None: the thickest CELL_STEP that fits the layer the other parts set
    CELL_SWELL=0.4, CELL_TOP_AIR=0.2, CELL_STEP=0.5, CELL_EDGE=0.3, PCM_L=4.0,
    MAH_PER_CC=105.0,                 # EST (Adafruit's cells: 420 mAh 3.5x35x55 = 62/cc; 1200 mAh 5x34x62 = 114/cc)
)
STD_POCKET_PARTS = ('usb', 'sd', 'jack', 'grove')


def layout(p):
    g = dict(p)
    W, CLR, F = p['WALL'], p['CLR'], p['FLOOR']
    g['BODY_W'] = BW = round(2 * W + 2 * CLR + p['SCR_W'], 2)
    g['BODY_H'] = BH = round(2 * W + 2 * CLR + p['SCR_H'], 2)
    g['SCR_X0'] = g['SCR_Y0'] = W + CLR
    g['SCR_Y1'] = g['SCR_Y0'] + p['SCR_H']
    g['SCR_CX'] = g['SCR_X0'] + p['SCR_W'] / 2
    g['SCR_CY'] = (g['SCR_Y0'] + g['SCR_Y1']) / 2
    far = g['SCR_Y0']                                       # header end (wire pads) at the top, like the kit case
    g['GLASS'] = [g['SCR_X0'], far + p['SCR_GLASS_FROM_FAR'], g['SCR_X0'] + p['SCR_W'], far + p['SCR_GLASS_FROM_FAR'] + p['SCR_GLASS_L']]
    aa_c = far + p['SCR_AA_FROM_FAR'] + p['SCR_AA_H'] / 2
    g['AA'] = [g['SCR_CX'] - p['SCR_AA_W'] / 2, aa_c - p['SCR_AA_H'] / 2, g['SCR_CX'] + p['SCR_AA_W'] / 2, aa_c + p['SCR_AA_H'] / 2]
    m = p['WINDOW_MARGIN']
    g['WINDOW'] = [g['SCR_CX'] - p['SCR_VA_W'] / 2 - m, aa_c - p['SCR_VA_H'] / 2 - m, g['SCR_CX'] + p['SCR_VA_W'] / 2 + m, aa_c + p['SCR_VA_H'] / 2 + m]
    hx, hy = p['SCR_HOLES']
    g['SCR_HOLE_XY'] = [(g['SCR_CX'] + i * hx / 2, g['SCR_CY'] + j * hy / 2) for i in (-1, 1) for j in (-1, 1)]
    g['HOLE_TR'] = 3                                        # index of the top-right hole (over the Teensy's USB end)
    g['SCR_PADS'] = [(g['SCR_CX'] + (i - (p['SCR_PINS'] - 1) / 2) * p['SCR_PITCH'], g['SCR_Y1'] - p['SCR_HEADER_FROM_END']) for i in range(p['SCR_PINS'])]
    # ---- the strip right of the cell: Teensy above, charger / jack / Grove below it
    sw_d = p['SWITCH_BODY'][1]
    g['STRIP_W'] = max(T41['W'] + 2 * CLR, p['CHG_W'] + sw_d + 3 * CLR, p['JACK_W'] + 0.5 + p['GROVE_D'] + 2 * CLR)
    g['STRIP_X0'] = BW - W - g['STRIP_W']
    # Teensy, turned over: body x = CX - ty, body y = CY - tx; component side down
    g['T41_CX'] = BW - W - CLR - T41['W'] / 2
    g['T41_CY'] = BH - p['USB_INSET'] + USB_FACE
    g['T41_Y0'] = g['T41_CY'] - SD_END
    pk = p['POCKET']
    below = max(T41['usb']['h'] - pk, T41['sd']['h'] - pk, T41['button']['h'], T41['mcu']['h'], max(c['h'] for c in T41['chips']), T41['crystal']['h'])
    g['Z_T41_LO'] = F + below                               # component face (down)
    g['Z_T41_HI'] = g['Z_T41_LO'] + T41['T']                # PSRAM face (up)
    g['Z_T41_TOP'] = g['Z_T41_HI'] + (p['PSRAM_H'] if p['PSRAM'] else 0.0)
    g['Z_USB'] = [g['Z_T41_LO'] - T41['usb']['h'], g['Z_T41_LO']]
    # jack at the bottom wall, left of the strip; Grove socket on the right wall above the bottom-right post
    jx0 = g['STRIP_X0'] + CLR
    g['JACK'] = [jx0, 0.2 + p['JACK_NOSE_L'], jx0 + p['JACK_W'], 0.2 + p['JACK_NOSE_L'] + p['JACK_L']]
    g['Z_JACK'] = F - pk
    r = p['BOSS_D'] / 2
    br = g['SCR_HOLE_XY'][2]
    if p['GROVE_PORT']:
        gy0 = br[1] + r + 0.3
        g['GROVE'] = [BW - W - p['GROVE_D'], gy0, BW - W, gy0 + p['GROVE_W']]
        g['Z_GROVE'] = F - pk
        top_low = g['GROVE'][3]
    else:
        g['GROVE'] = None
        top_low = 0.0
    cy0 = max(g['JACK'][3], top_low) + CLR
    g['CHG'] = [g['STRIP_X0'] + CLR, cy0, g['STRIP_X0'] + CLR + p['CHG_W'], cy0 + p['CHG_L']]
    g['Z_CHG'] = F
    g['SWITCH'] = [BW - W - sw_d, (cy0 + g['CHG'][3]) / 2 - p['SWITCH_BODY'][0] / 2, BW - W, (cy0 + g['CHG'][3]) / 2 + p['SWITCH_BODY'][0] / 2]
    g['Z_SWITCH'] = [F, F + p['SWITCH_BODY'][2]]
    # ---- the layer: deepest non-cell part sets it, the cell is chosen to match (or given)
    deep = {'Teensy': g['Z_T41_TOP'] - F, 'jack': g['Z_JACK'] + p['JACK_H'] - F, 'charger': p['CHG_T'], 'switch': p['SWITCH_BODY'][2]}
    room = max(deep.values()) - p['CELL_SWELL'] - p['CELL_TOP_AIR']
    g['CELL_T'] = p['CELL_T'] if p['CELL_T'] else math.floor(room / p['CELL_STEP'] + 1e-9) * p['CELL_STEP']
    deep['cell'] = g['CELL_T'] + p['CELL_SWELL'] + p['CELL_TOP_AIR']
    g['LAYER'] = round(max(deep.values()), 3)
    g['LAYER_SET_BY'] = max(deep, key=deep.get)
    g['LAYER_PARTS'] = {k: round(v, 2) for k, v in deep.items()}
    # ---- the screen above it
    back = p['SCR_BACK_PARTS_NOSD'] if p['SD_REMOVED'] else p['SCR_BACK_PARTS']
    g['SCR_BACK'] = back
    zb = F + g['LAYER'] + p['AIR'] + back
    g['T_SET_BY'] = 'layer (%s)' % g['LAYER_SET_BY']
    if g['GROVE'] and g['Z_GROVE'] + p['GROVE_H'] + 0.2 > zb:
        zb = g['Z_GROVE'] + p['GROVE_H'] + 0.2
        g['T_SET_BY'] = 'Grove socket'
    g['Z_SCR_PCB_BACK'] = zb
    g['Z_SCR_BACK'] = zb - back
    g['Z_SCR_PCB_FRONT'] = zb + p['SCR_PCB_T']
    g['Z_SKIN'] = g['Z_SCR_PCB_FRONT'] + p['SCR_FRONT']
    g['T'] = T = round(g['Z_SKIN'] + p['SKIN'], 2)
    # ---- cell: left of the strip, between the left posts
    hl = g['SCR_HOLE_XY'][0]
    cx0 = W + p['CELL_EDGE']
    cx1 = g['STRIP_X0'] - p['CELL_EDGE']
    yl0, yl1 = hl[1] + r + 0.3, g['SCR_HOLE_XY'][1][1] - r - 0.3
    g['CELL_WD'] = math.floor(cx1 - cx0)                   # across
    g['CELL_L'] = math.floor(yl1 - yl0)                    # along y
    yc = (yl0 + yl1) / 2
    g['CELL'] = [cx0, yc - g['CELL_L'] / 2, cx0 + g['CELL_WD'], yc + g['CELL_L'] / 2]
    vol = g['CELL_T'] * g['CELL_WD'] * (g['CELL_L'] - p['PCM_L']) / 1000
    g['CELL_CC'] = round(vol, 2)
    g['CELL_MAH'] = int(round(vol * p['MAH_PER_CC'], -1))
    # ---- split plane through the micro-USB mouth; screws
    g['Z_SPLIT'] = round(sum(g['Z_USB']) / 2, 2)
    g['TOP_HEAD'] = [g['Z_SCR_PCB_BACK'] - p['LOWHEAD_H'], g['Z_SCR_PCB_BACK']]
    tip_lo, tip_hi = g['Z_SCR_PCB_FRONT'] + 1.5, g['Z_SCR_PCB_FRONT'] + p['INSERT_L'] + 0.3
    best = None                                             # counterbore >= the 2.0 head, >= 2.5 of post left over it
    for L in p['SCREW_LENGTHS']:
        hd = max(g['Z_SCR_PCB_FRONT'] + 2.4 - L, 2.0)
        if tip_lo - 1e-6 <= hd + L <= tip_hi + 1e-6 and hd <= g['Z_SCR_PCB_BACK'] - 2.5:
            if best is None or hd < best[1]:
                best = (L, round(hd, 2))
    assert best, 'no standard screw length reaches the inserts'
    g['SCREW_L'], g['HEAD_DEPTH'] = best
    g['SCREW_TIP'] = round(g['HEAD_DEPTH'] + g['SCREW_L'], 2)
    return g


G = layout(P)
MID_R = (P['CORNER_R'] + P['INNER_R']) / 2


def t2b(tx, ty):
    """Teensy frame -> body, turned over (its y mirrored)"""
    return G['T41_CX'] - ty, G['T41_CY'] - tx


def trect(cx, cy, l, w):
    (ax, ay), (bx, by) = t2b(cx - l / 2, cy - w / 2), t2b(cx + l / 2, cy + w / 2)
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


# ============================================================================================== modules
def screen():
    g = G
    s = box(g['SCR_X0'], g['SCR_Y0'], g['Z_SCR_PCB_BACK'], g['SCR_X0'] + g['SCR_W'], g['SCR_Y1'], g['Z_SCR_PCB_FRONT'])
    x0, y0, x1, y1 = g['GLASS']
    s = s.union(box(x0, y0, g['Z_SCR_PCB_FRONT'], x1, y1, g['Z_SKIN'], 0.3))
    # back parts envelope: drawn as the microSD socket in the middle (position not known), smaller if it is off
    hw = 4.0 if g['SD_REMOVED'] else 7.5
    s = s.union(box(g['SCR_CX'] - hw, g['SCR_CY'] - hw, g['Z_SCR_BACK'], g['SCR_CX'] + hw, g['SCR_CY'] + hw, g['Z_SCR_PCB_BACK']))
    for x, y in g['SCR_HOLE_XY']:
        s = s.cut(cyl(x, y, g['Z_SCR_PCB_BACK'] - 1, g['Z_SCR_PCB_FRONT'] + 0.01, g['SCR_HOLE_D']))
    return s


def teensy():
    g = G
    ax, ay, bx, by = trect(0, 0, T41['L'], T41['W'])
    s = box(ax, ay, g['Z_T41_LO'], bx, by, g['Z_T41_HI'])
    parts = [(T41['usb']['x'] - T41['usb']['over'] + T41['usb']['d'] / 2, 0, T41['usb']['d'], T41['usb']['w'], T41['usb']['h']),
             (SD_END - T41['sd']['l'] / 2, 0, T41['sd']['l'], T41['sd']['w'], T41['sd']['h']),
             (T41['mcu']['x'], T41['mcu']['y'], T41['mcu']['s'], T41['mcu']['s'], T41['mcu']['h']),
             (T41['button']['x'], T41['button']['y'], T41['button']['l'], T41['button']['w'], T41['button']['h'])]
    for cx, cy, l, w, h in parts:
        r = trect(cx, cy, l, w)
        s = s.union(box(r[0], r[1], g['Z_T41_LO'] - h, r[2], r[3], g['Z_T41_LO'] + 0.01))
    if g['PSRAM']:
        for ps in T41['psram']:
            r = trect(ps['x'], ps['y'], ps['l'], ps['w'] - 0.3)
            s = s.union(box(r[0], r[1], g['Z_T41_HI'] - 0.01, r[2], r[3], g['Z_T41_HI'] + g['PSRAM_H']))
    return s


def charger():
    x0, y0, x1, y1 = G['CHG']
    return box(x0, y0, G['Z_CHG'] + 0.01, x1, y1, G['Z_CHG'] + G['CHG_T'], 0.8)


def switch():
    x0, y0, x1, y1 = G['SWITCH']
    return box(x0, y0, G['Z_SWITCH'][0] + 0.01, x1 - 0.01, y1, G['Z_SWITCH'][1])


def jack():
    g = G
    x0, y0, x1, y1 = g['JACK']
    z0 = g['Z_JACK']
    s = box(x0, y0, z0 + 0.01, x1, y1, z0 + g['JACK_H'])
    cx = (x0 + x1) / 2
    nose = cq.Workplane('XZ').circle(g['JACK_NOSE_D'] / 2).extrude(g['JACK_NOSE_L'] + 0.01).translate((cx, y0 + 0.01, z0 + g['JACK_CZ']))  # XZ extrudes to -y
    return s.union(nose)


def grove():
    g = G
    x0, y0, x1, y1 = g['GROVE']
    return box(x0, y0, g['Z_GROVE'] + 0.01, x1, y1, g['Z_GROVE'] + g['GROVE_H'])


def cell():
    x0, y0, x1, y1 = G['CELL']
    return box(x0, y0, G['FLOOR'] + 0.01, x1, y1, G['FLOOR'] + G['CELL_T'], 2.0)


def top_head():
    x, y = G['SCR_HOLE_XY'][G['HOLE_TR']]
    return cyl(x, y, G['TOP_HEAD'][0], G['TOP_HEAD'][1] - 0.01, G['LOWHEAD_D'])


# ============================================================================================== shells
def outer(z0, z1, inset=0.0, r=None):
    if r is None:
        r = G['CORNER_R'] - inset
    return box(inset, inset, z0, G['BODY_W'] - inset, G['BODY_H'] - inset, z1, r)


def body():
    T, c = G['T'], G['CHAMFER']
    return outer(0, T).edges('not |Z').chamfer(c).cut(outer(G['FLOOR'], G['Z_SKIN'], G['WALL'], G['INNER_R']))


def cavity():
    return outer(G['FLOOR'] - 0.01, G['Z_SKIN'] + 0.01, G['WALL'] - 0.05, G['INNER_R'] + 0.05)


def openings():
    """cut from both shells"""
    g = G
    BW, BH, W = g['BODY_W'], g['BODY_H'], g['WALL']
    ux = g['T41_CX']
    hw = T41['usb']['w'] / 2 + 0.3
    zu0, zu1 = g['Z_USB']
    s = box(ux - hw, BH - W - 2.0, zu0 - 0.35, ux + hw, BH + 1, zu1 + 0.3, 0.6)                      # micro-USB mouth
    ty1 = g['T41_CY'] - T41['usb']['x']                                                               # PCB's USB end
    s = s.union(box(ux - T41['W'] / 2 - 0.25, BH - W - 1, g['Z_T41_LO'] - 0.25, ux + T41['W'] / 2 + 0.25, ty1 + 0.25, g['Z_T41_HI'] + 0.25))  # its pocket
    s = s.union(box(ux - 6.0, BH - 0.6, max(zu0 - 1.8, 0.3), ux + 6.0, BH + 1, zu1 + 2.0, 1.5))       # plug overmould recess
    sl, sh = g['SWITCH_SLOT']
    sy = (g['SWITCH'][1] + g['SWITCH'][3]) / 2
    sz = sum(g['Z_SWITCH']) / 2
    s = s.union(box(BW - W - 1, sy - sl / 2, sz - sh / 2 + 0.6, BW + 1, sy + sl / 2, sz + sh / 2 - 0.6, 0.5))     # switch lever slot
    jx = (g['JACK'][0] + g['JACK'][2]) / 2
    s = s.union(cq.Workplane('XZ').circle(g['JACK_NOSE_D'] / 2 + 0.2).extrude(W + 2).translate((jx, W + 1, g['Z_JACK'] + g['JACK_CZ'])))
    if g['GROVE']:
        mw, mh = g['GROVE_MOUTH']
        gy = (g['GROVE'][1] + g['GROVE'][3]) / 2
        gz = g['Z_GROVE'] + g['GROVE_H'] / 2
        s = s.union(box(BW - W - 1, gy - mw / 2, gz - mh / 2, BW + 1, gy + mw / 2, gz + mh / 2, 0.4))
    return s


def hook(clr):
    """the right-wall hook ridge (clr = 0: the ridge on the back lip; > 0: the groove it hooks into)"""
    g = G
    d, h, y0, y1 = g['HOOK']
    xm = g['BODY_W'] - g['WALL'] / 2                     # lip joint line
    z0 = g['Z_SPLIT'] + 0.3
    return box(xm - g['LIP_CLR'] - d - clr, y0 - clr, z0 - clr, xm + 0.01, y1 + clr, z0 + h + clr)


def front_shell():
    g = G
    W, BW, BH = g['WALL'], g['BODY_W'], g['BODY_H']
    zl = g['Z_SPLIT'] + g['LIP']
    keep_back = box(-1, -1, -1, BW + 1, BH + 1, g['Z_SPLIT']).union(
        box(-1, -1, g['Z_SPLIT'] - 0.01, BW + 1, BH + 1, zl + 0.1).cut(outer(g['Z_SPLIT'] - 0.1, zl + 0.2, W / 2 + g['LIP_CLR'], MID_R - g['LIP_CLR'])))
    s = body().cut(keep_back)
    x0, y0, x1, y1 = g['WINDOW']
    s = s.cut(box(x0, y0, g['Z_SKIN'] - 1, x1, y1, g['T'] + 1, 0.8))
    posts = None
    for x, y in g['SCR_HOLE_XY']:          # onto the screen PCB's front face, insert from below
        p = cyl(x, y, g['Z_SCR_PCB_FRONT'], g['Z_SKIN'] + 0.1, g['BOSS_D']).cut(cyl(x, y, g['Z_SCR_PCB_FRONT'] - 1, g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3, g['INSERT_D']))
        posts = p if posts is None else posts.union(p)
    s = s.union(posts.intersect(cavity()))
    return s.cut(openings()).cut(hook(0.15))


def back_shell():
    g = G
    W, BW, BH, F = g['WALL'], g['BODY_W'], g['BODY_H'], g['FLOOR']
    zl = g['Z_SPLIT'] + g['LIP']
    keep = box(-1, -1, -1, BW + 1, BH + 1, g['Z_SPLIT']).union(
        box(-1, -1, g['Z_SPLIT'] - 0.01, BW + 1, BH + 1, zl).cut(outer(g['Z_SPLIT'] - 0.1, zl + 0.1, W / 2, MID_R)))
    s = body().intersect(keep)
    screwed = [xy for i, xy in enumerate(g['SCR_HOLE_XY']) if i != g['HOLE_TR']]
    add = [cyl(x, y, F - 0.1, g['Z_SCR_PCB_BACK'], g['BOSS_D']) for x, y in screwed]
    # cell corner ribs
    cx0, cy0, cx1, cy1 = g['CELL']
    h = F + 1.2
    for (ax, ay, sx, sy) in [(cx0, cy0, 1, 1), (cx1, cy0, -1, 1), (cx0, cy1, 1, -1), (cx1, cy1, -1, -1)]:
        ex, ey = ax - sx * 0.3, ay - sy * 0.3
        if sx == 1:                                      # (none up its right side: the jack and the Teensy's guide are there)
            add.append(box(min(ex, ex - sx * 0.8), min(ey, ey + sy * 8), F - 0.1, max(ex, ex - sx * 0.8), max(ey, ey + sy * 8), h))
        add.append(box(min(ex - sx * 0.8, ex + sx * 8), min(ey, ey - sy * 0.8), F - 0.1, min(max(ex - sx * 0.8, ex + sx * 8), cx1), max(ey, ey - sy * 0.8), h))
    # Teensy (resting on its sockets and button in the pockets, foam tape): a guide on its cell side and a stop at its
    # microSD end (takes the plug's push)
    tx0, ty0, tx1, ty1 = trect(0, 0, T41['L'], T41['W'])
    add.append(box(tx0 - 0.95, ty0 + 20, F - 0.1, tx0 - 0.15, ty0 + 34, g['Z_T41_HI'] - 0.3))
    add.append(box(tx0 + 2, g['T41_Y0'] - 1.1, F - 0.1, tx1 - 2, g['T41_Y0'] - 0.15, g['Z_T41_LO'] + 0.6))
    # charger corner guides, jack and Grove stops
    qx0, qy0, qx1, qy1 = g['CHG']
    for ay, sy in ((qy0, 1), (qy1, -1)):                  # end ribs (its long sides face the cell and the switch)
        ey = ay - sy * 0.25
        add.append(box(qx0 + 1, min(ey, ey - sy * 0.8), F - 0.1, qx0 + 6, max(ey, ey - sy * 0.8), F + 1.5))
    jx0, jy0, jx1, jy1 = g['JACK']
    add.append(box(jx0 + 0.5, jy1 + 0.15, F - 0.1, jx1 - 0.5, jy1 + 0.95, g['Z_JACK'] + 3.5))
    if g['GROVE']:
        gx0, gy0, gx1, gy1 = g['GROVE']
        add.append(box(gx0 - 0.95, gy0 + 1.0, F - 0.1, gx0 - 0.15, gy1 - 1.0, g['Z_GROVE'] + 4.0))
    u = add[0]
    for a in add[1:]:
        u = u.union(a)
    s = s.union(u.intersect(outer(G['FLOOR'] - 0.01, G['Z_SKIN'], G['WALL'] + 0.02, G['INNER_R'])))   # clear of the front shell's inner wall
    # floor pockets (0.6 left) under the parts that stand tallest
    pk = g['POCKET']
    pockets = []
    for cx in (T41['usb']['x'] - T41['usb']['over'] + T41['usb']['d'] / 2 + 0.3, SD_END - T41['sd']['l'] / 2):
        l, w = (T41['usb']['d'] + 0.6, T41['usb']['w'] + 0.6) if cx < 0 else (T41['sd']['l'] + 0.6, T41['sd']['w'] + 0.6)
        r = trect(cx, 0, l, w)
        pockets.append(box(r[0], max(r[1], W), F - pk, r[2], min(r[3], BH - W + 0.01), F + 0.1))
    pockets.append(box(jx0 - 0.15, W - 0.01, F - pk, jx1 + 0.15, jy1 + 0.15, F + 0.1))
    if g['GROVE']:
        pockets.append(box(gx0 - 0.15, gy0 - 0.15, F - pk, BW - W + 0.01, gy1 + 0.15, F + 0.1))
    for pkt in pockets:
        s = s.cut(pkt)
    bx, by = t2b(T41['button']['x'], T41['button']['y'])
    s = s.cut(cyl(bx, by, -1, F + 1, g['PROG_HOLE_D']))
    for x, y in screwed:
        s = s.cut(cyl(x, y, -1, g['T'], g['SCREW_D'])).cut(cyl(x, y, -1, g['HEAD_DEPTH'], g['HEAD_D']))
    return s.cut(openings()).union(hook(0.0))


# ============================================================================================== checks + numbers
def collisions(parts):
    bad = []
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            x = parts[a].intersect(parts[b])
            v = x.val().Volume() if x.vals() else 0.0
            if v > 0.01:
                bad.append((a, b, round(v, 3)))
    return bad


def variant(**kw):
    p = dict(P)
    p.update(kw)
    return layout(p)


def thickness_table():
    rows = []
    for psram in (True, False):
        for sd in (False, True):
            for grove in ('socket', None):
                a = variant(PSRAM=psram, SD_REMOVED=sd, GROVE_PORT=grove)
                rows.append(dict(psram=psram, screen_sd_removed=sd, grove=grove or 'none', T=a['T'], layer=a['LAYER'],
                                 set_by=a['T_SET_BY'], cell=f"{a['CELL_T']:g} x {a['CELL_WD']} x {a['CELL_L']}", mAh=a['CELL_MAH']))
    return rows


def shave_options():
    g = G
    out = {}
    a = variant(SKIN=0.8)
    out['skin_0.8'] = dict(T=a['T'], note='0.8 mm face (4 layers) over the glass border')
    a = variant(FLOOR=1.2, POCKET=0.6)
    out['floor_1.2'] = dict(T=a['T'], note='1.2 mm back: no gain while the pocketed USB socket sets the Teensy\'s height (pockets 0.6 deep, 0.6 left)')
    a = variant(POCKET=P['FLOOR'])
    out['open_pockets'] = dict(T=a['T'], note="windows in the back instead of pockets under the Teensy's sockets, the jack and the Grove socket (their undersides show)")
    a = variant(AIR=0.0)
    out['no_air'] = dict(T=a['T'], note='screen back parts touching the layer (foam pad instead of air)')
    out['screen_back_parts_measured'] = dict(note="if the screen's back parts sit over the cell's PSRAM-free area or "
                                              "beside the Teensy, they nest in the layer: up to %.1f mm off" % (g['SCR_BACK'] + g['AIR']))
    for c in (3.0, 3.5, 4.0):
        a = variant(CELL_T=c)
        out[f'cell_{c:g}'] = dict(T=a['T'], mAh=a['CELL_MAH'], note='a thinner cell than the layer allows (layer then set by %s)' % a['LAYER_SET_BY'])
    # audio boards with their own jack instead of MQS + bare jack
    for name, (l, w, h) in (('uda1334a_3678', (40.0, 25.0, 7.1)),):
        layer = max(g['LAYER'], h)
        out['audio_' + name] = dict(T=round(g['T'] - g['LAYER'] + layer, 2), board=f'{l} x {w} x {h}',
                                    note='does not fit the %.1f mm strip: it would take %.0f mm of cell length as well' % (g['STRIP_W'], w + 1))
    return out


def numbers():
    g = G
    stack = [('floor', g['FLOOR']), (f"layer (set by {g['LAYER_SET_BY']})", g['LAYER']), ('air', g['AIR']),
             (f"screen back parts ({'microSD socket off, EST' if g['SD_REMOVED'] else 'microSD socket, EST'})", g['SCR_BACK']),
             ('screen PCB', g['SCR_PCB_T']), ('glass stack', g['SCR_FRONT']), ('skin', g['SKIN'])]
    return dict(body=[g['BODY_W'], g['BODY_H'], g['T']], t_set_by=g['T_SET_BY'],
                stack=[(n, round(v, 2)) for n, v in stack], layer_parts=g['LAYER_PARTS'],
                cell=dict(t=g['CELL_T'], w=g['CELL_WD'], l=g['CELL_L'], cc=g['CELL_CC'], mAh=g['CELL_MAH'],
                          mAh_range=[int(round(g['CELL_CC'] * 75, -1)), int(round(g['CELL_CC'] * 115, -1))],
                          at=[round(v, 2) for v in g['CELL']]),
                strip=dict(x0=round(g['STRIP_X0'], 2), w=round(g['STRIP_W'], 2)),
                teensy=dict(cx=round(g['T41_CX'], 3), cy=round(g['T41_CY'], 3), y0=round(g['T41_Y0'], 2), z_lo=round(g['Z_T41_LO'], 2),
                            z_top=round(g['Z_T41_TOP'], 2), flipped=True, usb='top wall'),
                charger=[round(v, 2) for v in g['CHG']], jack=[round(v, 2) for v in g['JACK']],
                grove=[round(v, 2) for v in g['GROVE']] if g['GROVE'] else None, z_split=g['Z_SPLIT'],
                screws=dict(back=f"3 x M2 x {g['SCREW_L']} from the back (counterbore {g['HEAD_DEPTH']} deep) into heat-set inserts",
                            inside=f"1 x M2 x 4 low-head (DIN 7984) from inside, top-right hole", tip_z=g['SCREW_TIP'],
                            insert=[round(g['Z_SCR_PCB_FRONT'], 2), round(g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3, 2)]),
                thickness_table=thickness_table(), shave=shave_options())


def export_print(shape, path, flip):
    s = shape
    if flip:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, G['BODY_H'], G['T']))
    cq.exporters.export(s, path, tolerance=0.02, angularTolerance=0.15)


def main(argv=None):
    global G
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'kit_case_tablet'))
    ap.add_argument('--stl', default='/var/tmp/hackerslide-agent/render/hack-tablet/stl')
    ap.add_argument('--set', nargs='*', default=[], help='NAME=VALUE parameter overrides (python literals)')
    a = ap.parse_args(argv)
    if a.set:
        import ast
        p = dict(P)
        for kv in a.set:
            k, v = kv.split('=', 1)
            assert k in P, k
            p[k] = ast.literal_eval(v)
        G = layout(p)
    g = G
    os.makedirs(os.path.join(a.out, 'scene'), exist_ok=True)
    os.makedirs(os.path.join(a.out, 'stl'), exist_ok=True)
    os.makedirs(a.stl, exist_ok=True)
    parts = dict(front_shell=front_shell(), back_shell=back_shell(), screen=screen(), teensy=teensy(), charger=charger(),
                 switch=switch(), jack=jack(), cell=cell(), top_head=top_head())
    if g['GROVE']:
        parts['grove'] = grove()
    assert g['T41_Y0'] >= g['CHG'][3] + 0.2, 'Teensy runs into the charger'
    assert g['CELL'][2] <= trect(0, 0, T41['L'], T41['W'])[0] - 0.2, 'cell runs into the Teensy'
    assert g['TOP_HEAD'][0] >= g['Z_T41_HI'] + 0.05, 'top-right screw head sits on the Teensy'
    bad = [b for b in collisions(parts) if set(b[:2]) != {'top_head', 'screen'}]
    print('collisions:', bad or 'none')
    for n, s in parts.items():
        cq.exporters.export(s, os.path.join(a.out, 'scene', f'{n}.stl'), tolerance=0.03, angularTolerance=0.15)
    checks = {}
    for n, flip in (('front_shell', True), ('back_shell', False)):
        path = os.path.join(a.stl, f'hack_tablet_{n}.stl')
        export_print(parts[n], path, flip)
        if os.path.abspath(a.stl) != os.path.abspath(os.path.join(a.out, 'stl')):
            shutil.copy(path, os.path.join(a.out, 'stl'))
        checks[n] = dict(stl_watertight(path), solid_valid=parts[n].val().isValid(), solids=len(parts[n].solids().vals()),
                         bytes=os.path.getsize(path))
    num = numbers()
    num['print_checks'] = checks
    num['collisions'] = bad
    json.dump(dict(params=dict(P) if not a.set else {k: g[k] for k in P}, layout={k: v for k, v in g.items() if k not in P or v != P[k]}, numbers=num),
              open(os.path.join(a.out, 'stack.json'), 'w'), indent=1, default=list)
    print(json.dumps({k: v for k, v in num.items() if k not in ('thickness_table',)}, indent=1, default=list))
    for r in num['thickness_table']:
        print(r)
    assert not bad
    assert all(c['watertight'] and c['solid_valid'] and c['solids'] == 1 for c in checks.values())


if __name__ == '__main__':
    main()
