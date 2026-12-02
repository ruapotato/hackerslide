"""Blender scene: the KIT CASE (a concept, branch kit-case) - a printed two-part shell round off-the-shelf modules - for stills.

  blender -b --factory-startup -P kit_case_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: kc_hero kc_front kc_side kc_explode kc_xray kc_compare

The case: the STLs and stack.json of mechanical/src/kit_case.py (mechanical/kit_case/).  The modules are drawn here from
the same numbers: the Teensy 4.1 as in the development-kit scene (devkit_parts.py sizes) without headers, the CardKB
from the development-kit scene stretched to M5Stack's 88 mm, the 3.5" panel, a placeholder charger (no maker's marks),
the cell and the wires.  kc_compare puts the 63 x 135 mm custom-board portrait design (mechanical/handheld_portrait/
STLs) beside it.  Assets: kit_case_assets.sh.  Screen: a frame of the Flick-style shell, composited (nothing is built).
"""
import json
import math
import os
import sys

A = os.environ.get('KC_ASSETS', '/var/tmp/hackerslide-agent/render/kit-case/assets')
os.environ.setdefault('DK_ASSETS', A)          # devkit_scene reads its textures (keyboard, Teensy) from here

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S  # noqa: E402
import devkit_parts as D  # noqa: E402
import devkit_scene as DKS  # noqa: E402

MODEL = os.path.join(HERE, '..', 'kit_case')
PORTRAIT = os.path.join(HERE, '..', 'handheld_portrait')
# exploded view, bottom to top: back shell, cell, Teensy + charger, screen + CardKB, front shell (mm risen)
EXPLODE = {'back_shell': 0, 'cell': 22, 'teensy': 46, 'charger': 46, 'screen': 74, 'cardkb': 74, 'front_shell': 108}
SHOTS = ('kc_hero', 'kc_front', 'kc_side', 'kc_explode', 'kc_xray', 'kc_compare')


def materials():
    m = DKS.M()
    m.pla = S.mat('kc_pla', (0.055, 0.06, 0.07), 0.6)
    m.pla_in = S.mat('kc_pla_back', (0.05, 0.055, 0.065), 0.62)
    m.pcb_black = S.mat('kc_pcb_black', (0.03, 0.03, 0.035), 0.4, coat=0.3)
    m.blue = S.mat('kc_pcb_blue', (0.04, 0.10, 0.30), 0.4, coat=0.3)
    m.frame = S.mat('kc_lcd_frame', (0.55, 0.56, 0.58), 0.35, metal=0.8)
    m.glass = S.mat('kc_glass', (0.004, 0.004, 0.006), 0.12, coat=0.6)
    m.cell = S.mat('kc_cell', (0.70, 0.71, 0.74), 0.35, metal=0.6)
    m.kapton = S.mat('kc_kapton', (0.85, 0.50, 0.08), 0.35, coat=0.4)
    m.screen = S.image_mat('kc_screen', os.path.join(A, 'screen.png'), emit=1.3, rough=0.85)
    m.label = S.mat('kc_label', (0.92, 0.92, 0.9), 0.5, emit=((0.92, 0.92, 0.9), 0.8))
    m.accent = S.mat('kc_accent', (0.95, 0.62, 0.18), 0.5, emit=((0.95, 0.62, 0.18), 0.9))
    m.ghost = S.mat('kc_ghost', (0.55, 0.75, 1.0), 0.2, emit=((0.55, 0.75, 1.0), 0.15), alpha=0.14)
    m.teensy = DKS.board_mat('kc_teensy', os.path.join(A, 'teensy-top.png'), D.TEENSY['L'], D.TEENSY['W'], (0.08, 0.30, 0.15),
                             os.path.join(A, 'teensy-bottom.png'))
    # the portrait design (comparison)
    m.hh_shell = S.mat('hh_shell', (0.10, 0.105, 0.115), 0.42, coat=0.25)
    m.hh_plate = S.mat('hh_plate', (0.05, 0.052, 0.058), 0.35, coat=0.35)
    m.hh_cap = S.mat('hh_cap', (0.13, 0.135, 0.145), 0.5, coat=0.1)
    m.hh_legend = S.mat('hh_legend', (0.88, 0.89, 0.86), 0.5, emit=((0.88, 0.89, 0.86), 0.15))
    m.hh_sym = S.mat('hh_sym', (0.95, 0.62, 0.18), 0.5, emit=((0.95, 0.62, 0.18), 0.25))
    return m


def stl(path, name, material, parent):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path)
    o = (set(bpy.data.objects) - before).pop()
    o.name = name
    o.data.materials.append(material)
    S.smooth(o)
    o.parent = parent
    return o


def plane(name, x0, y0, x1, y1, z, material, parent):
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, z))
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, y1 - y0, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    o.parent = parent
    return o


# ------------------------------------------------------------------------------------------------- the modules
def teensy(m, parent, g):
    """PJRC's Teensy 4.1 without headers, USB up (+y); frame: PCB underside at z = 0"""
    T = D.TEENSY
    root = S.empty('teensy', parent)
    root.location = (g['T41_CX'], g['T41_CY'], g['Z_T41'])
    root.rotation_euler = (0, 0, math.radians(-90))
    box = DKS.box
    box('teensy_pcb', 0, 0, 0, T['L'], T['W'], T['T'], m.teensy, root)
    zt = T['T']
    u = T['usb']
    box('teensy_usb', u['x'] + u['d'] / 2 - u['over'], 0, zt, u['d'], u['w'], u['h'], m.steel, root, 0.3)
    box('teensy_usb_mouth', u['x'] - u['over'] + 0.05, 0, zt + 0.6, 0.2, u['w'] - 1.2, u['h'] - 1.2, m.black, root)
    sd = T['sd']
    box('teensy_sd', sd['x1'] - sd['l'] / 2, 0, zt, sd['l'], sd['w'], sd['h'], m.steel, root, 0.15)
    box('teensy_sd_slot', sd['x1'] - 0.4, 0, zt + 0.3, 0.9, sd['w'] - 3.0, sd['h'] - 0.6, m.black, root)
    c = T['mcu']
    box('teensy_mcu', c['x'], c['y'], zt, c['s'], c['s'], c['h'], m.chip, root, 0.2)
    for i, ch in enumerate(T['chips']):
        box(f'teensy_chip{i}', ch['x'], ch['y'], zt, ch['l'], ch['w'], ch['h'], m.chip, root, 0.1)
    cr = T['crystal']
    box('teensy_xtal', cr['x'], cr['y'], zt, cr['l'], cr['w'], cr['h'], m.tin, root, 0.15)
    b = T['button']
    box('teensy_button_base', b['x'], b['y'], zt, b['l'], b['w'], 1.0, m.tin, root, 0.1)
    box('teensy_button', b['x'], b['y'], zt + 1.0, b['l'] * 0.6, b['w'] * 0.55, b['h'] - 1.0, m.white, root, 0.3)
    for i in range(14):
        x = -27 + (i * 7.3) % 50
        y = (-5.2, 4.8, -2.6, 2.4)[i % 4]
        if abs(x - c['x']) < 6.5 and abs(y) < 6.5 or x > 16:
            continue
        box(f'teensy_cap{i}', x, y, zt, 1.0, 0.5, 0.5, m.ceramic, root)
    for i, p in enumerate(T['psram']):
        box(f'teensy_psram{i}', p['x'], p['y'], -1.75, p['l'], p['w'] - 0.3, 1.75, m.chip, root, 0.1)
    for x, y in D.teensy_pins():
        box('teensy_joint', x, y, zt, 1.3, 1.3, 0.12, m.tin, root, 0.05)
    return root


def teensy_pin(g, x, y):
    """a Teensy-frame pin position in the case frame"""
    return g['T41_CX'] + y, g['T41_CY'] - x


def screen(m, parent, g):
    root = S.empty('screen', parent)
    x0, y0, x1, y1 = g['SCR_X0'], g['SCR_Y0'], g['SCR_X0'] + g['SCR_W'], g['SCR_Y1']
    S.cube('scr_pcb', x0, y0, g['Z_SCR_PCB_BACK'], x1, y1, g['Z_SCR_PCB_FRONT'], m.pcb_black, root)
    gx0, gy0, gx1, gy1 = g['GLASS']
    S.cube('scr_lcd', gx0 + 0.2, gy0 + 0.2, g['Z_SCR_PCB_FRONT'] + 0.4, gx1 - 0.2, gy1 - 0.2, g['Z_SKIN'] - 0.8, m.frame, root, 0.2)
    S.cube('scr_glass', gx0, gy0, g['Z_SKIN'] - 0.8, gx1, gy1, g['Z_SKIN'], m.glass, root, 0.15)
    ax0, ay0, ax1, ay1 = g['AA']
    plane('scr_image', ax0, ay0, ax1, ay1, g['Z_SKIN'] + 0.01, m.screen, root)
    # the panel's flex folded over the far end, the back's microSD socket (position not known: drawn central)
    S.cube('scr_flex', g['SCR_CX'] - 9, gy0 - 1.5, g['Z_SCR_PCB_FRONT'], g['SCR_CX'] + 9, gy0, g['Z_SCR_PCB_FRONT'] + 0.15, m.kapton, root)
    S.cube('scr_sd', g['SCR_CX'] - 7.5, g['SCR_CY'] - 7.0, g['Z_SCR_BACK'], g['SCR_CX'] + 7.5, g['SCR_CY'] + 7.5, g['Z_SCR_PCB_BACK'], m.steel, root, 0.1)
    for x, y in g['SCR_HOLE_XY']:
        S.cube('scr_ring', x - 1.9, y - 1.9, g['Z_SCR_PCB_FRONT'], x + 1.9, y + 1.9, g['Z_SCR_PCB_FRONT'] + 0.05, m.gold, root)
    for x, y in g['SCR_PADS']:                          # the header's holes, now wire pads
        S.cube('scr_pad', x - 0.8, y - 0.8, g['Z_SCR_PCB_FRONT'], x + 0.8, y + 0.8, g['Z_SCR_PCB_FRONT'] + 0.1, m.tin, root)
    return root


def cardkb(m, parent, g):
    k = D.KEYBOARD
    root = S.empty('cardkb', parent)
    sx = g['CKB_W'] / k['L']                            # the development-kit model is 84 mm; M5Stack's v1.1 page says 88
    root.location = (g['CKB_X0'] + g['CKB_W'] / 2, g['CKB_Y0'] + g['CKB_H'] / 2, g['Z_CKB_FACE'] - k['T'])
    root.scale = (sx, 1, 1)
    DKS.keyboard(m, root)
    for o in list(root.children):
        if o.name.startswith(('keyboard_grove', 'keyboard_foot')) and g['GROVE'] == 'wired':
            bpy.data.objects.remove(o, do_unlink=True)
    return root


def charger(m, parent, g):
    """placeholder 36 x 23 module (PowerBoost 1000C size), plain blue, no marks; micro-USB at the lower end"""
    root = S.empty('charger', parent)
    x0, y0, x1, y1 = g['CHG']
    z = g['Z_CHG']
    cx = (x0 + x1) / 2
    S.cube('chg_pcb', x0, y0, z, x1, y1, z + 1.6, m.blue, root, 0.3)
    zt = z + 1.6
    S.cube('chg_usb', cx - 3.75, y0 - 0.6, zt, cx + 3.75, y0 + 4.4, zt + 2.9, m.steel, root, 0.3)
    S.cube('chg_jst', x0 + 1.5, y1 - 7.5, zt, x0 + 9.5, y1 - 1.5, zt + g['CHG_T'] - 1.6, m.white, root, 0.2)
    S.cube('chg_ind', cx - 2.5, y0 + 13, zt, cx + 2.5, y0 + 18, zt + 3.0, m.chip, root, 0.4)
    S.cube('chg_ic', cx + 3, y0 + 8, zt, cx + 6.5, y0 + 11.5, zt + 0.9, m.chip, root, 0.1)
    S.cube('chg_ic2', x0 + 3, y0 + 7, zt, x0 + 6, y0 + 10, zt + 0.9, m.chip, root, 0.1)
    for i in range(6):
        S.cube('chg_pad', x1 - 2.2, y0 + 10 + i * 2.54, zt, x1 - 0.8, y0 + 11.4 + i * 2.54, zt + 0.08, m.gold, root)
    return root


def cell(m, parent, g):
    root = S.empty('cell', parent)
    x0, y0, x1, y1 = g['CELL']
    z0, z1 = g['FLOOR'] + 0.02, g['FLOOR'] + g['CELL_T']
    S.cube('cell_pouch', x0, y0, z0, x1 - g['PCM_L'], y1, z1, m.cell, root, 1.2)
    S.cube('cell_pcm', x1 - g['PCM_L'], y0 + 6, z0, x1, y1 - 6, z0 + 2.2, m.kapton, root, 0.3)
    return root


def wires(m, parent, g):
    root = S.empty('wires', parent)
    T = D.TEENSY
    pins = [teensy_pin(g, x, y) for (x, y) in D.teensy_pins()]
    left = sorted([p for p in pins if p[0] < g['T41_CX']], key=lambda p: -p[1])
    right = sorted([p for p in pins if p[0] > g['T41_CX']], key=lambda p: -p[1])
    zt = g['Z_T41'] + T['T']
    cyc = ['blue', 'green', 'yellow', 'white', 'purple', 'grey', 'brown', 'orange']
    # panel: 14 pads along the top end -> the Teensy's inner row, over the screen edge
    zf = g['Z_SCR_PCB_FRONT']
    for i, (px, py) in enumerate(g['SCR_PADS']):
        tx, ty = left[1 + i]
        col = ('red', 'black')[i] if i < 2 else cyc[i % len(cyc)]
        zr = zf + 1.2 + 0.25 * (i % 3)
        pts = [(px, py, zf + 0.1), (px, py - 0.3, zf + 0.8), (px + (tx - px) * 0.5, py - 1.0 - 0.18 * i, zr),
               (tx - 1.5, ty, zt + 1.4), (tx, ty, zt + 0.12)]
        S.tube(f'w_panel{i}', pts, 0.25, m.wires[col], root)
    # Grove (I2C): CardKB socket pads -> over its top-left corner -> along the web -> up the right strip -> Teensy outer row
    k = D.KEYBOARD
    gx = g['CKB_X0'] + g['CKB_W'] / 2 + (k['grove']['x'] + 2.5) * g['CKB_W'] / k['L']
    gy = g['CKB_Y0'] + g['CKB_H'] / 2 + g['GROVE_Y']
    web = g['CKB_Y1'] + g['CLR'] + g['WEB'] / 2
    strip = g['CHG'][2] + 1.8
    zfk = g['Z_CKB_FACE']
    for i, col in enumerate(('black', 'red', 'yellow', 'white')):
        y = gy - 3 + i * 2.0
        o = (i - 1.5) * 0.55
        tx, ty = right[14 + i]
        pts = [(gx, y, zfk + 0.1), (gx + 1.0, y + 0.8, zfk + 0.3), (gx + 2.5 + o, g['CKB_Y1'] - 2, zfk + 0.3),
               (gx + 3 + o, g['CKB_Y1'] + 0.6, zfk - 1.5), (gx + 6 + o, web + o, 3.2), (strip - 4, web + o, 2.6),
               (strip + o, web + 3, 2.4), (strip + o, g['CHG'][3] - 4, 2.6), (strip + o, g['CHG'][3] + 3, zt + 1.5), (tx, ty, zt + 0.12)]
        S.tube(f'w_grove{i}', pts, 0.3, m.wires[col], root)
    # cell -> charger (red/black), charger -> Teensy VIN/GND/VUSB
    cx1, cy1 = g['CELL'][2] - 1.5, g['CELL'][3] - 10
    qx0, qy0, qx1, qy1 = g['CHG']
    for i, col in enumerate(('red', 'black')):
        pts = [(cx1, cy1 + i * 1.2, g['FLOOR'] + 1.8), (cx1 - 1, g['CKB_Y1'] - 1, g['FLOOR'] + 1.6 + g['CELL_T']),
               (qx1 - 3 - i * 1.5, web, 3.0), (qx0 + 5.5 + i * 1.5, qy1 - 6, g['Z_CHG'] + 4.6)]
        S.tube(f'w_cell{i}', pts, 0.4, m.wires[col], root)
    for i, col in enumerate(('red', 'black', 'orange')):
        tx, ty = left[-1 - i]
        pts = [(qx0 + 12 + i * 2, qy1 - 2, g['Z_CHG'] + 1.7), (qx0 + 12 + i * 2, qy1 + 0.6, g['Z_CHG'] + 3.5), (tx, ty, zt + 0.12)]
        S.tube(f'w_power{i}', pts, 0.3, m.wires[col], root)
    return root


class Case:
    def __init__(self, m, x0=0.0):
        st = json.load(open(os.path.join(MODEL, 'stack.json')))
        self.g = g = dict(st['params'], **st['layout'])
        self.N = st['numbers']
        self.W, self.H, self.T = g['BODY_W'], g['BODY_H'], g['T']
        self.root = S.empty('kit')
        self.root.location.x = x0
        self.o = dict(back_shell=stl(os.path.join(MODEL, 'scene', 'back_shell.stl'), 'back_shell', m.pla_in, self.root),
                      front_shell=stl(os.path.join(MODEL, 'scene', 'front_shell.stl'), 'front_shell', m.pla, self.root),
                      screen=screen(m, self.root, g), cardkb=cardkb(m, self.root, g), teensy=teensy(m, self.root, g),
                      charger=charger(m, self.root, g), cell=cell(m, self.root, g), wires=wires(m, self.root, g))
        self.base = {n: o.location.copy() for n, o in self.o.items()}

    def set(self, explode=0.0):
        for n, o in self.o.items():
            o.location = self.base[n] + Vector((0, 0, EXPLODE.get(n, 0) * explode))

    def hide(self, names):
        for n in names:
            for c in [self.o[n]] + list(self.o[n].children_recursive):
                c.hide_render = True


class Portrait:
    """the 63 x 135 custom-board design, outside only (its committed-layout STLs + screen picture + legends)"""

    def __init__(self, m, x0):
        st = json.load(open(os.path.join(PORTRAIT, 'stack.json')))
        self.W, self.H, self.T = st['body']
        self.root = S.empty('portrait')
        self.root.location.x = x0
        for n, mat in (('back_shell', m.hh_shell), ('front_plate', m.hh_plate), ('keycaps', m.hh_cap), ('lens', m.glass),
                       ('power_button', m.hh_cap)):
            stl(os.path.join(PORTRAIT, 'scene', n + '.stl'), 'pt_' + n, mat, self.root)
        x, y, z, w, h = st['screen']
        plane('pt_screen', x, y, x + w, y + h, z + 0.01, m.screen, self.root)
        zt = self.T + 0.02
        names = {'Bksp': '⌫', 'Enter': '⏎', 'Shift': '⇧', 'Space': ''}
        for k in st['keys']:
            lab = names.get(k['name'], k['name'])
            if lab:
                S.text('pt_lg', lab, k['x'], k['y'] - (0.6 if k['sym'] else 0), zt, 2.4 if len(lab) == 1 else 1.6, m.hh_legend, self.root)
            if k['sym']:
                S.text('pt_sy', k['sym'], k['x'], k['y'] + 1.6, zt, 1.3, m.hh_sym, self.root)


def dimension(x, y, z0, z1, label, mat, size=3.4):
    S.cube('dim_bar', x - 0.12, y - 0.12, z0, x + 0.12, y + 0.12, z1, mat)
    for z in (z0, z1):
        S.cube('dim_tick', x - 2.5, y - 0.12, z - 0.12, x + 2.5, y + 0.12, z + 0.12, mat)
    t = S.text('dim_txt', label, x - 3.5, y, (z0 + z1) / 2, size, mat, align='RIGHT')
    t.rotation_euler = (math.radians(90), 0, 0)


def leader(x0, y, x1, label, mat, align, z=14.0, size=4.2):
    S.cube('lead', min(x0, x1), y - 0.18, z, max(x0, x1), y + 0.18, z + 0.2, mat)
    S.cube('lead_dot', x0 - 0.7, y - 0.7, z, x0 + 0.7, y + 0.7, z + 0.2, mat)
    S.text('lead_txt', label, x1 + (1.5 if align == 'LEFT' else -1.5), y, z + 0.1, size, mat, align=align)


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
    m = materials()
    kc = Case(m)
    g, N = kc.g, kc.N
    W, H, T = kc.W, kc.H, kc.T
    cam = S.stage('cycles', samples, size)
    floor = bpy.data.objects['floor']
    floor.location = (W / 2, H / 2, -0.05)
    cap = f'kit case  {W:g} x {H:g} x {T:g} mm'
    if shot != 'kc_explode':
        kc.hide(['wires'])                                   # inside a closed case they are not seen; the x-ray shows them
    if shot == 'kc_hero':
        S.text('cap', cap, W / 2, -12, 0.1, 5.0, m.accent)
        S.aim(cam, (W / 2, H / 2 - 6, 4), 30, 40, 560, 70)
    elif shot == 'kc_front':
        S.text('cap', cap, W / 2, -10, 0.1, 5.0, m.accent)
        S.aim(cam, (W / 2, H / 2 - 5, 0), 0, 90, 680, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'kc_side':
        fm = floor.data.materials[0].node_tree.nodes['Principled BSDF']
        fm.inputs['Roughness'].default_value = 0.95
        fm.inputs['Base Color'].default_value = (0.008, 0.009, 0.012, 1)
        # lying flat, seen from its left side: its length runs across the picture (top end at the left), thickness up
        def facing(t):
            t.rotation_euler = (math.radians(90), 0, math.radians(-90))     # faces the camera at -x, reads left to right
            return t
        x, y = -2.0, -8.0
        S.cube('dim_bar', x - 0.15, y - 0.15, 0, x + 0.15, y + 0.15, T, m.accent)
        for z in (0, T):
            S.cube('dim_tick', x - 0.15, y - 2.5, z - 0.15, x + 0.15, y + 2.5, z + 0.15, m.accent)
        facing(S.text('dim_txt', f'{T:g} mm', x, y - 17, T / 2, 5.0, m.accent))
        facing(S.text('side_note', 'thickness set by the screen: lip 1.2 + panel 7.8 (header off) + air 0.2 + floor 1.6',
                      x, H / 2, T + 14, 3.6, m.label))
        facing(S.text('side_cap', cap, x, H / 2, T + 24, 4.6, m.accent))
        S.aim(cam, (0, H / 2 - 12, T / 2 + 9), -90, 3, 470, 70)
    elif shot == 'kc_explode':
        kc.hide(['wires'])
        kc.set(1.0)
        floor.location.z = -6
        S.text('cap', cap, W / 2, -16, 0.1, 5.5, m.accent)
        for n, label in (('back_shell', 'back shell'), ('cell', f"cell {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}  ~{N['cell']['mAh']:,} mAh"),
                         ('teensy', 'Teensy 4.1 + charger'), ('screen', '3.5" panel + CardKB'), ('front_shell', 'front shell')):
            z = EXPLODE[n] + (T if n == 'front_shell' else 4)
            t = S.text('ex_' + n, label, W + 30, H / 2, z, 5.5, m.label, align='LEFT')
            t.rotation_euler = (math.radians(90), 0, math.radians(32))
        S.aim(cam, (W / 2 + 34, H / 2, 56), 32, 22, 880, 70)
    elif shot == 'kc_xray':
        kc.hide(['front_shell'])
        kc.o['wires'].hide_render = False
        for c in kc.o['wires'].children_recursive:
            c.hide_render = False
        for c in kc.o['screen'].children_recursive:
            if c.name.startswith(('scr_lcd', 'scr_glass', 'scr_image')):
                c.data.materials[0] = m.ghost
        for c in kc.o['cardkb'].children_recursive:
            if c.type == 'MESH':
                c.data.materials.clear()
                c.data.materials.append(m.ghost)
        S.text('cap', cap, W / 2, -11, 0.1, 5.0, m.accent)
        z = T + 3
        L, R = -6, W + 6
        tx, ty = g['T41_CX'], g['T41_CY']
        leader(tx, H - 1, R, 'Teensy micro-USB (data + charging)', m.accent, 'LEFT', z)
        leader(tx, ty + 6, R, 'Teensy 4.1 (headers off, wires soldered)', m.accent, 'LEFT', z)
        bx, by = teensy_pin(g, D.TEENSY['button']['x'], D.TEENSY['button']['y'])
        leader(bx, by, R, 'program button: pin hole in the face', m.accent, 'LEFT', z)
        leader(g['T41_CX'], g['T41_Y0'] + 2, R, 'Teensy microSD (card in before closing)', m.accent, 'LEFT', z)
        q = g['CHG']
        leader((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, R, 'charger bay 36 x 23 x 6 (placeholder)', m.accent, 'LEFT', z)
        leader(W - 0.5, (q[1] + q[3]) / 2 + 6, R, 'slot for a slide switch (charger EN)', m.accent, 'LEFT', z, 3.8)
        leader(q[2] + 2, g['CHG'][1] + 12, R, 'wire channel: Grove + power', m.accent, 'LEFT', z, 3.8)
        c = g['CELL']
        leader(c[2] - 20, (c[1] + c[3]) / 2, R, f"cell under the CardKB: {g['CELL_T']:g} x {g['CELL_WD']} x {g['CELL_L']}, ~{N['cell']['mAh']:,} mAh", m.accent, 'LEFT', z)
        leader(g['CKB_X0'] + 6, g['CKB_Y0'] + 6, L, 'CardKB 88 x 54 (see-through)', m.label, 'RIGHT', z)
        leader(g['CKB_X0'] + 6, g['CKB_Y1'] - 6, L, 'Grove wires over its top-left corner', m.label, 'RIGHT', z, 3.8)
        leader(g['SCR_X0'] + 8, g['SCR_CY'], L, '3.5" panel 55.5 x 98 (see-through)', m.label, 'RIGHT', z)
        px, py = g['SCR_PADS'][0]
        leader(px, py, L, 'header off: wires from its pads', m.label, 'RIGHT', z, 3.8)
        hx, hy = g['SCR_HOLE_XY'][0]
        leader(hx, hy, L, "M2 screws through the panel's holes", m.label, 'RIGHT', z, 3.8)
        S.aim(cam, (W / 2 + 3, H / 2 - 4, 0), 0, 90, 720, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'kc_compare':
        gap = 30.0
        pt = Portrait(m, W + gap)
        S.text('cap', cap, W / 2, -12, 0.1, 4.6, m.accent)
        S.text('cap2', f'custom board  {pt.W:g} x {pt.H:g} x {pt.T:.1f} mm', W + gap + pt.W / 2, -12, 0.1, 4.6, m.label)
        span = W + gap + pt.W
        floor.location = (span / 2, H / 2, -0.05)
        S.aim(cam, (span / 2, H / 2 - 8, 4), 0, 58, 1500, 135)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
