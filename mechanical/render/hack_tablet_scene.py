"""Blender scene: the HACK TABLET (a concept, branch kit-case) - the keyboardless kit case: screen in front, Teensy 4.1
(turned over) beside a flat cell in one layer behind it - for stills.

  blender -b --factory-startup -P hack_tablet_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: ht_hero ht_front ht_side ht_explode ht_xray ht_compare

The shells: the STLs and stack.json of mechanical/src/hack_tablet.py (mechanical/kit_case_tablet/).  The modules are
drawn from the same numbers: the Teensy and the panel as in kit_case_scene.py, plain placeholders (no maker's marks)
for the charger, the jack, the Grove socket and the slide switch, the cell and the wires.  ht_compare puts the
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
LAYER = ('teensy', 'cell', 'charger', 'jack', 'grove', 'switch', 'wires')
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


def charger(m, parent, g):
    root = S.empty('charger', parent)
    x0, y0, x1, y1 = g['CHG']
    z = g['Z_CHG']
    S.cube('chg_pcb', x0, y0, z, x1, y1, z + 1.0, m.pcb_black, root, 0.3)
    S.cube('chg_ic', x0 + 5, y0 + 6, z + 1.0, x0 + 8, y0 + 9, z + 1.9, m.chip, root, 0.1)
    for i, c in enumerate((m.wires['red'], m.wires['green'])):
        S.cube('chg_led', x0 + 10 + i * 2, y0 + 3, z + 1.0, x0 + 11 + i * 2, y0 + 3.6, z + 1.5, c, root)
    for i in range(3):
        S.cube('chg_pad', x0 + 2 + i * 2.54, y1 - 2.4, z + 1.0, x0 + 3.4 + i * 2.54, y1 - 1.0, z + 1.06, m.gold, root)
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
    S.cube('grove_mouth', x1 - 0.2, y0 + 1.2, z + 1.0, x1 + 0.02, y1 - 1.2, z + g['GROVE_H'] - 1.0, m.black, root)
    return root


def switch(m, parent, g):
    root = S.empty('switch', parent)
    x0, y0, x1, y1 = g['SWITCH']
    z0, z1 = g['Z_SWITCH']
    S.cube('sw_body', x0, y0, z0, x1, y1, z1, m.steel, root, 0.2)
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    S.cube('sw_lever', x1, cy - 1.0, cz - 0.6, g['BODY_W'] - 0.3, cy + 1.0, cz + 0.6, m.black, root, 0.2)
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
    outer = sorted([p for p in pins if p[0] > g['T41_CX']], key=lambda p: -p[1])
    zb = g['Z_SCR_PCB_BACK'] - 0.05
    for i, (px, py) in enumerate(g['SCR_PADS']):                                         # panel pads -> inner row
        tx, ty = inner[1 + i // 2] if i % 2 == 0 else outer[1 + i // 2]
        col = ('red', 'black')[i] if i < 2 else cyc[i % len(cyc)]
        zm = (zb + zt) / 2 + 0.3 * (i % 3)
        pts = [(px, py, zb), (px + (tx - px) * 0.3, py - 1.0 - 0.3 * i, zm), (tx, ty + 1.5, zt + 0.8), (tx, ty, zt)]
        S.tube(f'w_panel{i}', pts, 0.22, m.wires[col], root)
    # MQS (pins 10, 12 at the far end of the cell-side row) -> RC filter -> jack
    jx = (g['JACK'][0] + g['JACK'][2]) / 2
    jy = g['JACK'][3]
    zj = g['Z_JACK'] + g['JACK_H']
    for i, col in enumerate(('white', 'red', 'black')):
        tx, ty = inner[-3 + i]
        pts = [(tx, ty, zt), (tx - 0.5, ty - 2, zt + 0.6), (g['CHG'][0] + 1.0 + i * 0.8, g['CHG'][3] + 1.5, g['FLOOR'] + 2.6),
               (g['CHG'][0] - 0.2 + i * 0.6, g['CHG'][1] - 1.5, g['FLOOR'] + 2.6), (jx - 1.5 + i * 1.5, jy - 3, zj + 0.1)]
        S.tube(f'w_audio{i}', pts, 0.22, m.wires[col], root)
    S.cube('rc_r', g['CHG'][0] + 0.2, g['CHG'][3] + 0.8, g['FLOOR'] + 2.3, g['CHG'][0] + 3.4, g['CHG'][3] + 1.6, g['FLOOR'] + 3.1, m.kapton, root, 0.2)
    # cell -> charger -> switch -> Teensy VIN; charger 5 V <- VUSB
    cx, cy = g['CELL'][2] - 4, g['CELL'][1] + 1.5
    qx0, qy0, qx1, qy1 = g['CHG']
    for i, col in enumerate(('red', 'black')):
        pts = [(cx + i * 1.4, cy, g['FLOOR'] + 1.8), (g['CELL'][2] + 0.3, cy + 6 + i, g['FLOOR'] + g['CELL_T'] + 0.2),
               (qx0 + 2.7 + i * 2.54, qy0 - 1.5, g['FLOOR'] + 2.2), (qx0 + 2.7 + i * 2.54, qy1 - 1.7, g['Z_CHG'] + 1.1)]
        S.tube(f'w_cell{i}', pts, 0.3, m.wires[col], root)
    sx = g['SWITCH'][0]
    sy = (g['SWITCH'][1] + g['SWITCH'][3]) / 2
    pts = [(qx0 + 7.8, qy1 - 1.7, g['Z_CHG'] + 1.1), (sx - 1, sy + 3, g['FLOOR'] + 2.5), (sx, sy, g['FLOOR'] + 1.8)]
    S.tube('w_sw_in', pts, 0.3, m.wires['red'], root)
    vin = outer[0]
    pts = [(sx, sy + 1.2, g['FLOOR'] + 2.4), (sx - 1.5, g['CHG'][3] + 2, g['FLOOR'] + 3.6), (vin[0] + 0.2, g['T41_Y0'] + 4, zt + 0.6),
           (vin[0], vin[1] - 6, zt + 0.6), (vin[0], vin[1], zt)]
    S.tube('w_vin', pts, 0.3, m.wires['orange'], root)
    if g['GROVE']:                                                                        # Grove -> I2C pins
        gx0, gy0, gx1, gy1 = g['GROVE']
        zg = g['Z_GROVE'] + g['GROVE_H']
        for i, col in enumerate(('black', 'red', 'yellow', 'white')):
            tx, ty = outer[-1 - i]
            pts = [(gx0 + 2 + i * 1.8, gy1 - 1, zg), (gx0 + 2 + i * 1.8, gy1 + 2.5, zg + 0.3), (tx, g['T41_Y0'] - 1, zt + 1.0), (tx, ty, zt)]
            S.tube(f'w_grove{i}', pts, 0.22, m.wires[col], root)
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
                      cell=cell(m, self.root, g), wires=wires(m, self.root, g))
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
            t.rotation_euler = (math.radians(90), 0, math.radians(90))      # seen from its right side (switch, Grove)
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
        S.aim(cam, (W, H / 2 + 8, T / 2 + 6), 90, 3, 300, 70)
    elif shot == 'ht_explode':
        ht.set(1.0)
        floor.location.z = -6
        S.text('cap', cap, W / 2, -14, 0.1, 4.6, m.accent)
        cl = f"cell {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}  ~{g['CELL_MAH']:,} mAh"
        for n, z, label in (('back_shell', 3, 'back shell'),
                            ('teensy', EXPLODE['teensy'] + 4, 'layer: Teensy 4.1 (turned over) + ' + cl),
                            ('jack', EXPLODE['jack'] - 2, '  + charger, headphone jack, Grove socket, switch'),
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
        K.leader((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, R, 'charger (LiPo backpack 15 x 17)', m.accent, 'LEFT', z, 3.4)
        K.leader(W - 0.5, (g['SWITCH'][1] + g['SWITCH'][3]) / 2 + 2, R, 'slide switch (cell lead)', m.accent, 'LEFT', z, 3.2)
        if g['GROVE']:
            K.leader(W - 0.5, (g['GROVE'][1] + g['GROVE'][3]) / 2 - 2, R, 'Grove socket (CardKB, optional)', m.accent, 'LEFT', z, 3.2)
        K.leader((g['JACK'][0] + g['JACK'][2]) / 2, 1.0, R, '3.5 mm jack (Teensy MQS + RC filter)', m.accent, 'LEFT', z - 0.5, 3.2)
        c = g['CELL']
        K.leader(c[0] + 8, (c[1] + c[3]) / 2, L, f"cell {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}", m.label, 'RIGHT', z, 3.4)
        K.leader(c[0] + 8, (c[1] + c[3]) / 2 - 8, L, f"~{g['CELL_MAH']:,} mAh (est.)", m.label, 'RIGHT', z, 3.4)
        px, py = g['SCR_PADS'][0]
        K.leader(px, py, L, 'panel pads -> Teensy (wires)', m.label, 'RIGHT', z, 3.2)
        hx, hy = g['SCR_HOLE_XY'][0]
        K.leader(hx, hy, L, 'M2 screws on the panel\'s holes', m.label, 'RIGHT', z, 3.2)
        K.leader(c[0] + 4, c[3] - 4, L, '3.5" panel above (see-through)', m.label, 'RIGHT', z, 3.2)
        S.aim(cam, (W / 2 + 3, H / 2 - 3, 0), 0, 90, 500, 70)
        cam.rotation_euler = (0, 0, 0)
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
