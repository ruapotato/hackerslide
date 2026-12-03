"""HACK TABLET (version 1 of the handheld, decision 0011): the kit case cut down to a phone-like slab.  The 3.5" screen
fills the front; one layer behind it holds the Teensy 4.1 (turned over, along the long axis, micro-USB out the top wall)
and, beside it, a flat LiPo pouch.  Below the Teensy, in its strip: the Adafruit #6092 charger, raised so the
microSD card (in the Teensy's own socket, facing the back) slides out under it.  The bottom row (headphone jack,
optional Grove socket, the Pololu in the 'pololu' power option) sits below the cell, which is shortened to clear it
(CHIN=0; CHIN=None keeps the full cell and grows a chin instead); the power switch is in the top wall beside the USB.

Opening (for the card): screen down, 3 screws out of the back, lift the back off.  The Teensy and the charger stay in
the front on foam pads to the screen's back; the card's way out is checked clear of everything left in the front.

  VENV/bin/python hack_tablet.py [--out DIR] [--stl DIR] [--set NAME=VALUE ...]   (also: kit_case.py --variant tablet ...)

    DIR (default mechanical/kit_case_tablet/): stack.json (every number the renders use, plus the thickness table and
        the power-option table) and scene/*.stl (the modules as boxes, for the collision check and the renders)
    --stl DIR (default /var/tmp/hackerslide-agent/render/hack-tablet/stl): the two shells ORIENTED FOR PRINTING (front
        shell face down, back shell back down), each checked watertight; copied to DIR/stl as well
    --set POWER="'pololu'" (or GROVE_PORT=None, PSRAM=False, SD_REMOVED=True, CHIN=..., ...): another variant

Frame as kit_case.py: x across (0 = left wall's outer face), y up the device (0 = bottom), z thickness (0 = back,
T = front face).  Module sizes are named parameters from published drawings or estimates (EST); correct them after
measuring and run again: the body, the chin, the layer, the cell and every opening follow.

Thickness, from the back: FLOOR + the LAYER (the deepest of: the Teensy as it lies, the jack, the charger stack (socket
board in a floor pocket, socket, flex, charger), the cell + swell) + AIR + the screen's back parts (its microSD socket,
or what is left once it is taken off) + screen PCB + glass stack + SKIN.  The Grove socket stands taller than the layer
but sits in a floor pocket under the screen's bare bottom edge.

Power ('6092'): Teensy VUSB pad -> #6092 VU; #6092 3V -> Teensy 3.3V pin (VIN-VUSB pads cut, VIN open); #6092 EN ->
slide switch -> GND is the power switch; cell -> BAT; 1M/1M divider BAT -> A0.  ('pololu'): #6092 buck held off, its
load output -> Pololu #5719 set to 3.7 V -> Teensy VIN (VIN-VUSB cut); the switch then on the Pololu's EN.

microSD extender (SDX_EXT=True, off since 2026-12-02): a one-piece FPC (card-shaped plug, ~6.5 mm flex, push-push
socket on a 21.5 x 18.1 board) bringing the card to a right-wall slot; it needs CHIN=None.

Audio: the Teensy's MQS output (pins 10 and 12) through an RC filter to a Same Sky SJ-3523-SMT jack (published drawing:
6.0 x 5.0 x 14.5 with its nose, nose 5.0 dia).  It is the thinnest orderable route: the UDA1334A breakout (#3678,
40 x 25 x 7.1) or a PCM5102A board with its own jack would each make the layer ~7 mm and do not fit the strip.

Fastening: three of the screen PCB's four holes (the two on the left, the bottom right) take M2 x 10 screws from the
back through back-shell posts and the PCB into M2 x 3 brass heat-set inserts in front-shell posts; that clamps
everything and is all that opening undoes.  The top-right hole is over the Teensy's USB end, where no post can stand:
no screw there, and a hook ridge along the right wall, run into the top-right corner, keeps the back shell's lip in the
front shell (hook in on the right, swing shut, screw).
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
    HOOK=(0.4, 0.5, 40.0, 6.5),        # right-wall hook ridge: depth, height, from y, to (body length - this): into the
                                       # top-right corner, which has no screw (the Teensy's USB end is under that hole)
    FOAM=True,                         # foam pads from the Teensy (on its PSRAM) and the charger to the screen's back, so
                                       # both stay put with the back shell off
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
    # --- power: Adafruit #6092 (bq25185 charger + TPS62569 3.3 V buck).  Board 29.21 x 19.05 from Adafruit's PCB file
    #     (github adafruit/Adafruit-bq25185-with-3.3V-Buck-PCB, CC BY-SA 3.0; the shop's 30.2 includes the USB-C
    #     overhang).  USB-C, terminal blocks and JST taken off.  Wired: Teensy VUSB pad -> VU; 3V -> Teensy 3.3V (VIN-VUSB
    #     pads cut, VIN open); EN -> slide switch -> GND (the power switch); cell -> BAT; 1M/1M divider BAT -> A0.
    POWER='6092',                     # '6092' (its buck feeds 3.3V) or 'pololu' (#6092 buck off, Pololu #5719 at 3.7 V -> VIN)
    CHG_W=19.05, CHG_L=29.21,
    CHG_PCB=1.6,                      # EST: Adafruit's usual 1.6 mm (the .brd does not say)
    CHG_PARTS=1.45,                   # tallest left on top: TLV62569 SOT-23-5 (DBV, 1.45 max); 0805 22 uF ~1.25; L1 252012 1.2
    CHG_UNDER=0.2,                    # EST: solder left where the through-hole USB-C / terminal-block legs came out
    CHG_CLR=0.15,
    POLOLU=(16.5, 10.9, 4.0),         # Pololu #5719 (buck-boost, set 3.7 V): as given, 'pololu' option only
    SWITCH_SLOT=(8.5, 3.6),           # top-wall slot for a sub-miniature slide switch (EN to GND)
    SWITCH_BODY=(8.6, 3.5, 3.6),      # EST: along the wall, inward, high
    # --- the Teensy's own microSD card (the extender's plug has the same outline)
    TF_CARD=(15.0, 11.0, 0.8),        # microSD outline 15 x 11 (SD spec), 0.8 as drawn
    TF_OUT=2.5,                       # EST: a latched card's end beyond the Teensy's socket end
    TF_Z=(0.45, 1.25),                # EST: card faces from the PCB face inside a 1.85 socket
    TF_EJECT=4.0,                     # EST: how far a push-push socket throws the card out when released
    # --- microSD extender (SDX_EXT=True; dropped 2026-12-02, the card stays in the Teensy): one-piece FPC, card-shaped plug in the Teensy's socket, flex, push-push socket on a small board
    #     (the 10 cm FPC type, e.g. Amazon B0D7YZ5PG3: listing drawing 100 overall, socket board 21.5 x 18.1, 2 mm holes).
    #     Socket board on the right wall (card in and out there), under the charger; flex folded under the charger.
    SDX_EXT=False,
    SDX_LEN=100.0,                    # overall, plug tip to board edge (listing)
    SDX_BOARD=(18.1, 21.5),           # along the card, across (listing)
    SDX_BOARD_T=0.6,                  # EST (FPC + stiffener)
    SDX_SOCKET=(15.0, 14.5, 1.85),    # EST: push-push microSD socket along the card, across, high
    SDX_MOUTH_IN=0.3,                 # EST: socket mouth in from the board edge
    SDX_CARD_OUT=2.0,                 # EST: a latched card's end beyond the socket mouth
    SDX_FLEX_W=6.5, SDX_FLEX_T=0.15,  # EST: scaled from the listing photo / typical single-layer FPC
    SDX_NOTCH=(1.0, 20.0),            # finger scoop round the slot: depth, radius
    # --- jack: Same Sky SJ-3523-SMT (drawing 04/15/2025): body 6 wide x 5 high x 12 long + nose 5.0 dia x 2.5
    JACK_W=6.0, JACK_H=5.0, JACK_L=12.0, JACK_NOSE_D=5.0, JACK_NOSE_L=2.5, JACK_CZ=2.5,
    # --- optional Grove socket for a CardKB (M5Stack's HY2.0-4P right-angle socket: 10.1 x 11.8 x 6.5, EST reading)
    GROVE_PORT='socket',              # 'socket' (bottom wall) or None
    GROVE_W=10.1, GROVE_D=11.8, GROVE_H=6.5, GROVE_MOUTH=(9.0, 5.0),   # mouth: EST, the plug's outline + clearance
    # --- chin: extra length below the screen for the bottom row (jack, Grove, Pololu).  0: no chin, the cell is shortened
    #     to clear the row instead; None: the least chin that keeps the full-length cell
    CHIN=0.0,
    # --- cell: flat LiPo pouch beside the Teensy
    CELL_T=None,                      # None: the thickest CELL_STEP that fits the layer the other parts set
    CELL_SWELL=0.4, CELL_TOP_AIR=0.2, CELL_STEP=0.5, CELL_EDGE=0.3, PCM_L=4.0,
    MAH_PER_CC=105.0,                 # EST (Adafruit's cells: 420 mAh 3.5x35x55 = 62/cc; 1200 mAh 5x34x62 = 114/cc)
)
STD_POCKET_PARTS = ('usb', 'sd', 'jack', 'grove')


def layout(p, chin=None):
    g = dict(p)
    W, CLR, F = p['WALL'], p['CLR'], p['FLOOR']
    if chin is None:
        chin = p['CHIN'] if p['CHIN'] is not None else _least_chin(p)
    g['CHIN'] = E = round(chin, 2)
    g['BODY_W'] = BW = round(2 * W + 2 * CLR + p['SCR_W'], 2)
    g['BODY_H'] = BH = round(2 * W + 2 * CLR + p['SCR_H'] + E, 2)
    g['SCR_X0'] = W + CLR
    g['SCR_Y0'] = W + CLR + E                               # the chin is below the screen
    g['SCR_Y1'] = g['SCR_Y0'] + p['SCR_H']
    g['SCR_CX'] = g['SCR_X0'] + p['SCR_W'] / 2
    g['SCR_CY'] = (g['SCR_Y0'] + g['SCR_Y1']) / 2
    far = g['SCR_Y0']
    g['GLASS'] = [g['SCR_X0'], far + p['SCR_GLASS_FROM_FAR'], g['SCR_X0'] + p['SCR_W'], far + p['SCR_GLASS_FROM_FAR'] + p['SCR_GLASS_L']]
    aa_c = far + p['SCR_AA_FROM_FAR'] + p['SCR_AA_H'] / 2
    g['AA'] = [g['SCR_CX'] - p['SCR_AA_W'] / 2, aa_c - p['SCR_AA_H'] / 2, g['SCR_CX'] + p['SCR_AA_W'] / 2, aa_c + p['SCR_AA_H'] / 2]
    m = p['WINDOW_MARGIN']
    g['WINDOW'] = [g['SCR_CX'] - p['SCR_VA_W'] / 2 - m, aa_c - p['SCR_VA_H'] / 2 - m, g['SCR_CX'] + p['SCR_VA_W'] / 2 + m, aa_c + p['SCR_VA_H'] / 2 + m]
    hx, hy = p['SCR_HOLES']
    g['SCR_HOLE_XY'] = [(g['SCR_CX'] + i * hx / 2, g['SCR_CY'] + j * hy / 2) for i in (-1, 1) for j in (-1, 1)]
    g['HOLE_TR'] = 3                                        # index of the top-right hole (over the Teensy's USB end)
    g['SCR_PADS'] = [(g['SCR_CX'] + (i - (p['SCR_PINS'] - 1) / 2) * p['SCR_PITCH'], g['SCR_Y1'] - p['SCR_HEADER_FROM_END']) for i in range(p['SCR_PINS'])]
    g['HOOK_Y'] = [p['HOOK'][2] + E, BH - p['HOOK'][3]]
    r = p['BOSS_D'] / 2
    bl, tl, br = g['SCR_HOLE_XY'][0], g['SCR_HOLE_XY'][1], g['SCR_HOLE_XY'][2]
    # ---- the strip right of the cell: Teensy above; the charger over the microSD socket board below it
    sdd, sdw = p['SDX_BOARD']
    g['STRIP_W'] = max(T41['W'] + 2 * CLR, p['CHG_W'] + 2 * p['CHG_CLR'], sdd + CLR)
    g['STRIP_X0'] = BW - W - g['STRIP_W']
    g['T41_CX'] = BW - W - CLR - T41['W'] / 2               # Teensy, turned over: body x = CX - ty, body y = CY - tx
    g['T41_CY'] = BH - p['USB_INSET'] + USB_FACE
    g['T41_Y0'] = g['T41_CY'] - SD_END                      # its microSD socket's end (the extender plug goes in here)
    pk = p['POCKET']
    below = max(T41['usb']['h'] - pk, T41['sd']['h'] - pk, T41['button']['h'], T41['mcu']['h'], max(c['h'] for c in T41['chips']), T41['crystal']['h'])
    g['Z_T41_LO'] = F + below
    g['Z_T41_HI'] = g['Z_T41_LO'] + T41['T']
    g['Z_T41_TOP'] = g['Z_T41_HI'] + (p['PSRAM_H'] if p['PSRAM'] else 0.0)
    g['Z_USB'] = [g['Z_T41_LO'] - T41['usb']['h'], g['Z_T41_LO']]
    # the card in the Teensy's socket (turned over: it faces the back), the part outside the socket; the way it comes out
    pl, pw, pt = p['TF_CARD']
    c0, c1 = p['TF_Z']
    g['PLUG'] = [g['T41_CX'] - pw / 2, g['T41_Y0'] - p['TF_OUT'], g['T41_CX'] + pw / 2, g['T41_Y0']]
    g['Z_PLUG'] = [g['Z_T41_LO'] - c1, g['Z_T41_LO'] - c0]
    g['CARD_PATH'] = [g['PLUG'][0] - 0.2, g['T41_Y0'] - p['TF_OUT'] - pl - 0.5, g['PLUG'][2] + 0.2, g['T41_Y0'] - 0.02,
                      g['Z_PLUG'][0] - 0.1, g['Z_PLUG'][1] + 0.1]
    y0 = br[1] + r + 0.3
    if not p['SDX_EXT']:
        g['SDX'] = None
        g['CHG_T'] = round(p['CHG_PCB'] + p['CHG_PARTS'] + p['CHG_UNDER'], 2)
        cx1 = BW - W - p['CHG_CLR']
        g['CHG'] = [cx1 - p['CHG_W'], y0, cx1, y0 + p['CHG_L']]
        g['Z_CHG'] = round(g['CARD_PATH'][5] + 0.1, 2)         # raised: the card slides out under it
    else:
        _extender(p, g, y0, sdd, sdw, pl, pw, c0)
    _after_strip(p, g, W, F, pk, BW, BH, E, r, bl, tl)
    return g


def _extender(p, g, y0, sdd, sdw, pl, pw, c0):
    W, F, pk, BW = p['WALL'], p['FLOOR'], p['POCKET'], g['BODY_W']
    # socket board: on the right wall above the bottom-right post, in a floor pocket; slot in the right wall
    g['SDX'] = [BW - W - sdd, y0, BW - W, y0 + sdw]
    g['Z_SDX'] = F - pk
    zs = g['Z_SDX'] + p['SDX_BOARD_T']
    sl_, sw_, sh_ = p['SDX_SOCKET']
    mouth = BW - W - p['SDX_MOUTH_IN']
    yc = y0 + sdw / 2
    g['SDX_SOCK'] = [mouth - sl_, yc - sw_ / 2, mouth, yc + sw_ / 2]
    g['Z_SDX_SOCK'] = [zs, zs + sh_]
    g['SDX_CARD'] = [mouth + p['SDX_CARD_OUT'] - pl, yc - pw / 2, mouth + p['SDX_CARD_OUT'], yc + pw / 2]   # a latched card
    g['Z_SDX_CARD'] = [zs + c0, zs + c0 + 0.7]
    g['SDX_CARD_END_IN'] = round(BW - g['SDX_CARD'][2], 2)   # how far a latched card's end sits inside the outer face
    # flex: off the board's inner edge, folded up and back over the socket, turned (45-degree crease) up the device,
    # the rest of its length laid in a zigzag pack under the charger, into the plug's end
    fw, ft = p['SDX_FLEX_W'], p['SDX_FLEX_T']
    zf0 = g['Z_SDX_SOCK'][1] + 0.05
    zf1 = zf0 + 2 * ft + 0.05
    fx = g['T41_CX']
    g['FLEX_FOLD'] = [g['SDX'][0] - 1.1, yc - fw / 2, g['SDX'][0], yc + fw / 2, g['Z_SDX'], zf1]
    g['FLEX_RUN_X'] = [g['SDX'][0], yc - fw / 2, fx + fw / 2, yc + fw / 2, zf0, zf1]
    g['FLEX_RUN_Y'] = [fx - fw / 2, yc - fw / 2, fx + fw / 2, g['SDX'][3] + 0.2, zf0, zf1]
    g['FLEX_PACK'] = [fx - fw / 2 - 0.1, g['SDX'][3] + 0.2, fx + fw / 2 + 0.1, g['PLUG'][1] - 0.05, F - pk + 0.05, zf1]   # in a floor pocket
    route = 1.1 + 3.2 + (fx - g['SDX'][0]) + (g['SDX'][3] + 0.2 - yc)
    free = p['SDX_LEN'] - pl - sdd
    pack_l = g['FLEX_PACK'][3] - g['FLEX_PACK'][1]
    g['FLEX_FREE'] = round(free, 1)
    g['FLEX_ROUTE'] = round(route, 1)
    g['FLEX_PACK_LAYERS'] = max(1, math.ceil((free - route) / max(pack_l - 1.0, 1.0)))
    g['FLEX_PACK_H'] = round(g['FLEX_PACK_LAYERS'] * (ft + 0.12), 2)
    # charger over the socket board (and the flex, and the plug)
    g['CHG_T'] = round(p['CHG_PCB'] + p['CHG_PARTS'] + p['CHG_UNDER'], 2)
    cx1 = BW - W - p['CHG_CLR']
    g['CHG'] = [cx1 - p['CHG_W'], y0, cx1, y0 + p['CHG_L']]
    g['Z_CHG'] = round(max(zf1 + 0.1, g['Z_PLUG'][1] + 0.15), 2)


def _after_strip(p, g, W, F, pk, BW, BH, E, r, bl, tl):
    # ---- the bottom row (below the cell and the socket board): jack, Grove socket, Pololu
    g['ROW'] = row = _bottom_row(p, g)
    g['JACK'] = row['jack']
    g['Z_JACK'] = F - pk
    g['GROVE'] = row.get('grove')
    g['Z_GROVE'] = F - pk
    g['POL'] = row.get('pololu')
    g['Z_POL'] = F
    # ---- switch: top wall, left of the Teensy
    swl, swd, swh = p['SWITCH_BODY']
    sx1 = g['STRIP_X0'] - 1.0
    g['SWITCH'] = [sx1 - swl, BH - W - swd, sx1, BH - W]
    g['Z_SWITCH'] = [F, F + swh]
    # ---- the layer: deepest non-cell part sets it, the cell is chosen to match (or given)
    deep = {'Teensy': g['Z_T41_TOP'] - F, 'jack': g['Z_JACK'] + p['JACK_H'] - F, 'charger stack': g['Z_CHG'] + g['CHG_T'] - F,
            'switch': swh}
    if g['POL']:
        deep['Pololu'] = p['POLOLU'][2]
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
    g['T'] = round(g['Z_SKIN'] + p['SKIN'], 2)
    # ---- cell: left of the strip, between the left posts
    cx0 = W + p['CELL_EDGE']
    cx1 = g['STRIP_X0'] - p['CELL_EDGE']
    yl0, yl1 = max(bl[1] + r + 0.3, row['cell_y1']), tl[1] - r - 0.3     # (above the bottom row when there is no chin)
    g['CELL_WD'] = math.floor(cx1 - cx0 + 1e-9)
    g['CELL_L'] = math.floor(yl1 - yl0 + 1e-9)
    ycl = (yl0 + yl1) / 2
    g['CELL'] = [cx0, ycl - g['CELL_L'] / 2, cx0 + g['CELL_WD'], ycl + g['CELL_L'] / 2]
    vol = g['CELL_T'] * g['CELL_WD'] * (g['CELL_L'] - p['PCM_L']) / 1000
    g['CELL_CC'] = round(vol, 2)
    g['CELL_MAH'] = int(round(vol * p['MAH_PER_CC'], -1))
    # ---- split plane through the micro-USB mouth; screws
    g['Z_SPLIT'] = round(sum(g['Z_USB']) / 2, 2)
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


def _row_items(p):
    """the bottom row's parts: name -> list of (width along the wall, y1 from the wall's outer face, gap behind)"""
    W = p['WALL']
    it = {'jack': [(p['JACK_W'], 0.2 + p['JACK_NOSE_L'] + p['JACK_L'], 0.15 + 0.3)]}
    if p['GROVE_PORT']:
        it['grove'] = [(p['GROVE_W'], W + p['GROVE_D'], 0.15 + 0.3)]
    if p['POWER'] == 'pololu':
        l, w, _ = p['POLOLU']
        it['pololu'] = [(l, W + 0.3 + w, 0.3), (w, W + 0.3 + l, 0.3)]
    return it


def _bottom_row(p, g):
    """place the row right to left from the bottom-right post along the bottom wall; returns rects + the chin each needs"""
    import itertools
    W, r = p['WALL'], p['BOSS_D'] / 2
    bl, br = g['SCR_HOLE_XY'][0], g['SCR_HOLE_XY'][2]
    xa, xb = bl[0] + r + 0.3, br[0] - r - 0.3             # between the bottom posts
    low = g['SDX'] or g['CHG']                            # what stands in the strip above the row
    sdx_x0 = low[0] - 0.3
    lim_cell = bl[1] + r + 0.3 + 0.45 - 0.1                # cell's lower edge (rounded length centred) less a hair
    lim_sdx = low[1]
    fixed = p['CHIN'] is not None                         # fixed chin: the cell gives way; else the chin grows
    items = _row_items(p)
    best = None
    for order in itertools.permutations(items):
        for pick in itertools.product(*[range(len(items[n])) for n in order], *[(0, 1)] * len(order)):
            x = xb
            out, need, nc, ns = {}, 0.0, 0.0, -1e9
            ok = True
            for i, (n, k) in enumerate(zip(order, pick)):
                w, y1, gap = items[n][k]
                if pick[len(order) + i]:
                    x = min(x, sdx_x0)                      # shifted left, clear of the socket board
                x0 = x - w
                if x0 < xa - 1e-9:
                    ok = False
                    break
                if x > sdx_x0:
                    ns = max(ns, y1 + gap - lim_sdx)
                    need = max(need, y1 + gap - lim_sdx)
                else:
                    nc = max(nc, y1 + gap)
                    need = max(need, y1 + gap - lim_cell)
                out[n] = [x0, (0.2 + p['JACK_NOSE_L']) if n == 'jack' else (W if n == 'grove' else W + 0.3), x, y1]
                x = x0 - 0.4
            key = (max(ns, 0.0), nc) if fixed else (need, 0.0)
            if ok and (best is None or key < best[0]):
                best = (key, out, need, nc, ns)
    assert best, 'the bottom row does not fit between the posts'
    out = best[1]
    out['need'] = round(best[2], 3)
    out['cell_y1'] = round(best[3], 3)
    assert not fixed or best[4] <= 1e-6, 'a bottom-row part runs into the charger: give a chin (CHIN=None)'
    return out


def _least_chin(p):
    g0 = layout(p, chin=0.0)
    return max(0.0, math.ceil(g0['ROW']['need'] * 10 - 1e-6) / 10)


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


def pololu():
    x0, y0, x1, y1 = G['POL']
    return box(x0, y0, G['Z_POL'] + 0.01, x1, y1, G['Z_POL'] + G['POLOLU'][2], 0.3)


def sd_board():
    """the extender's socket board, its push-push socket and a latched card"""
    g = G
    x0, y0, x1, y1 = g['SDX']
    z0 = g['Z_SDX']
    s = box(x0, y0, z0 + 0.01, x1 - 0.01, y1, z0 + g['SDX_BOARD_T'], 0.5)
    a = g['SDX_SOCK']
    s = s.union(box(a[0], a[1], g['Z_SDX_SOCK'][0] - 0.01, a[2], a[3], g['Z_SDX_SOCK'][1]))
    c = g['SDX_CARD']
    return s.union(box(c[0], c[1], g['Z_SDX_CARD'][0], c[2], c[3], g['Z_SDX_CARD'][1], 0.4))


def card():
    """the microSD card's end outside the Teensy's socket (or the extender's plug)"""
    x0, y0, x1, y1 = G['PLUG']
    return box(x0, y0, G['Z_PLUG'][0], x1, y1 - 0.02, G['Z_PLUG'][1], 0.3)


def pad_rects():
    """foam pads to the screen's back: on the Teensy's PSRAM (or its bare face), on the charger"""
    g = G
    ps = T41['psram'][0]
    tr = trect(ps['x'], ps['y'], ps['l'] - 0.6, ps['w'] - 0.6)
    q = g['CHG']
    cx, cy = (q[0] + q[2]) / 2 + 2, (q[1] + q[3]) / 2
    return [(tr, g['Z_T41_TOP'] if g['PSRAM'] else g['Z_T41_HI']), ((cx - 4, cy - 5, cx + 4, cy + 5), g['Z_CHG'] + g['CHG_T'])]


def pads():
    s = None
    for (x0, y0, x1, y1), z0 in pad_rects():
        b = box(x0, y0, z0 + 0.01, x1, y1, G['Z_SCR_PCB_BACK'] - 0.01, 0.5)
        s = b if s is None else s.union(b)
    return s


def flex():
    g = G
    s = None
    for k in ('FLEX_FOLD', 'FLEX_RUN_X', 'FLEX_RUN_Y', 'FLEX_PACK'):
        x0, y0, x1, y1, z0, z1 = g[k]
        b = box(x0, y0, z0 + 0.01, x1, y1, z1)
        s = b if s is None else s.union(b)
    return s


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
    sx = (g['SWITCH'][0] + g['SWITCH'][2]) / 2
    sz = sum(g['Z_SWITCH']) / 2
    s = s.union(box(sx - sl / 2, BH - W - 1, sz - sh / 2 + 0.6, sx + sl / 2, BH + 1, sz + sh / 2 - 0.6, 0.5))     # switch lever slot (top wall)
    jx = (g['JACK'][0] + g['JACK'][2]) / 2
    s = s.union(cq.Workplane('XZ').circle(g['JACK_NOSE_D'] / 2 + 0.2).extrude(W + 2).translate((jx, W + 1, g['Z_JACK'] + g['JACK_CZ'])))
    if g['GROVE']:
        mw, mh = g['GROVE_MOUTH']
        gx = (g['GROVE'][0] + g['GROVE'][2]) / 2
        gz = g['Z_GROVE'] + g['GROVE_H'] / 2
        s = s.union(box(gx - mw / 2, -1, gz - mh / 2, gx + mw / 2, W + 1, gz + mh / 2, 0.4))                # Grove mouth (bottom wall)
    if not g['SDX']:
        return s
    # microSD slot (right wall) and a finger scoop round it
    c = g['SDX_CARD']
    yc = (c[1] + c[3]) / 2
    zc = sum(g['Z_SDX_CARD']) / 2
    hw = (c[3] - c[1]) / 2 + 0.6
    s = s.union(box(BW - W - 1, yc - hw, zc - 0.9, BW + 1, yc + hw, zc + 0.9, 0.4))
    d, R = g['SDX_NOTCH']
    s = s.union(cyl(BW + R - d, yc, max(zc - 2.4, 0.35), zc + 2.4, 2 * R))
    return s


def hook(clr):
    """the right-wall hook ridge (clr = 0: the ridge on the back lip; > 0: the groove it hooks into)"""
    g = G
    d, h = g['HOOK'][:2]
    y0, y1 = g['HOOK_Y']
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
    for i, (x, y) in enumerate(g['SCR_HOLE_XY']):   # onto the screen PCB's front face, insert from below (none at top right)
        p = cyl(x, y, g['Z_SCR_PCB_FRONT'], g['Z_SKIN'] + 0.1, g['BOSS_D'])
        if i != g['HOLE_TR']:
            p = p.cut(cyl(x, y, g['Z_SCR_PCB_FRONT'] - 1, g['Z_SCR_PCB_FRONT'] + g['INSERT_L'] + 0.3, g['INSERT_D']))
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
    row = [v for k, v in g['ROW'].items() if isinstance(v, list)]
    for (ax, ay, sx, sy) in [(cx0, cy0, 1, 1), (cx1, cy0, -1, 1), (cx0, cy1, 1, -1), (cx1, cy1, -1, -1)]:
        ex, ey = ax - sx * 0.3, ay - sy * 0.3
        if sy == 1 and any(min(ex, ex + sx * 8) < q[2] + 0.2 and max(ex, ex + sx * 8) > q[0] - 0.2 for q in row):
            continue                                     # a bottom-row part stands there (it stops the cell instead)
        if sx == 1:                                      # (none up its right side: the jack and the Teensy's guide are there)
            add.append(box(min(ex, ex - sx * 0.8), min(ey, ey + sy * 8), F - 0.1, max(ex, ex - sx * 0.8), max(ey, ey + sy * 8), h))
        add.append(box(min(ex - sx * 0.8, ex + sx * 8), min(ey, ey - sy * 0.8), F - 0.1, min(max(ex - sx * 0.8, ex + sx * 8), cx1), max(ey, ey - sy * 0.8), h))
    # Teensy (resting on its sockets and button in the pockets, foam tape): a guide on its cell side and a stop at its
    # microSD end (takes the plug's push)
    tx0, ty0, tx1, ty1 = trect(0, 0, T41['L'], T41['W'])
    add.append(box(tx0 - 0.95, ty0 + 20, F - 0.1, tx0 - 0.15, ty0 + 34, g['Z_T41_HI'] - 0.3))
    pl = g['PLUG']                                       # (in two, either side of the extender's plug)
    add.append(box(tx0 + 1, g['T41_Y0'] - 1.1, F - 0.1, pl[0] - 0.4, g['T41_Y0'] - 0.15, g['Z_T41_LO'] + 0.6))
    add.append(box(pl[2] + 0.4, g['T41_Y0'] - 1.1, F - 0.1, tx1 - 1, g['T41_Y0'] - 0.15, g['Z_T41_LO'] + 0.6))
    # charger posts (it lies over the socket board on foam tape): two at its Teensy end, one by its cell-side corner
    qx0, qy0, qx1, qy1 = g['CHG']
    zq = g['Z_CHG'] - 0.02
    add.append(box(qx0 + 0.15, qy1 - 3.5, F - 0.1, qx0 + 3.2, qy1 - 0.5, zq))
    add.append(box(pl[2] + 0.35, qy1 - 3.5, F - 0.1, qx1 - 0.15, qy1 - 0.5, zq))
    if g['SDX']:
        add.append(box(qx0 + 0.05, qy0 + 0.4, F - 0.1, g['SDX'][0] - 0.3, qy0 + 4.0, zq))
    else:                                                 # two more at its bottom end, clear of the card's way out
        add.append(box(qx0 + 0.15, qy0 + 0.5, F - 0.1, qx0 + 3.2, qy0 + 3.5, zq))
        add.append(box(qx1 - 3.2, qy0 + 0.5, F - 0.1, qx1 - 0.15, qy0 + 3.5, zq))
    # jack and Grove: held by their floor pockets (1 mm deep, the plug's push goes into the pocket's back edge)
    jx0, jy0, jx1, jy1 = g['JACK']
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
        gx0, gy0, gx1, gy1 = g['GROVE']
        pockets.append(box(gx0 - 0.15, W - 0.01, F - pk, gx1 + 0.15, gy1 + 0.15, F + 0.1))
    if g['SDX']:
        _extender_pockets(g, pockets, F, pk, BW, W)
    for pkt in pockets:
        s = s.cut(pkt)
    bx, by = t2b(T41['button']['x'], T41['button']['y'])
    s = s.cut(cyl(bx, by, -1, F + 1, g['PROG_HOLE_D']))
    for x, y in screwed:
        s = s.cut(cyl(x, y, -1, g['T'], g['SCREW_D'])).cut(cyl(x, y, -1, g['HEAD_DEPTH'], g['HEAD_D']))
    return s.cut(openings()).union(hook(0.0))


def _extender_pockets(g, pockets, F, pk, BW, W):
    sx0, sy0, sx1, sy1 = g['SDX']                      # socket board (+ the flex's fold off its inner edge) and the flex pack
    pockets.append(box(sx0 - 0.15, sy0 - 0.15, F - pk, BW - W + 0.01, sy1 + 0.15, F + 0.1))
    ff = g['FLEX_FOLD']
    pockets.append(box(ff[0] - 0.15, ff[1] - 0.2, F - pk, sx0, ff[3] + 0.2, F + 0.1))
    fp = g['FLEX_PACK']
    pockets.append(box(fp[0] - 0.15, sy1 + 0.1, F - pk, fp[2] + 0.15, fp[3] + 0.1, F + 0.1))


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
                rows.append(dict(psram=psram, screen_sd_removed=sd, grove=grove or 'none', T=a['T'], H=a['BODY_H'], layer=a['LAYER'],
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


def opening():
    g = G
    cp = g['CARD_PATH']
    return dict(
        screws=f"3 x M2 x {g['SCREW_L']} socket head from the back (counterbores {g['HEAD_DEPTH']} deep) into M2 x 3 brass "
               "heat-set inserts in the front shell's posts, through the screen's holes; none at the top right",
        top_right='the right-wall hook ridge runs from y %.1f into the top-right corner (y %.1f); hook the back in on the right, '
                  'swing it shut, screw' % tuple(g['HOOK_Y']),
        steps='screen down; 3 screws out; lift the back off from the left; nothing else is undone',
        stays='Teensy and charger on foam pads to the screen\'s back, the cell on its leads, the rest on wires',
        card="the card faces you in the Teensy's socket (Teensy turned over); push its end (y %.1f) to release, it slides out "
             "toward the bottom under the charger (raised to z %.2f), clear way x %.1f-%.1f, y %.1f-%.1f, z %.2f-%.2f"
             % (g['PLUG'][1], g['Z_CHG'], cp[0], cp[2], cp[1], cp[3], cp[4], cp[5]))


def power_options():
    out = {}
    for pw in ('6092', 'pololu'):
        for grove in ('socket', None):
            a = variant(POWER=pw, GROVE_PORT=grove)
            out[f'{pw}/grove={grove or "none"}'] = dict(body=[a['BODY_W'], a['BODY_H'], a['T']], chin=a['CHIN'],
                                                        cell=f"{a['CELL_T']:g} x {a['CELL_WD']} x {a['CELL_L']}", mAh=a['CELL_MAH'],
                                                        pololu=[round(v, 2) for v in a['POL']] if a['POL'] else None)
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
                chin=dict(mm=g['CHIN'], set_by='the bottom row (%s) below the cell and the socket board' % ', '.join(k for k in g['ROW'] if k != 'need')),
                charger=dict(at=[round(v, 2) for v in g['CHG']], z=[g['Z_CHG'], round(g['Z_CHG'] + g['CHG_T'], 2)], t=g['CHG_T'],
                             t_parts=dict(pcb=(g['CHG_PCB'], 'EST'), parts=(g['CHG_PARTS'], 'SOT-23-5 max, datasheet'), under=(g['CHG_UNDER'], 'EST')),
                             power=g['POWER']),
                pololu=[round(v, 2) for v in g['POL']] if g['POL'] else None,
                power_options=power_options(),
                opening=opening(),
                sd_extender=None if not g['SDX'] else dict(board=[round(v, 2) for v in g['SDX']], z_board=g['Z_SDX'], socket_top=round(g['Z_SDX_SOCK'][1], 2),
                                 slot='right wall, y %.1f' % ((g['SDX_CARD'][1] + g['SDX_CARD'][3]) / 2),
                                 card_end_inside_face=g['SDX_CARD_END_IN'], plug=[round(v, 2) for v in g['PLUG']],
                                 z_plug=[round(v, 2) for v in g['Z_PLUG']], flex_free=g['FLEX_FREE'], flex_route=g['FLEX_ROUTE'],
                                 pack=dict(layers=g['FLEX_PACK_LAYERS'], h=g['FLEX_PACK_H'], at=[round(v, 2) for v in g['FLEX_PACK']])),
                switch=[round(v, 2) for v in g['SWITCH']], jack=[round(v, 2) for v in g['JACK']],
                grove=[round(v, 2) for v in g['GROVE']] if g['GROVE'] else None, z_split=g['Z_SPLIT'],
                screws=dict(back=f"3 x M2 x {g['SCREW_L']} from the back (counterbore {g['HEAD_DEPTH']} deep) into heat-set inserts",
                            inside='none', tip_z=g['SCREW_TIP'],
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
                 switch=switch(), jack=jack(), cell=cell(), card=card())
    if g['SDX']:
        parts.update(sd_board=sd_board(), flex=flex())
    if g['FOAM']:
        parts['pads'] = pads()
    if g['GROVE']:
        parts['grove'] = grove()
    if g['POL']:
        parts['pololu'] = pololu()
    assert g['T41_Y0'] >= g['CHG'][3] + 0.2, 'Teensy runs into the charger'
    assert g['CELL'][2] <= trect(0, 0, T41['L'], T41['W'])[0] - 0.2, 'cell runs into the Teensy'
    if g['SDX']:
        fp = g['FLEX_PACK']
        assert g['FLEX_PACK_H'] <= fp[5] - fp[4] - 0.05, 'the flex pack is too thick for its place'
    # with the back shell off, the card's way out of the Teensy's socket (and back in) must be clear of everything left
    cp = g['CARD_PATH']
    way = box(cp[0], cp[1], cp[4], cp[2], cp[3], cp[5])
    left = dict(parts, front_shell=parts['front_shell'].cut(box(-1, -1, -1, g['BODY_W'] + 1, g['BODY_H'] + 1, g['Z_SPLIT'])))
    card_way = [] if g['SDX'] else [n for n, sh in left.items() if n not in ('back_shell', 'card') and sh.intersect(way).vals()
                                    and sh.intersect(way).val().Volume() > 0.01]   # (with the extender the plug lives there)
    print('card way blocked by:', card_way or 'nothing')
    assert not card_way, card_way
    assert g['Z_CHG'] + g['CHG_T'] <= g['Z_SCR_BACK'] - g['AIR'] + 1e-6, 'charger stack above the layer'
    bad = collisions(parts)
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
