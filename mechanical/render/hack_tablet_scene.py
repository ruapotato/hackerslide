"""Blender scene: the HACK TABLET (a concept, branch kit-case) - the keyboardless kit case: screen in front, Teensy 4.1
(turned over) beside a flat cell in one layer behind it - for stills.

  blender -b --factory-startup -P hack_tablet_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: ht_hero ht_front ht_side ht_explode ht_xray ht_open ht_compare

The shells: the STLs and stack.json of mechanical/src/hack_tablet.py (mechanical/kit_case_tablet/).  The modules are
drawn from the same numbers: the Teensy and the panel as in kit_case_scene.py, plain placeholders (no maker's marks)
for the charger (#6092, parts as its PCB file places them), the Pololu option, the microSD extender, the jack, the Grove
socket and the slide switch, the cell and the wires.  ht_compare puts the
keyboard kit case (mechanical/kit_case/) and the 63 mm custom-board portrait design beside it.  Assets:
hack_tablet_assets.sh.  Screen: a frame of the Flick-style shell, composited (nothing is built).
"""
import json
import math
import os
import sys

os.environ.setdefault('KC_ASSETS', '/var/tmp/hackerslide-agent/render/hack-tablet/assets')

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S  # noqa: E402
import devkit_parts as D  # noqa: E402
import kit_case_scene as K  # noqa: E402

MODEL = os.path.join(HERE, '..', 'kit_case_tablet')
LAYER = ('teensy', 'cell', 'charger', 'jack', 'grove', 'switch', 'wires', 'sdx', 'pololu', 'card', 'pads')
EXPLODE = dict(back_shell=0, **{n: 30 for n in LAYER}, screen=62, front_shell=96)


def teensy(m, parent, g):
    """kit_case_scene's Teensy, turned over about its long axis: parts down, PSRAM up, USB still up the device"""
    root = K.teensy(m, parent, dict(g, Z_T41=g['Z_T41_HI']))
    root.rotation_euler = (math.pi, 0, math.radians(-90))
    root.location = (g['T41_CX'], g['T41_CY'], g['Z_T41_HI'])
    if not g['PSRAM']:
        for c in root.children:
            if c.name.startswith('teensy_psram'):
                c.hide_render = True
    return root


def pin(g, x, y):
    return g['T41_CX'] - y, g['T41_CY'] - x


# Adafruit #6092 (bq25185 + TPS62569), from its PCB file: 29.21 x 19.05, parts as placed there (board x -> body y,
# board y -> body x, the pad row VIN VU D- D+ G BAT 3V EN on the cell side); USB-C, terminal blocks and JST taken off.
CHG_PADS = (('VIN', 5.715), ('VU', 8.255), ('D-', 10.795), ('D+', 13.335), ('G', 15.748), ('BAT', 18.3515), ('3V', 20.955), ('EN', 23.495))
CHG_PARTS = (('ic2', 14.80, 7.75, 2.0, 2.0, 0.8, 'chip'), ('ic1', 19.94, 9.78, 3.0, 1.7, 1.45, 'chip'),
             ('l1', 19.94, 13.21, 2.5, 2.0, 1.2, 'steel'), ('c3', 20.07, 15.49, 2.0, 1.25, 1.25, 'kapton'),
             ('c5', 20.07, 17.40, 2.0, 1.25, 1.25, 'kapton'), ('c4', 19.11, 6.10, 1.25, 2.0, 1.25, 'kapton'),
             ('c8', 17.27, 6.10, 1.25, 2.0, 1.25, 'kapton'), ('c7', 13.91, 5.14, 2.0, 1.25, 1.25, 'kapton'),
             ('c6', 10.40, 5.18, 2.0, 1.25, 1.25, 'kapton'))


def chg_xy(g, bx, by):
    x0, y0 = g['CHG'][0], g['CHG'][1]
    return x0 + by, y0 + bx


def charger(m, parent, g):
    root = S.empty('charger', parent)
    x0, y0, x1, y1 = g['CHG']
    z = g['Z_CHG'] + g['CHG_UNDER']
    zt = z + g['CHG_PCB']
    S.cube('chg_pcb', x0, y0, z, x1, y1, zt, m.pcb_black, root, 0.3)
    for n, bx, by, l, w, h, mat in CHG_PARTS:
        cx, cy = chg_xy(g, bx, by)
        S.cube('chg_' + n, cx - w / 2, cy - l / 2, zt, cx + w / 2, cy + l / 2, zt + h, getattr(m, mat), root, 0.1)
    for i, (bx, by) in enumerate(((6.98, 18.29), (6.86, 15.68), (22.99, 14.54))):          # CHG, FAULT, 3V LEDs
        cx, cy = chg_xy(g, bx, by)
        S.cube('chg_led', cx - 0.4, cy - 0.8, zt, cx + 0.4, cy + 0.8, zt + 0.6, m.wires[('orange', 'red', 'green')[i]], root)
    for bx, by in ((26.67, 2.54), (26.67, 16.51), (2.54, 2.54), (2.54, 16.51)):
        cx, cy = chg_xy(g, bx, by)
        S.cube('chg_hole', cx - 1.4, cy - 1.4, zt, cx + 1.4, cy + 1.4, zt + 0.04, m.gold, root, 0.6)
    for name, bx in CHG_PADS:
        cx, cy = chg_xy(g, bx, 2.54)
        S.cube('chg_pad_' + name, cx - 0.85, cy - 0.85, zt, cx + 0.85, cy + 0.85, zt + 0.05, m.gold, root, 0.3)
    return root


def chg_pad(g, name):
    bx = dict(CHG_PADS)[name]
    x, y = chg_xy(g, bx, 2.54)
    return x, y, g['Z_CHG'] + g['CHG_UNDER'] + g['CHG_PCB'] + 0.05


def pololu(m, parent, g):
    root = S.empty('pololu', parent)
    if not g.get('POL'):
        return root
    x0, y0, x1, y1 = g['POL']
    z = g['Z_POL']
    S.cube('pol_pcb', x0, y0, z, x1, y1, z + 1.0, m.blue, root, 0.2)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    S.cube('pol_l', cx - 2.0, cy - 2.0, z + 1.0, cx + 2.0, cy + 2.0, z + g['POLOLU'][2], m.steel, root, 0.3)
    S.cube('pol_ic', x0 + 1.5, cy - 1.0, z + 1.0, x0 + 3.5, cy + 1.0, z + 1.8, m.chip, root, 0.1)
    return root


def sdx(m, parent, g):
    """the microSD extender: socket board (right wall), push-push socket, a latched card, the flex, the plug"""
    root = S.empty('sdx', parent)
    if not g.get('SDX'):
        return root
    orange = S.mat('ht_fpc', (0.75, 0.33, 0.04), 0.35, coat=0.4)
    x0, y0, x1, y1 = g['SDX']
    z0 = g['Z_SDX']
    S.cube('sdx_board', x0, y0, z0, x1, y1, z0 + g['SDX_BOARD_T'], orange, root, 0.4)
    for hx, hy in ((x0 + 1.6, y0 + 1.6), (x1 - 1.6, y0 + 1.6), (x0 + 1.6, y1 - 1.6), (x1 - 1.6, y1 - 1.6)):
        S.cube('sdx_hole', hx - 1.0, hy - 1.0, z0 + g['SDX_BOARD_T'], hx + 1.0, hy + 1.0, z0 + g['SDX_BOARD_T'] + 0.03, m.gold, root, 0.45)
    a = g['SDX_SOCK']
    zs0, zs1 = g['Z_SDX_SOCK']
    S.cube('sdx_socket', a[0], a[1], zs0, a[2], a[3], zs1, m.steel, root, 0.15)
    c = g['SDX_CARD']
    S.cube('sdx_card', a[2] - 0.5, c[1], g['Z_SDX_CARD'][0], c[2], c[3], g['Z_SDX_CARD'][1], m.black, root, 0.3)
    # flex: fold off the board's inner edge, run over the socket, up the device, the zigzag pack, into the plug
    for k in ('FLEX_RUN_X', 'FLEX_RUN_Y'):
        fx0, fy0, fx1, fy1, fz0, fz1 = g[k]
        zm = fz0 + 0.1
        S.cube('sdx_' + k.lower(), fx0, fy0, zm, fx1, fy1, zm + g['SDX_FLEX_T'], orange, root)
    fx0, fy0, fx1, fy1, fz0, fz1 = g['FLEX_FOLD']
    S.cube('sdx_fold', fx0 + 0.2, fy0, z0 + g['SDX_BOARD_T'] - 0.3, fx0 + 0.2 + g['SDX_FLEX_T'], fy1, fz1 - 0.15, orange, root)
    px0, py0, px1, py1, pz0, pz1 = g['FLEX_PACK']
    n = g['FLEX_PACK_LAYERS']
    zz = [pz0 + 0.05 + i * (pz1 - pz0 - 0.4) / max(n - 1, 1) for i in range(n)]
    for i, z in enumerate(zz):
        S.cube('sdx_pack', px0 + 0.1, py0 + 0.4, z, px1 - 0.1, py1 - 0.4, z + g['SDX_FLEX_T'], orange, root)
        yb = py1 - 0.4 if i % 2 == 0 else py0 + 0.4
        if i < n - 1:
            S.cube('sdx_bend', px0 + 0.1, yb - 0.2, z, px1 - 0.1, yb + 0.2, zz[i + 1] + g['SDX_FLEX_T'], orange, root, 0.15)
    p = g['PLUG']
    S.cube('sdx_plug', p[0], p[1], g['Z_PLUG'][0], p[2], p[3] - 0.05, g['Z_PLUG'][1], orange, root, 0.2)
    return root


def card(m, parent, g):
    """the microSD card in the Teensy's socket: the end that shows, and (hidden in the socket) the rest"""
    root = S.empty('card', parent)
    if g.get('SDX'):
        return root
    x0, y0, x1, y1 = g['PLUG']
    z0, z1 = g['Z_PLUG']
    S.cube('card_body', x0, y0, z0 + 0.05, x1, y0 + g['TF_CARD'][0], z1 - 0.05, S.mat('ht_card', (0.05, 0.12, 0.35), 0.4), root, 0.4)
    S.cube('card_label', x0 + 1.0, y0 + 0.8, z0 + 0.03, x1 - 1.0, y0 + 9.0, z0 + 0.06, m.accent, root, 0.2)
    return root


def pads(m, parent, g):
    root = S.empty('pads', parent)
    if not g.get('FOAM'):
        return root
    foam = S.mat('ht_foam', (0.30, 0.31, 0.33), 0.9)
    ps = D.TEENSY['psram'][0]
    cx, cy = pin(g, ps['x'], ps['y'])
    z0 = g['Z_T41_TOP'] if g['PSRAM'] else g['Z_T41_HI']
    S.cube('pad_teensy', cx - 2.3, cy - 2.3, z0, cx + 2.3, cy + 2.3, g['Z_SCR_PCB_BACK'] - 0.02, foam, root, 0.3)
    q = g['CHG']
    cx, cy = (q[0] + q[2]) / 2 + 2, (q[1] + q[3]) / 2
    S.cube('pad_chg', cx - 4, cy - 5, g['Z_CHG'] + g['CHG_T'] + 0.05, cx + 4, cy + 5, g['Z_SCR_PCB_BACK'] - 0.02, foam, root, 0.3)
    return root


def jack(m, parent, g):
    root = S.empty('jack', parent)
    x0, y0, x1, y1 = g['JACK']
    z = g['Z_JACK']
    S.cube('jack_body', x0, y0, z, x1, y1, z + g['JACK_H'], m.black, root, 0.3)
    cx = (x0 + x1) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=g['JACK_NOSE_D'] / 2, depth=g['JACK_NOSE_L'], vertices=32,
                                        location=(cx, y0 - g['JACK_NOSE_L'] / 2, z + g['JACK_CZ']), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object
    o.name = 'jack_nose'
    o.data.materials.append(m.black)
    o.parent = root
    for i in range(3):
        S.cube('jack_tab', x1, y0 + 2 + i * 3.5, z, x1 + 0.8, y0 + 3 + i * 3.5, z + 0.3, m.tin, root)
    return root


def grove(m, parent, g):
    root = S.empty('grove', parent)
    if not g['GROVE']:
        return root
    x0, y0, x1, y1 = g['GROVE']
    z = g['Z_GROVE']
    S.cube('grove_body', x0, y0, z, x1, y1, z + g['GROVE_H'], m.white, root, 0.3)
    S.cube('grove_mouth', x0 + 1.2, y0 - 0.02, z + 1.0, x1 - 1.2, y0 + 0.2, z + g['GROVE_H'] - 1.0, m.black, root)
    return root


def switch(m, parent, g):
    root = S.empty('switch', parent)
    x0, y0, x1, y1 = g['SWITCH']
    z0, z1 = g['Z_SWITCH']
    S.cube('sw_body', x0, y0, z0, x1, y1, z1, m.steel, root, 0.2)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    S.cube('sw_lever', cx - 1.0, y1, cz - 0.6, cx + 1.0, g['BODY_H'] - 0.3, cz + 0.6, m.black, root, 0.2)
    return root


def cell(m, parent, g):
    root = S.empty('cell', parent)
    x0, y0, x1, y1 = g['CELL']
    z0, z1 = g['FLOOR'] + 0.02, g['FLOOR'] + g['CELL_T']
    S.cube('cell_pouch', x0, y0 + g['PCM_L'], z0, x1, y1, z1, m.cell, root, 1.2)
    S.cube('cell_pcm', x0 + 6, y0, z0, x1 - 6, y0 + g['PCM_L'], z0 + 2.2, m.kapton, root, 0.3)
    return root


def wires(m, parent, g):
    root = S.empty('wires', parent)
    pins = [pin(g, x, y) for (x, y) in D.teensy_pins()]
    zt = g['Z_T41_HI'] + 0.1
    cyc = ['blue', 'green', 'yellow', 'white', 'purple', 'grey', 'brown', 'orange']
    inner = sorted([p for p in pins if p[0] < g['T41_CX']], key=lambda p: -p[1])        # the row on the cell side
    outer = sorted([p for p in pins if p[0] > g['T41_CX']], key=lambda p: -p[1])        # VIN, GND, 3.3V, 23 ... 14 ...
    zb = g['Z_SCR_PCB_BACK'] - 0.05
    for i, (px, py) in enumerate(g['SCR_PADS']):                                         # panel pads -> Teensy
        tx, ty = inner[1 + i // 2] if i % 2 == 0 else outer[3 + i // 2]
        col = ('red', 'black')[i] if i < 2 else cyc[i % len(cyc)]
        zm = (zb + zt) / 2 + 0.3 * (i % 3)
        pts = [(px, py, zb), (px + (tx - px) * 0.3, py - 1.0 - 0.3 * i, zm), (tx, ty + 1.5, zt + 0.8), (tx, ty, zt)]
        S.tube(f'w_panel{i}', pts, 0.22, m.wires[col], root)
    zc = g['Z_CHG'] + g['CHG_T'] + 0.15                                                  # over the charger
    gap_x = (g['CELL'][2] + g['CHG'][0]) / 2                                             # between the cell and the strip
    # MQS (pins 10, 12) -> RC filter -> jack, down the cell/strip gap
    jx = (g['JACK'][0] + g['JACK'][2]) / 2
    jy = g['JACK'][3]
    zj = g['Z_JACK'] + g['JACK_H']
    for i, col in enumerate(('white', 'red', 'black')):
        tx, ty = inner[-3 + i]
        pts = [(tx, ty, zt), (tx - 1.0, g['T41_Y0'] + 1, zt + 0.5), (gap_x, g['CHG'][3] - 2, zc), (gap_x, g['CHG'][1] + 2, zc),
               (jx - 1.5 + i * 1.5, jy + 0.5, zj + 0.3), (jx - 1.5 + i * 1.5, jy - 3, zj + 0.1)]
        S.tube(f'w_audio{i}', pts, 0.2, m.wires[col], root)
    S.cube('rc_r', gap_x - 0.4, g['CHG'][1] + 4, zc - 0.3, gap_x + 0.4, g['CHG'][1] + 7, zc + 0.4, m.kapton, root, 0.2)
    # cell -> BAT / G
    cx, cy = g['CELL'][2] - 4, g['CELL'][1] + 1.5
    for i, (col, pad) in enumerate((('red', 'BAT'), ('black', 'G'))):
        px, py, pz = chg_pad(g, pad)
        pts = [(cx - i * 1.4, cy, g['FLOOR'] + 1.8), (g['CELL'][2] + 0.1, cy + 2 + i, g['FLOOR'] + g['CELL_T'] + 0.3),
               (px - 1.5, py, pz + 0.6), (px, py, pz)]
        S.tube(f'w_cell{i}', pts, 0.28, m.wires[col], root)
    # VUSB pad (VIN-VUSB cut, near the USB end) -> VU; 3V -> Teensy 3.3V; VIN left open
    vx, vy = pin(g, -24.0, 0.0)
    px, py, pz = chg_pad(g, 'VU')
    pts = [(vx, vy, zt), (vx - 4, vy - 10, zt + 0.7), (gap_x + 0.6, g['T41_Y0'] + 4, zt + 0.7), (gap_x + 0.6, py, zc), (px, py, pz)]
    S.tube('w_vusb', pts, 0.28, m.wires['orange'], root)
    t3 = outer[2]
    px, py, pz = chg_pad(g, '3V')
    pts = [(px, py, pz), (px + 0.5, py + 3, zc), (g['CHG'][2] - 1.5, g['CHG'][3] - 1, zc), (t3[0], g['T41_Y0'] + 3, zt + 0.7), (t3[0], t3[1], zt)]
    S.tube('w_3v3', pts, 0.28, m.wires['red'], root)
    # EN -> slide switch (top wall) -> GND
    px, py, pz = chg_pad(g, 'EN')
    sx = (g['SWITCH'][0] + g['SWITCH'][2]) / 2
    sy = g['SWITCH'][1]
    zs = g['Z_SWITCH'][1]
    pts = [(px, py, pz), (gap_x - 0.3, py + 3, zc), (gap_x - 0.3, g['CELL'][3] - 4, g['Z_T41_TOP'] + 0.1), (sx - 1.2, sy - 1.5, zs + 0.4), (sx - 1.2, sy + 0.5, zs)]
    S.tube('w_en', pts, 0.22, m.wires['yellow'], root)
    tg = outer[1]
    pts = [(sx + 1.2, sy + 0.5, zs), (sx + 1.2, sy - 1.5, zs + 0.5), (tg[0] - 3, tg[1] - 2, zt + 0.9), (tg[0], tg[1], zt)]
    S.tube('w_sw_gnd', pts, 0.22, m.wires['black'], root)
    # 1M/1M divider BAT -> A0 (pin 14)
    px, py, pz = chg_pad(g, 'BAT')
    a0 = outer[12]
    S.cube('div_r1', px - 3.4, py - 0.4, pz + 0.4, px - 0.8, py + 0.4, pz + 1.1, m.kapton, root, 0.2)
    S.cube('div_r2', px - 3.4, py + 1.4, pz + 0.4, px - 0.8, py + 2.2, pz + 1.1, m.kapton, root, 0.2)
    pts = [(px - 2.1, py + 0.9, pz + 1.0), (gap_x + 1.0, py + 5, zc + 0.3), (gap_x + 1.0, g['T41_Y0'] + 6, zt + 0.9), (a0[0], a0[1], zt)]
    S.tube('w_a0', pts, 0.2, m.wires['green'], root)
    if g.get('POL'):                                                                      # 'pololu' option: load out -> Pololu -> VIN
        q = g['POL']
        qx, qy = (q[0] + q[2]) / 2, q[3]
        px, py, pz = chg_pad(g, 'VIN')
        vin = outer[0]
        S.tube('w_pol_in', [(px, py, pz), (gap_x, py - 3, zc), (gap_x, g['CELL'][1] + 1, g['FLOOR'] + g['CELL_T'] + 0.6), (qx - 2, qy - 1, g['Z_POL'] + 4.2)], 0.25, m.wires['orange'], root)
        S.tube('w_pol_out', [(qx + 2, qy - 1, g['Z_POL'] + 4.2), (gap_x + 0.5, g['CELL'][1] + 1, g['FLOOR'] + g['CELL_T'] + 0.6),
                             (gap_x + 0.5, g['T41_Y0'] + 5, zt + 0.8), (vin[0], vin[1], zt)], 0.25, m.wires['purple'], root)
    if g['GROVE']:                                                                        # Grove -> I2C pins
        gx0, gy0, gx1, gy1 = g['GROVE']
        zg = g['Z_GROVE'] + g['GROVE_H']
        for i, col in enumerate(('black', 'red', 'yellow', 'white')):
            tx, ty = outer[-1 - i]
            pts = [(gx0 + 2 + i * 1.8, gy1 - 1, zg), (gx0 + 2 + i * 1.8, gy1 + 1.0, zg + 0.2), (gap_x - 0.6 + 0.3 * i, gy1 + 3, zc),
                   (gap_x - 0.6 + 0.3 * i, g['T41_Y0'] - 1, zc), (tx, g['T41_Y0'] + 1, zt + 1.0), (tx, ty, zt)]
            S.tube(f'w_grove{i}', pts, 0.2, m.wires[col], root)
    return root


class Tablet:
    def __init__(self, m, x0=0.0):
        st = json.load(open(os.path.join(MODEL, 'stack.json')))
        self.g = g = dict(st['params'], **st['layout'])
        self.N = st['numbers']
        self.W, self.H, self.T = g['BODY_W'], g['BODY_H'], g['T']
        self.root = S.empty('tablet')
        self.root.location.x = x0
        sc = os.path.join(MODEL, 'scene')
        self.o = dict(back_shell=K.stl(os.path.join(sc, 'back_shell.stl'), 'back_shell', m.pla_in, self.root),
                      front_shell=K.stl(os.path.join(sc, 'front_shell.stl'), 'front_shell', m.pla, self.root),
                      screen=K.screen(m, self.root, g), teensy=teensy(m, self.root, g), charger=charger(m, self.root, g),
                      jack=jack(m, self.root, g), grove=grove(m, self.root, g), switch=switch(m, self.root, g),
                      cell=cell(m, self.root, g), sdx=sdx(m, self.root, g), pololu=pololu(m, self.root, g), card=card(m, self.root, g),
                      pads=pads(m, self.root, g), wires=wires(m, self.root, g))
        self.base = {n: o.location.copy() for n, o in self.o.items()}

    def set(self, explode=0.0):
        for n, o in self.o.items():
            o.location = self.base[n] + Vector((0, 0, EXPLODE.get(n, 0) * explode))

    def hide(self, names, hidden=True):
        for n in names:
            for c in [self.o[n]] + list(self.o[n].children_recursive):
                if not (c.name.startswith('teensy_psram') and not self.g['PSRAM']):
                    c.hide_render = hidden


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, out = argv[0], argv[1]

    def arg(name, n, default):
        if name in argv:
            i = argv.index(name)
            return [type(default[0])(v) for v in argv[i + 1:i + 1 + n]]
        return default
    size = arg('--size', 2, [1920, 1080])
    samples = arg('--samples', 1, [160])[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = K.materials()
    ht = Tablet(m)
    g, N = ht.g, ht.N
    W, H, T = ht.W, ht.H, ht.T
    cam = S.stage('cycles', samples, size)
    floor = bpy.data.objects['floor']
    floor.location = (W / 2, H / 2, -0.05)
    cap = f'hack tablet  {W:g} x {H:g} x {T:g} mm'
    if shot not in ('ht_xray',):
        ht.hide(['wires'])
    if shot == 'ht_hero':
        S.text('cap', cap, W / 2, -12, 0.1, 4.4, m.accent)
        S.aim(cam, (W / 2, H / 2 - 4, 4), 30, 40, 400, 70)
    elif shot == 'ht_front':
        S.text('cap', cap, W / 2, -9, 0.1, 4.0, m.accent)
        S.aim(cam, (W / 2, H / 2 - 4, 0), 0, 90, 440, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'ht_side':
        fm = floor.data.materials[0].node_tree.nodes['Principled BSDF']
        fm.inputs['Roughness'].default_value = 0.95
        fm.inputs['Base Color'].default_value = (0.008, 0.009, 0.012, 1)

        def facing(t):
            t.rotation_euler = (math.radians(90), 0, math.radians(90))      # seen from its right side (the microSD slot)
            return t
        x, y = W + 2.0, H + 6.0
        S.cube('dim_bar', x - 0.12, y - 0.12, 0, x + 0.12, y + 0.12, T, m.accent)
        for z in (0, T):
            S.cube('dim_tick', x - 0.12, y - 2.0, z - 0.12, x + 0.12, y + 2.0, z + 0.12, m.accent)
        facing(S.text('dim_txt', f'{T:g} mm', x, y + 13, T / 2, 4.0, m.accent))
        st = ' + '.join(f'{v:g}' for _, v in N['stack'])
        facing(S.text('side_note', f'floor + layer ({g["LAYER_SET_BY"]}) + air + screen back parts + PCB + glass + lip = {st}',
                      x, H / 2, T + 9, 2.6, m.label))
        facing(S.text('side_cap', cap, x, H / 2, T + 16, 3.6, m.accent))
        c = g['SDX_CARD'] if g.get('SDX') else None
        sy = (c[1] + c[3]) / 2 if c else 0
        if c:
            S.cube('sd_tick', x - 0.12, sy - 0.12, T + 0.5, x + 0.12, sy + 0.12, T + 3.5, m.accent)
            facing(S.text('sd_txt', 'microSD slot (push-push, card out without opening)', x, sy + 2, T + 5, 2.6, m.accent))
        S.aim(cam, (W, H / 2 + 8, T / 2 + 6), 90, 3, 300, 70)
    elif shot == 'ht_explode':
        ht.set(1.0)
        floor.location.z = -6
        S.text('cap', cap, W / 2, -14, 0.1, 4.6, m.accent)
        cl = f"cell {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}  ~{g['CELL_MAH']:,} mAh"
        for n, z, label in (('back_shell', 3, 'back shell'),
                            ('teensy', EXPLODE['teensy'] + 4, 'layer: Teensy 4.1 (turned over) + ' + cl),
                            ('jack', EXPLODE['jack'] - 2, '  + #6092 charger (raised over the card), jack, Grove, switch'),
                            ('screen', EXPLODE['screen'] + 8, '3.5" panel'), ('front_shell', EXPLODE['front_shell'] + T, 'front shell')):
            t = S.text('ex_' + n, label, W + 22, H / 2, z, 4.4, m.label, align='LEFT')
            t.rotation_euler = (math.radians(90), 0, math.radians(32))
        S.aim(cam, (W / 2 + 40, H / 2, 50), 32, 20, 720, 70)
    elif shot == 'ht_xray':
        ht.hide(['front_shell'])
        for c in ht.o['screen'].children_recursive:          # the panel as one see-through sheet, its pads kept
            if c.type == 'MESH' and not c.name.startswith(('scr_pad', 'scr_ring')):
                c.hide_render = True
        K.plane('scr_ghost', g['SCR_X0'], g['SCR_Y0'], g['SCR_X0'] + g['SCR_W'], g['SCR_Y1'], g['Z_SCR_PCB_BACK'], m.ghost, ht.root)
        S.text('cap', cap, W / 2, -10, 0.1, 4.2, m.accent)
        z = T + 3
        L, R = -6, W + 6
        tx, ty = g['T41_CX'], g['T41_CY']
        K.leader(tx, H - 1, R, 'Teensy micro-USB (data + charging)', m.accent, 'LEFT', z, 3.4)
        K.leader(tx + 3, ty + 12, R, 'Teensy 4.1, turned over (parts to the back)', m.accent, 'LEFT', z, 3.4)
        bx, by = pin(g, D.TEENSY['button']['x'], D.TEENSY['button']['y'])
        K.leader(bx, by, R, 'program button: pin hole in the back', m.accent, 'LEFT', z, 3.2)
        q = g['CHG']
        pw = 'Adafruit #6092 charger, buck off (EN low)' if g.get('POL') else 'Adafruit #6092: bq25185 charger + 3.3 V buck'
        K.leader((q[0] + q[2]) / 2 + 3, (q[1] + q[3]) / 2 - 3, R, pw, m.accent, 'LEFT', z, 3.2)
        if g.get('SDX'):
            S.text('chg_sub', '(over the microSD socket board)', R + 1.5, (q[1] + q[3]) / 2 - 7, z + 0.1, 2.8, m.label, align='LEFT')
            c = g['SDX_CARD']
            K.leader(W - 0.3, (c[1] + c[3]) / 2, R, 'microSD slot: push-push socket on the extender', m.accent, 'LEFT', z, 3.2)
            fp = g['FLEX_PACK']
            K.leader((fp[0] + fp[2]) / 2, (fp[1] + fp[3]) / 2 + 2, R, "extender flex (folded), plug in the Teensy's socket", m.accent, 'LEFT', z, 3.0)
        else:
            S.text('chg_sub', '(raised: the microSD card slides out under it)', R + 1.5, (q[1] + q[3]) / 2 - 7, z + 0.1, 2.8, m.label, align='LEFT')
            pc = g['PLUG']
            K.leader((pc[0] + pc[2]) / 2, pc[3] - 0.5, R, "microSD card in the Teensy's socket (faces the back)", m.accent, 'LEFT', z, 3.0)
        K.leader((g['SWITCH'][0] + g['SWITCH'][2]) / 2, H - 1.0, L, 'power switch: #6092 EN to GND', m.label, 'RIGHT', z, 3.2)
        if g['GROVE']:
            K.leader((g['GROVE'][0] + g['GROVE'][2]) / 2, 11.0, L, 'Grove socket (CardKB, optional)', m.label, 'RIGHT', z - 0.5, 3.2)
        K.leader((g['JACK'][0] + g['JACK'][2]) / 2, 1.0, R, '3.5 mm jack (Teensy MQS + RC filter)', m.accent, 'LEFT', z - 0.5, 3.2)
        if g.get('POL'):
            K.leader((g['POL'][0] + g['POL'][2]) / 2, 8.0, L, 'Pololu #5719, 3.7 V -> Teensy VIN', m.label, 'RIGHT', z, 3.2)
        for k, line in enumerate(('wiring: Teensy VUSB pad -> #6092 VU;  #6092 3V -> Teensy 3.3V (VIN-VUSB pads cut, VIN open)'
                                  if not g.get('POL') else 'wiring: Teensy VUSB -> #6092 VU;  #6092 load out -> Pololu -> Teensy VIN (VIN-VUSB cut)',
                                  'EN -> slide switch -> GND (power switch);  cell -> BAT;  1M/1M divider BAT -> A0')):
            S.text(f'wnote{k}', line, W / 2, -17 - 5 * k, 0.1, 2.8, m.label)
        c = g['CELL']
        K.leader(c[0] + 8, (c[1] + c[3]) / 2, L, f"cell {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}", m.label, 'RIGHT', z, 3.4)
        K.leader(c[0] + 8, (c[1] + c[3]) / 2 - 8, L, f"~{g['CELL_MAH']:,} mAh (est.)", m.label, 'RIGHT', z, 3.4)
        px, py = g['SCR_PADS'][0]
        K.leader(px, py, L, 'panel pads -> Teensy (wires)', m.label, 'RIGHT', z, 3.2)
        hx, hy = g['SCR_HOLE_XY'][0]
        K.leader(hx, hy, L, '3 x M2 from the back (none top right: hook ridge)', m.label, 'RIGHT', z, 3.2)
        K.leader(c[0] + 4, c[3] - 4, L, '3.5" panel above (see-through)', m.label, 'RIGHT', z, 3.2)
        S.aim(cam, (W / 2 + 3, H / 2 - 8, 0), 0, 90, 540, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'ht_open':
        # screen down, back shell off and set beside it (outside up), the card popped out of the Teensy's socket
        ht.root.rotation_euler = (0, math.pi, 0)
        ht.root.location = (W, 0, T)
        bs = ht.o['back_shell']
        zb = g['Z_SPLIT'] + g['LIP']
        bs.location = Vector((-(W + 16), 0, T - zb))
        ht.hide(['pads'], False)
        cd = ht.o['card']
        cd.location = cd.location + Vector((0, -(g['TF_EJECT'] + 3.0), 0))
        pc = g['PLUG']
        ax = W - (pc[0] + pc[2]) / 2                                  # world x after the flip
        za = T - g['Z_PLUG'][0] + 0.6
        ya = pc[1] - g['TF_EJECT'] - 4
        S.cube('arrow', ax - 0.4, ya - 9, za, ax + 0.4, ya, za + 0.25, m.accent)
        for k in (-1, 1):
            S.cube('arrow_h', ax - 0.4 + k * 1.2, ya - 9.3, za, ax + 0.4 + k * 1.2, ya - 7.2, za + 0.25, m.accent)
        for i, (x, y) in enumerate([xy for j, xy in enumerate(g['SCR_HOLE_XY']) if j != g['HOLE_TR']]):
            sx = W + 16 + 4 + i * 6                                   # the three screws, lying by the back shell
            bpy.ops.mesh.primitive_cylinder_add(radius=1.0, depth=g['SCREW_L'], vertices=24, location=(sx, -8, 1.0), rotation=(math.pi / 2, 0, 0))
            bpy.context.active_object.data.materials.append(m.steel)
            bpy.ops.mesh.primitive_cylinder_add(radius=1.9, depth=2.0, vertices=24, location=(sx, -8 + g['SCREW_L'] / 2 + 1.0, 1.9), rotation=(math.pi / 2, 0, 0))
            bpy.context.active_object.data.materials.append(m.steel)
        S.text('cap', f'opened: 3 x M2 screws out, back shell off  ({W:g} x {H:g} x {T:g} mm)', W / 2 + 22, -24, 0.1, 3.8, m.accent)
        S.text('cap2', "microSD card faces you in the Teensy's socket: push to release, it slides out under the charger",
               W / 2 + 22, -31, 0.1, 3.0, m.label)
        S.text('cap3', 'Teensy and charger stay put (foam pads to the screen); nothing is unplugged', W / 2 + 22, -36.5, 0.1, 3.0, m.label)
        floor.location = (W / 2 + 20, H / 2, -0.05)
        S.aim(cam, (W / 2 + 8, H / 2 - 18, 2), -18, 52, 520, 70)
    elif shot == 'ht_compare':
        gap = 26.0
        kc = K.Case(m, W + gap)
        kc.hide(['wires'])
        pt = K.Portrait(m, W + gap + kc.W + gap)
        S.text('cap', f'hack tablet  {W:g} x {H:g} x {T:g}', W / 2, -12, 0.1, 4.2, m.accent)
        S.text('cap1', f'kit case + CardKB  {kc.W:g} x {kc.H:g} x {kc.T:g}', W + gap + kc.W / 2, -12, 0.1, 4.2, m.label)
        S.text('cap2', f'custom board  {pt.W:g} x {pt.H:g} x {pt.T:.1f}', W + gap + kc.W + gap + pt.W / 2, -12, 0.1, 4.2, m.label)
        span = W + gap + kc.W + gap + pt.W
        floor.location = (span / 2, 80, -0.05)
        S.aim(cam, (span / 2, 72, 4), 0, 58, 1900, 135)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
