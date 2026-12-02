"""Hamnix handheld KIT CASE (a concept for David, branch kit-case): a 3D-printed two-part shell round off-the-shelf
modules, no custom board.  Portrait 3.5" screen at the top left, M5Stack CardKB across the bottom, Teensy 4.1 and the
charger in the column right of the screen, a flat LiPo cell UNDER the CardKB.

  VENV/bin/python kit_case.py [--out DIR] [--stl DIR]
  VENV/bin/python kit_case.py --variant tablet [...]   the keyboardless hack tablet (hack_tablet.py, its own options)

    DIR (default mechanical/kit_case/): stack.json (every number the renders use) and scene/*.stl (the modules as
        boxes, for the collision check and the renders)
    --stl DIR (default /var/tmp/hackerslide-agent/render/kit-case/stl): front_shell.stl and back_shell.stl ORIENTED FOR
        PRINTING (front shell face down, back shell back down), each checked watertight

Nothing has arrived yet: every module size below is a named parameter from a published drawing or an estimate (marked
EST).  Correct them after measuring and run the script again; the body, posts, openings and cell all follow.

Frame: x across (0 = left wall's outer face), y up the device (0 = bottom), z thickness (0 = back, T = front face).

Thickness, from the front: SKIN (front lip over the glass border) + the screen's depth without its header (glass +
LCD + PCB + the parts on its back) + AIR + FLOOR.  Nothing else is as deep: the Teensy (PSRAM under it), the charger and
the CardKB all fit inside that, and the space under the CardKB holds the cell, so the cell costs no thickness.
"""
import argparse
import json
import math
import os
import struct
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'mechanical', 'render'))
import devkit_parts as DK  # noqa: E402  (PJRC's Teensy 4.1 dimension drawing, as the development-kit scene models it)

# ============================================================================================== PARAMETERS (mm)
P = dict(
    # --- print / shell
    WALL=1.8,            # side walls
    FLOOR=1.6,           # back
    SKIN=1.2,            # front face (6 layers at 0.2); over the screen it is the lip on the glass's black border
    CLR=0.25,            # module to wall / to its neighbour
    AIR=0.2,             # screen's back parts to the floor
    CORNER_R=5.0,        # body corners (plan)
    INNER_R=1.0,         # cavity corners: the screen PCB's square corners sit 0.25 from both walls
    CHAMFER=0.8,         # 45 deg on the front and back perimeter edges (no overhang printed either way up)
    LIP=1.0,             # step joint: the back shell's outer half-wall rises this far into the front shell
    LIP_CLR=0.15,
    WEB=2.5,             # free strip between the CardKB and the screen zone: the Grove wires run along it
    CHIN=5.5,            # below the CardKB: room for the two lower screw posts (the CardKB fills the width)
    # --- screws: M2 heat-set inserts in the front shell, M2 x 6 cap screws from the back
    BOSS_D=5.5, INSERT_D=3.2, INSERT_L=3.0, SCREW_D=2.4, HEAD_D=4.2, HEAD_DEPTH=2.0, SCREW_L=6.0,
    # --- screen: Hosyond 3.5" 320x480 IPS, ST7796U + FT6336U (lcdwiki MSP3526 outline drawing; Hosyond not confirmed)
    SCR_W=55.5, SCR_H=98.0,           # PCB outline, portrait
    SCR_PCB_T=1.6,
    SCR_FRONT=4.3,                    # PCB front face to the touch glass's front face (5.9 module - 1.6 PCB)
    SCR_BACK_PARTS=1.9,               # EST: tallest part on the PCB's back once the header is off (its microSD socket)
    SCR_GLASS_FROM_FAR=6.54, SCR_GLASS_L=84.96,
    SCR_AA_FROM_FAR=9.65, SCR_AA_W=48.96, SCR_AA_H=73.44,
    SCR_VA_W=49.56, SCR_VA_H=74.04,   # viewing area (black border starts outside it)
    SCR_HOLES=(49.5, 92.0), SCR_HOLE_D=3.2,
    SCR_HEADER_FROM_END=2.0, SCR_PINS=14, SCR_PITCH=2.54,
    SCR_HEADER_END='top',             # the header end (now wire pads) faces the column's Teensy end
    WINDOW_MARGIN=0.15,               # window = viewing area + this all round
    # --- keyboard: M5Stack CardKB v1.1 (M5Stack docs: 88.0 x 54.0 x 5.0)
    CKB_W=88.0, CKB_H=54.0, CKB_T=5.0, CKB_R=4.0,
    CKB_PCB_T=1.2,                    # EST
    CKB_KEYS=2.4,                     # EST: PCB face to key tops (switch 1.5 + plunger 0.9); keys stand 1.2 proud of the face
    CKB_FACE_GAP=0.6,                 # CardKB face this far under the skin: the Grove wires cross its top-left corner here
    CKB_BEZEL=1.0,                    # the face overlaps the module's edge this much (the arrow keys are ~1 mm from the left edge)
    CKB_PAD=(2.0, 6.0),               # back-shell pads the CardKB rests on (6, round its edge)
    GROVE='wired',                    # 'wired': socket off, 4 wires soldered to its pads (fits 92 mm); 'plug': keep the plug (wider)
    GROVE_Y=7.5,                      # socket centre above the module's centre, on its left edge (devkit_parts, from M5Stack's photo)
    GROVE_PLUG_OUT=7.0,               # EST: plug + cable bend beyond the module's edge if the plug is kept
    # --- Teensy 4.1 (DK.TEENSY), headers removed, wires soldered to the edge pins
    PSRAM_H=1.75,                     # SOP-8 PSRAM on the underside rests on the floor (foam tape)
    T41_GAP=2.0,                      # screen edge to the Teensy: panel wires drop through here
    USB_INSET=0.5,                    # micro-USB mouth this far inside the top face
    # --- charger: placeholder bay (Adafruit PowerBoost 1000C size); model not known yet
    CHG_L=36.0, CHG_W=23.0, CHG_T=6.0,
    SWITCH_SLOT=(8.5, 3.6),           # right-wall slot for a slide switch on the charger's EN pin (none on the PowerBoost)
    PROG_HOLE_D=1.8,                  # pin hole in the face over the Teensy's program button
    # --- cell: flat LiPo pouch under the CardKB
    CELL_SWELL=0.4,                   # left free over the cell (pouches grow ~8 % with age)
    CELL_TOP_AIR=0.2,
    CELL_STEP=0.5,                    # cell thickness rounded down to this
    CELL_MARGIN=2.5,                  # inside the CardKB outline (its rest pads)
    CELL_WIRE_STRIP=3.0,              # left of the cell: the Grove wires pass under the CardKB
    PCM_L=4.0,                        # protection board + tabs at one end (no capacity)
    MAH_PER_CC=105.0,                 # EST: small pouch cells, cell body volume (e.g. 503450: ~1000 mAh / 8.5 cc incl. PCM)
)

T41 = DK.TEENSY
USB_FACE = T41['usb']['x'] - T41['usb']['over']        # -31.08 in the Teensy's frame (USB at -x)
SD_END = T41['sd']['x1']                               # +30.90


def layout(p):
    """every derived number, from the parameters"""
    g = dict(p)
    W, CLR = p['WALL'], p['CLR']
    plug = p['GROVE_PLUG_OUT'] if p['GROVE'] == 'plug' else 0.0
    g['BODY_W'] = BW = round(2 * W + 2 * CLR + p['CKB_W'] + plug, 2)
    # screen depth and the stack
    g['SCR_DEPTH'] = p['SCR_FRONT'] + p['SCR_PCB_T'] + p['SCR_BACK_PARTS']
    g['T'] = T = round(p['FLOOR'] + p['AIR'] + g['SCR_DEPTH'] + p['SKIN'], 2)
    g['Z_SKIN'] = zs = T - p['SKIN']                   # skin's underside = glass front = CardKB face
    g['Z_SCR_PCB_FRONT'] = zs - p['SCR_FRONT']
    g['Z_SCR_PCB_BACK'] = g['Z_SCR_PCB_FRONT'] - p['SCR_PCB_T']
    g['Z_SCR_BACK'] = g['Z_SCR_PCB_BACK'] - p['SCR_BACK_PARTS']
    g['Z_CKB_FACE'] = zs - p['CKB_FACE_GAP']
    g['Z_CKB_BACK'] = g['Z_CKB_FACE'] - p['CKB_PCB_T'] - (p['CKB_T'] - p['CKB_PCB_T'] - p['CKB_KEYS'])
    g['KEYS_PROUD'] = round(g['Z_CKB_FACE'] + p['CKB_KEYS'] - T, 2)
    # plan, bottom up
    g['CKB_X0'] = W + CLR + plug
    g['CKB_Y0'] = W + p['CHIN'] + CLR
    g['CKB_Y1'] = g['CKB_Y0'] + p['CKB_H']
    g['SCR_X0'] = W + CLR
    g['SCR_Y0'] = g['CKB_Y1'] + CLR + p['WEB'] + CLR
    g['SCR_Y1'] = g['SCR_Y0'] + p['SCR_H']
    g['BODY_H'] = BH = round(g['SCR_Y1'] + CLR + W, 2)
    g['COL_X0'] = g['SCR_X0'] + p['SCR_W'] + CLR
    g['COL_X1'] = BW - W
    g['COL_W'] = g['COL_X1'] - g['COL_X0']
    # screen details (header end at the top: the far end, where the glass and active area are measured from, at the bottom)
    far = g['SCR_Y0'] if p['SCR_HEADER_END'] == 'top' else g['SCR_Y1']
    s = 1 if p['SCR_HEADER_END'] == 'top' else -1
    g['SCR_CX'] = g['SCR_X0'] + p['SCR_W'] / 2
    g['SCR_CY'] = (g['SCR_Y0'] + g['SCR_Y1']) / 2
    gl = sorted((far + s * p['SCR_GLASS_FROM_FAR'], far + s * (p['SCR_GLASS_FROM_FAR'] + p['SCR_GLASS_L'])))
    g['GLASS'] = [g['SCR_X0'], gl[0], g['SCR_X0'] + p['SCR_W'], gl[1]]
    aa_c = far + s * (p['SCR_AA_FROM_FAR'] + p['SCR_AA_H'] / 2)
    g['AA'] = [g['SCR_CX'] - p['SCR_AA_W'] / 2, aa_c - p['SCR_AA_H'] / 2, g['SCR_CX'] + p['SCR_AA_W'] / 2, aa_c + p['SCR_AA_H'] / 2]
    m = p['WINDOW_MARGIN']
    g['WINDOW'] = [g['SCR_CX'] - p['SCR_VA_W'] / 2 - m, aa_c - p['SCR_VA_H'] / 2 - m, g['SCR_CX'] + p['SCR_VA_W'] / 2 + m, aa_c + p['SCR_VA_H'] / 2 + m]
    hx, hy = p['SCR_HOLES']
    g['SCR_HOLE_XY'] = [(g['SCR_CX'] + i * hx / 2, g['SCR_CY'] + j * hy / 2) for i in (-1, 1) for j in (-1, 1)]
    hy_ = g['SCR_Y1'] - s * p['SCR_HEADER_FROM_END'] if s == 1 else g['SCR_Y0'] + p['SCR_HEADER_FROM_END']
    g['SCR_PADS'] = [(g['SCR_CX'] + (i - (p['SCR_PINS'] - 1) / 2) * p['SCR_PITCH'], hy_) for i in range(p['SCR_PINS'])]
    # Teensy: turned so its USB points up (+y), against the top wall, next to the screen
    g['T41_CX'] = g['COL_X0'] + p['T41_GAP'] + T41['W'] / 2            # body x = CX + ty
    g['T41_CY'] = BH - p['USB_INSET'] + USB_FACE                       # body y = CY - tx
    g['T41_Y0'] = g['T41_CY'] - SD_END                                 # the microSD socket's end
    g['Z_T41'] = p['FLOOR'] + p['PSRAM_H']                             # PCB underside
    g['Z_T41_TOP'] = g['Z_T41'] + T41['T']
    g['Z_USB_TOP'] = g['Z_T41_TOP'] + T41['usb']['h']
    # charger: bottom of the column, against the screen side
    g['CHG'] = [g['COL_X0'] + CLR, g['SCR_Y0'], g['COL_X0'] + CLR + p['CHG_W'], g['SCR_Y0'] + p['CHG_L']]
    g['Z_CHG'] = p['FLOOR']
    # split plane through the micro-USB opening (each half gets an open notch, no bridge)
    g['Z_SPLIT'] = round(g['Z_T41_TOP'] + 1.0, 2)
    # cell under the CardKB
    room = g['Z_CKB_BACK'] - p['FLOOR'] - p['CELL_SWELL'] - p['CELL_TOP_AIR']
    g['CELL_T'] = math.floor(room / p['CELL_STEP'] + 1e-9) * p['CELL_STEP']
    cw = p['CKB_W'] - 2 * p['CELL_MARGIN'] - p['CELL_WIRE_STRIP']
    ch = p['CKB_H'] - 2 * p['CELL_MARGIN']
    g['CELL_L'], g['CELL_WD'] = math.floor(cw), math.floor(ch)        # length across, width up
    g['CELL'] = [g['CKB_X0'] + p['CELL_MARGIN'] + p['CELL_WIRE_STRIP'], g['CKB_Y0'] + p['CELL_MARGIN']]
    g['CELL'] += [g['CELL'][0] + g['CELL_L'], g['CELL'][1] + g['CELL_WD']]
    g['CELL_MAH'] = int(round(g['CELL_T'] * g['CELL_WD'] * (g['CELL_L'] - p['PCM_L']) / 1000 * p['MAH_PER_CC'], -1))
    # screws: 4 through the screen's holes, 2 in the column, 2 in the chin
    r = p['BOSS_D'] / 2
    g['WALL_BOSSES'] = [(BW - W - r - 0.3, BH - W - r - 0.3), (BW - W - r - 0.3, g['SCR_Y0'] + 4.0),
                        (W + r + 1.2, W + r + 0.2), (BW - W - r - 1.2, W + r + 0.2)]
    g['SCREW_TIP'] = p['HEAD_DEPTH'] + p['SCREW_L']
    return g


G = layout(P)
MID_R = (P['CORNER_R'] + P['INNER_R']) / 2     # the lip joint's dividing line, half-way through the wall


# ============================================================================================== geometry helpers
def box(x0, y0, z0, x1, y1, z1, r=0.0):
    s = cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    if r > 0:
        s = s.edges('|Z').fillet(min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01))
    return s


def cyl(x, y, z0, z1, d):
    return cq.Workplane('XY').circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def t2b(tx, ty):
    return G['T41_CX'] + ty, G['T41_CY'] - tx


def trect(cx, cy, l, w):
    (ax, ay), (bx, by) = t2b(cx - l / 2, cy - w / 2), t2b(cx + l / 2, cy + w / 2)
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


# ============================================================================================== modules (for checks + renders)
def screen():
    g = G
    s = box(g['SCR_X0'], g['SCR_Y0'], g['Z_SCR_PCB_BACK'], g['SCR_X0'] + g['SCR_W'], g['SCR_Y1'], g['Z_SCR_PCB_FRONT'])
    x0, y0, x1, y1 = g['GLASS']
    s = s.union(box(x0, y0, g['Z_SCR_PCB_FRONT'], x1, y1, g['Z_SKIN'], 0.3))
    # the back parts: drawn as the microSD socket, middle of the back (position unknown)
    s = s.union(box(g['SCR_CX'] - 7.5, g['SCR_CY'] - 7.0, g['Z_SCR_BACK'], g['SCR_CX'] + 7.5, g['SCR_CY'] + 7.5, g['Z_SCR_PCB_BACK']))
    for x, y in g['SCR_HOLE_XY']:
        s = s.cut(cyl(x, y, g['Z_SCR_PCB_BACK'] - 1, g['Z_SCR_PCB_FRONT'] + 0.01, g['SCR_HOLE_D']))
    return s


def cardkb():
    g = G
    z0 = g['Z_CKB_BACK']
    zf = g['Z_CKB_FACE']
    zp = zf - g['CKB_PCB_T']
    x0, y0 = g['CKB_X0'], g['CKB_Y0']
    s = box(x0, y0, zp, x0 + g['CKB_W'], y0 + g['CKB_H'], zf, g['CKB_R'])
    s = s.union(box(x0 + 3, y0 + 3, z0, x0 + g['CKB_W'] - 3, y0 + g['CKB_H'] - 3, zp, 2))     # back parts / feet (envelope)
    s = s.union(box(x0 + 1.2, y0 + 1.2, zf, x0 + g['CKB_W'] - 1.2, y0 + g['CKB_H'] - 1.2, zf + g['CKB_KEYS'], g['CKB_R'] - 1.2))
    return s


def teensy():
    g = G
    ax, ay, bx, by = trect(0, 0, T41['L'], T41['W'])
    s = box(ax, ay, g['Z_T41'], bx, by, g['Z_T41_TOP'])
    tops = [(T41['usb']['x'] - T41['usb']['over'] + T41['usb']['d'] / 2, 0, T41['usb']['d'], T41['usb']['w'], T41['usb']['h']),
            (SD_END - T41['sd']['l'] / 2, 0, T41['sd']['l'], T41['sd']['w'], T41['sd']['h']),
            (T41['mcu']['x'], T41['mcu']['y'], T41['mcu']['s'], T41['mcu']['s'], T41['mcu']['h']),
            (T41['button']['x'], T41['button']['y'], T41['button']['l'], T41['button']['w'], T41['button']['h'])]
    for cx, cy, l, w, h in tops:
        r = trect(cx, cy, l, w)
        s = s.union(box(r[0], r[1], g['Z_T41_TOP'], r[2], r[3], g['Z_T41_TOP'] + h))
    for ps in T41['psram']:
        r = trect(ps['x'], ps['y'], ps['l'], ps['w'] - 0.3)
        s = s.union(box(r[0], r[1], g['Z_T41'] - g['PSRAM_H'] + 0.01, r[2], r[3], g['Z_T41']))
    return s


def charger():
    x0, y0, x1, y1 = G['CHG']
    return box(x0, y0, G['Z_CHG'] + 0.01, x1, y1, G['Z_CHG'] + G['CHG_T'], 1.0)


def cell():
    x0, y0, x1, y1 = G['CELL']
    return box(x0, y0, G['FLOOR'] + 0.01, x1, y1, G['FLOOR'] + G['CELL_T'], 2.0)


# ============================================================================================== shells
def outer(z0, z1, inset=0.0, r=None):
    if r is None:
        r = G['CORNER_R'] - inset
    return box(inset, inset, z0, G['BODY_W'] - inset, G['BODY_H'] - inset, z1, r)


def body():
    g = G
    T, c = g['T'], g['CHAMFER']
    s = outer(0, T).edges('not |Z').chamfer(c)
    return s.cut(outer(g['FLOOR'], g['Z_SKIN'], g['WALL'], g['INNER_R']))


def cavity():
    return outer(G['FLOOR'] - 0.01, G['Z_SKIN'] + 0.01, G['WALL'] - 0.05, G['INNER_R'] + 0.05)


def openings():
    """cut from both shells"""
    g = G
    BW, BH, W = g['BODY_W'], g['BODY_H'], g['WALL']
    ux = g['T41_CX']
    hw = T41['usb']['w'] / 2 + 0.3
    s = box(ux - hw, BH - W - 2.0, g['Z_T41_TOP'] - 0.3, ux + hw, BH + 1, g['Z_USB_TOP'] + 0.35, 0.6)       # micro-USB
    ty1 = g['T41_CY'] - T41['usb']['x']                                                                       # PCB's USB end
    s = s.union(box(ux - T41['W'] / 2 - 0.25, BH - W - 1, g['Z_T41'] - 0.25, ux + T41['W'] / 2 + 0.25, ty1 + 0.25, g['Z_T41_TOP'] + 0.1))  # its pocket
    s = s.union(box(ux - 6.0, BH - 0.6, g['Z_T41_TOP'] - 2.0, ux + 6.0, BH + 1, g['Z_USB_TOP'] + 1.8, 1.5))   # plug overmould recess
    sl, sh = g['SWITCH_SLOT']
    cy = (g['CHG'][1] + g['CHG'][3]) / 2 + 6.0
    s = s.union(box(BW - W - 1, cy - sl / 2, g['Z_SPLIT'] - sh / 2, BW + 1, cy + sl / 2, g['Z_SPLIT'] + sh / 2, 0.5))   # slide switch
    return s


def front_shell():
    g = G
    W, BW, BH = g['WALL'], g['BODY_W'], g['BODY_H']
    zl = g['Z_SPLIT'] + g['LIP']
    keep_back = box(-1, -1, -1, BW + 1, BH + 1, g['Z_SPLIT']).union(
        box(-1, -1, g['Z_SPLIT'] - 0.01, BW + 1, BH + 1, zl + 0.1).cut(outer(g['Z_SPLIT'] - 0.1, zl + 0.2, W / 2 + g['LIP_CLR'], MID_R - g['LIP_CLR'])))
    s = body().cut(keep_back)
    x0, y0, x1, y1 = g['WINDOW']
    s = s.cut(box(x0, y0, g['Z_SKIN'] - 1, x1, y1, g['T'] + 1, 0.8))
    b = g['CKB_BEZEL']
    s = s.cut(box(g['CKB_X0'] + b, g['CKB_Y0'] + b, g['Z_SKIN'] - 1, g['CKB_X0'] + g['CKB_W'] - b, g['CKB_Y0'] + g['CKB_H'] - b, g['T'] + 1, g['CKB_R'] - b))
    bx, by = t2b(T41['button']['x'], T41['button']['y'])
    s = s.cut(cyl(bx, by, g['Z_SKIN'] - 1, g['T'] + 1, g['PROG_HOLE_D']))
    r = g['BOSS_D'] / 2
    posts = None
    for x, y in g['SCR_HOLE_XY']:          # down onto the screen PCB's front face, insert from below
        p = cyl(x, y, g['Z_SCR_PCB_FRONT'], g['Z_SKIN'] + 0.1, g['BOSS_D']).cut(cyl(x, y, g['Z_SCR_PCB_FRONT'] - 1, g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3, g['INSERT_D']))
        posts = p if posts is None else posts.union(p)
    # rim pressing the CardKB's edge onto its pads; none over its top-left corner, where the Grove wires pass
    b, zf, zs = g['CKB_BEZEL'], g['Z_CKB_FACE'], g['Z_SKIN'] + 0.1
    kx0, ky0, kx1, ky1 = g['CKB_X0'], g['CKB_Y0'], g['CKB_X0'] + g['CKB_W'], g['CKB_Y0'] + g['CKB_H']
    gy = (ky0 + ky1) / 2 + g['GROVE_Y']
    for r_ in [(kx0 + 4, ky0 - 0.3, kx1 - 4, ky0 + b), (kx1 - b, ky0 + 4, kx1 + 0.3, ky1 - 4), (kx0 - 0.3, ky0 + 4, kx0 + b, gy - 4),
               (kx0 + 16, ky1 - b, kx1 - 4, ky1 + 0.3)]:
        posts = posts.union(box(r_[0], r_[1], zf, r_[2], r_[3], zs))
    for x, y in g['WALL_BOSSES']:
        p = cyl(x, y, g['Z_SPLIT'], g['Z_SKIN'] + 0.1, g['BOSS_D']).cut(cyl(x, y, g['Z_SPLIT'] - 1, g['Z_SPLIT'] + g['INSERT_L'] + 0.5, g['INSERT_D']))
        posts = posts.union(p)
    s = s.union(posts.intersect(cavity()))
    return s.cut(openings())


def back_shell():
    g = G
    W, BW, BH = g['WALL'], g['BODY_W'], g['BODY_H']
    zl = g['Z_SPLIT'] + g['LIP']
    keep = box(-1, -1, -1, BW + 1, BH + 1, g['Z_SPLIT']).union(
        box(-1, -1, g['Z_SPLIT'] - 0.01, BW + 1, BH + 1, zl).cut(outer(g['Z_SPLIT'] - 0.1, zl + 0.1, W / 2, MID_R)))
    s = body().intersect(keep)
    F = g['FLOOR']
    add = []
    for x, y in g['SCR_HOLE_XY']:          # up to the screen PCB's back face
        add.append(cyl(x, y, F - 0.1, g['Z_SCR_PCB_BACK'], g['BOSS_D']))
    for x, y in g['WALL_BOSSES']:
        add.append(cyl(x, y, F - 0.1, g['Z_SPLIT'], g['BOSS_D']))
    # CardKB rest pads: corners and middles of the long edges, at its back face
    pw, pl = g['CKB_PAD']
    x0, y0, x1, y1 = g['CKB_X0'], g['CKB_Y0'], g['CKB_X0'] + g['CKB_W'], g['CKB_Y0'] + g['CKB_H']
    for (px, py, horiz) in [(x0 + 6, y0 + 1.0, 1), (x1 - 6, y0 + 1.0, 1), ((x0 + x1) / 2, y0 + 1.0, 1),
                            (x0 + 6, y1 - 1.0, 1), (x1 - 6, y1 - 1.0, 1), ((x0 + x1) / 2, y1 - 1.0, 1)]:
        add.append(box(px - pl / 2, py - pw / 2, F - 0.1, px + pl / 2, py + pw / 2, g['Z_CKB_BACK'] - 0.05, 0.4))
    # cell locating ribs (low, short, at the corners)
    cx0, cy0, cx1, cy1 = g['CELL']
    h = F + 1.2
    for (ax, ay, sx, sy) in [(cx0, cy0, 1, 1), (cx1, cy0, -1, 1), (cx0, cy1, 1, -1), (cx1, cy1, -1, -1)]:
        ex, ey = ax - sx * 0.3, ay - sy * 0.3
        add.append(box(min(ex, ex - sx * 0.8), min(ey, ey + sy * 8), F - 0.1, max(ex, ex - sx * 0.8), max(ey, ey + sy * 8), h))
        add.append(box(min(ex - sx * 0.8, ex + sx * 8), min(ey, ey - sy * 0.8), F - 0.1, max(ex - sx * 0.8, ex + sx * 8), max(ey, ey - sy * 0.8), h))
    # Teensy: a stop under its microSD end (takes the plug's push) and two side guides
    tx0, ty0, tx1, ty1 = trect(0, 0, T41['L'], T41['W'])
    add.append(box(tx0 + 2, ty0 - 1.2, F - 0.1, tx1 - 2, ty0 - 0.15, g['Z_T41_TOP'] - 0.2))
    for gx in (tx0 - 0.95, tx1 + 0.15):
        add.append(box(gx, ty0 + 30, F - 0.1, gx + 0.8, ty0 + 40, g['Z_T41_TOP'] - 0.4))
    # charger bay: corner guides
    qx0, qy0, qx1, qy1 = g['CHG']
    for (ax, ay, sx, sy) in [(qx0, qy0, 1, 1), (qx1, qy0, -1, 1), (qx0, qy1, 1, -1), (qx1, qy1, -1, -1)]:
        ex, ey = ax - sx * 0.25, ay - sy * 0.25
        add.append(box(min(ex, ex - sx * 0.8), min(ey, ey + sy * 5), F - 0.1, max(ex, ex - sx * 0.8), max(ey, ey + sy * 5), F + 2.0))
        add.append(box(min(ex - sx * 0.8, ex + sx * 5), min(ey, ey - sy * 0.8), F - 0.1, max(ex - sx * 0.8, ex + sx * 5), max(ey, ey - sy * 0.8), F + 2.0))
    # wire channel: low guide ribs along the web (Grove wires) and up the right strip beside the charger
    wy0 = g['CKB_Y1'] + g['CLR'] + 0.2
    add.append(box(g['CKB_X0'] + 10, wy0 - 0.8 + 0.0, F - 0.1, g['COL_X1'] - 9.5, wy0, F + 1.5))
    sx0 = qx1 + 0.6
    add.append(box(sx0, qy0 + 8, F - 0.1, sx0 + 0.8, qy1 - 2, F + 1.5))
    u = add[0]
    for a in add[1:]:
        u = u.union(a)
    s = s.union(u.intersect(cavity()))
    for x, y in g['SCR_HOLE_XY'] + g['WALL_BOSSES']:
        s = s.cut(cyl(x, y, -1, g['T'], g['SCREW_D'])).cut(cyl(x, y, -1, g['HEAD_DEPTH'], g['HEAD_D']))
    return s.cut(openings())


# ============================================================================================== checks
def collisions(parts):
    bad = []
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = parts[a].intersect(parts[b]).val().Volume() if parts[a].intersect(parts[b]).vals() else 0.0
            if v > 0.01:
                bad.append((a, b, round(v, 3)))
    return bad


def stl_watertight(path):
    """binary STL: every edge shared by exactly two triangles, in opposite directions"""
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    verts, edges = {}, {}

    def vid(v):
        k = tuple(round(c, 4) for c in v)
        return verts.setdefault(k, len(verts))
    for i in range(n):
        o = 84 + i * 50
        f = struct.unpack('<12f', data[o:o + 48])
        ids = [vid(f[3:6]), vid(f[6:9]), vid(f[9:12])]
        if len(set(ids)) < 3:
            continue
        for a, b in ((ids[0], ids[1]), (ids[1], ids[2]), (ids[2], ids[0])):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    bad = sum(1 for (a, b), c in edges.items() if c != 1 or edges.get((b, a), 0) != 1)
    return dict(triangles=n, open_or_bad_edges=bad, watertight=bad == 0)


def alternatives():
    """what else was weighed (each re-runs the layout with one change)"""
    out = {}
    base = G

    def run(**kw):
        p = dict(P)
        p.update(kw)
        return layout(p)
    # cell behind the screen instead of under the keys (the column is full: Teensy + charger)
    t_behind = round(base['T'] + 3.0 + base['CELL_SWELL'] + 0.2, 2)
    out['cell_behind_screen'] = dict(T=t_behind, cell='3.0 x 50 x 85', note='thicker: the cell adds to the screen stack, nothing gained')
    # cell beside the Teensy (right strip) instead
    strip = base['COL_X1'] - (base['T41_CX'] + T41['W'] / 2) - 0.6
    out['cell_beside_teensy'] = dict(T=base['T'], cell=f'{base["T"] - base["FLOOR"] - base["SKIN"] - 0.6:.1f} x {strip:.0f} x 50',
                                     mAh=int(round((base['T'] - base['FLOOR'] - base['SKIN'] - 0.6) * strip * 46 / 1000 * P['MAH_PER_CC'], -1)),
                                     note='no thinner (the screen sets T), much smaller cell')
    a = run(SCR_BACK_PARTS=0.9)
    out['screen_back_parts_0.9'] = dict(T=a['T'], cell=f'{a["CELL_T"]} x {a["CELL_WD"]} x {a["CELL_L"]}', mAh=a['CELL_MAH'],
                                        note="1 mm thinner if the screen's back socket is <= 0.9 mm (or comes off, or sits in a floor pocket); cell loses 1 mm")
    a = run(SKIN=0.8)
    out['skin_0.8'] = dict(T=a['T'], note='0.8 mm face (4 layers): weaker lip over the glass')
    a = run(GROVE='plug')
    out['grove_plug_kept'] = dict(W=a['BODY_W'], note='keeping the Grove plug on the CardKB\'s left edge widens the body; the charger could then lie across with its USB on the right wall')
    return out


def numbers():
    g = G
    stacks = {
        'screen (sets T)': round(g['SKIN'] + g['SCR_DEPTH'] + g['AIR'] + g['FLOOR'], 2),
        'Teensy (PSRAM on floor, USB top)': round(g['Z_USB_TOP'] + 0.3 + g['SKIN'], 2),
        'charger': round(g['FLOOR'] + g['CHG_T'] + 0.3 + g['SKIN'], 2),
        'CardKB + cell': round(g['FLOOR'] + g['CELL_T'] + g['CELL_SWELL'] + g['CELL_TOP_AIR'] + (g['Z_SKIN'] - g['Z_CKB_BACK']) + g['SKIN'], 2),
    }
    return dict(body=[g['BODY_W'], g['BODY_H'], g['T']],
                width='CardKB %.1f + 2 x %.2f clearance + 2 x %.1f wall' % (g['CKB_W'], g['CLR'], g['WALL']),
                height='wall + chin %.1f + CardKB %.1f + web %.1f + screen %.1f + clearances + wall' % (g['CHIN'], g['CKB_H'], g['WEB'], g['SCR_H']),
                thickness='skin %.1f + screen %.1f (front %.1f + PCB %.1f + back parts %.1f EST) + air %.1f + floor %.1f' % (
                    g['SKIN'], g['SCR_DEPTH'], g['SCR_FRONT'], g['SCR_PCB_T'], g['SCR_BACK_PARTS'], g['AIR'], g['FLOOR']),
                stacks=stacks, column_w=round(g['COL_W'], 2),
                cell=dict(t=g['CELL_T'], w=g['CELL_WD'], l=g['CELL_L'], mAh=g['CELL_MAH'], at=[round(v, 2) for v in g['CELL']]),
                teensy=dict(cx=round(g['T41_CX'], 3), cy=round(g['T41_CY'], 3), z=round(g['Z_T41'], 3), y0=round(g['T41_Y0'], 2),
                            gap_to_charger=round(g['T41_Y0'] - g['CHG'][3], 2)),
                charger=[round(v, 2) for v in g['CHG']], z_split=g['Z_SPLIT'], keys_proud=g['KEYS_PROUD'],
                screws=dict(count=len(g['SCR_HOLE_XY']) + len(g['WALL_BOSSES']), size=f"M2 x {g['SCREW_L']:g} + M2 heat-set inserts (3.2 hole, {g['INSERT_L']:g} long)",
                            tip_z=g['SCREW_TIP'], screen_insert=[round(g['Z_SCR_PCB_FRONT'], 2), round(g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3, 2)],
                            wall_insert=[g['Z_SPLIT'], round(g['Z_SPLIT'] + g['INSERT_L'] + 0.5, 2)]),
                alternatives=alternatives())


def export_print(shape, path, flip):
    s = shape
    if flip:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, G['BODY_H'], G['T']))
    cq.exporters.export(s, path, tolerance=0.02, angularTolerance=0.15)


def main():
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument('--variant', choices=('kb', 'tablet'), default='kb')    # tablet: the keyboardless hack tablet
    v, rest = pre.parse_known_args()
    if v.variant == 'tablet':
        import hack_tablet
        return hack_tablet.main(rest)
    sys.argv[1:] = rest
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'kit_case'))
    ap.add_argument('--stl', default='/var/tmp/hackerslide-agent/render/kit-case/stl')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'scene'), exist_ok=True)
    os.makedirs(a.stl, exist_ok=True)
    g = G
    parts = dict(front_shell=front_shell(), back_shell=back_shell(), screen=screen(), cardkb=cardkb(), teensy=teensy(),
                 charger=charger(), cell=cell())
    assert g['SCREW_TIP'] <= g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3 and g['SCREW_TIP'] >= g['Z_SCR_PCB_FRONT'] + 1.5, 'screen screw length'
    assert g['SCREW_TIP'] <= g['Z_SPLIT'] + g['INSERT_L'] + 0.5 and g['SCREW_TIP'] >= g['Z_SPLIT'] + 1.5, 'wall screw length'
    assert g['T41_Y0'] >= g['CHG'][3] + 0.2, 'Teensy runs into the charger'
    assert g['T41_CX'] + T41['W'] / 2 <= g['COL_X1'], 'Teensy too wide for the column'
    bad = collisions(parts)
    print('collisions:', bad or 'none')
    for n, s in parts.items():
        cq.exporters.export(s, os.path.join(a.out, 'scene', f'{n}.stl'), tolerance=0.03, angularTolerance=0.15)
    checks = {}
    for n, flip in (('front_shell', True), ('back_shell', False)):
        path = os.path.join(a.stl, f'kit_case_{n}.stl')
        export_print(parts[n], path, flip)
        checks[n] = dict(stl_watertight(path), solid_valid=parts[n].val().isValid(), solids=len(parts[n].solids().vals()),
                         bytes=os.path.getsize(path))
    num = numbers()
    num['print_checks'] = checks
    num['collisions'] = bad
    json.dump(dict(params={k: v for k, v in P.items()}, layout={k: v for k, v in G.items() if k not in P}, numbers=num),
              open(os.path.join(a.out, 'stack.json'), 'w'), indent=1, default=list)
    print(json.dumps(num, indent=1, default=list))
    assert not bad
    assert all(c['watertight'] and c['solid_valid'] and c['solids'] == 1 for c in checks.values())


if __name__ == '__main__':
    main()
