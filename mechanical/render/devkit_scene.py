"""Blender scene of the Hamnix Micro development kit on a desk mat, for stills and a clip.

  blender -b --factory-startup -P devkit_scene.py -- SHOT OUT_DIR [--frames A B] [--size W H] [--samples N] [--force]

SHOTS: dk_top (from above), dk_hero (3/4), dk_screen (the panel close up), dk_lineage (the Feather beside the Teensy),
dk_pan (a slow 8 s pan, 240 frames).  Needs the textures devkit_assets.py writes (default
/var/tmp/hackerslide-agent/render/devkit, or $DK_ASSETS).  Units are millimetres; the mat's top is z = 0.

The parts: PJRC's Teensy 4.1 as the "Fully Loaded" board (24-pin headers and the 2 mm Ethernet header fitted, two
PSRAM chips underneath), the 3.5" ST7796U capacitive module (lcdwiki MSP3526 outline), a CardKB-type 50-key I2C
keyboard, the Feather nRF52840 Express, jumper wires, a 4-pin (Grove-type) cable, USB cables, a USB-A socket lead for
the host pads (not yet soldered), and a half-size breadboard that is not in the order but is how the parts would be
wired.  Sizes and where they come from: devkit_parts.py.  Everything is modelled here from published drawings and
photos; no third-party 3D model is used.  The screen picture is composited (devkit_screen.py): the Teensy port has not
run on hardware yet.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import devkit_parts as D   # noqa: E402
import scene as S          # noqa: E402  (materials, stage, camera helpers of the Linux-design scene)

A = os.environ.get('DK_ASSETS', '/var/tmp/hackerslide-agent/render/devkit')


# ------------------------------------------------------------------------------------------------- mesh helpers
def mesh(name, verts, faces, material, parent=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = S.link(bpy.data.objects.new(name, me), parent)
    o.data.materials.append(material)
    return o


def boxes(name, bs, material, parent=None):
    """Many axis-aligned boxes (x0, y0, z0, x1, y1, z1) as one mesh in the parent's frame."""
    v, f = [], []
    for x0, y0, z0, x1, y1, z1 in bs:
        n = len(v)
        v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f += [(n, n + 3, n + 2, n + 1), (n + 4, n + 5, n + 6, n + 7), (n, n + 1, n + 5, n + 4), (n + 1, n + 2, n + 6, n + 5),
              (n + 2, n + 3, n + 7, n + 6), (n + 3, n, n + 4, n + 7)]
    return mesh(name, v, f, material, parent)


def box(name, cx, cy, z0, l, w, h, material, parent=None, bevel=0.0):
    o = boxes(name, [(cx - l / 2, cy - w / 2, z0, cx + l / 2, cy + w / 2, z0 + h)], material, parent)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments = bevel, 2
    return o


def rrect(L, W, r, n=6):
    pts = []
    for cx, cy, a0 in ((L / 2 - r, W / 2 - r, 0), (-L / 2 + r, W / 2 - r, 90), (-L / 2 + r, -W / 2 + r, 180), (L / 2 - r, -W / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def prism(name, poly, z0, z1, material, parent=None):
    n = len(poly)
    v = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, material, parent)


def cyl(name, x, y, z0, h, d, material, parent=None, verts=24):
    pts = [(x + d / 2 * math.cos(2 * math.pi * i / verts), y + d / 2 * math.sin(2 * math.pi * i / verts)) for i in range(verts)]
    o = prism(name, pts, z0, z0 + h, material, parent)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def frame(name, x, y, z, rot_deg, parent=None):
    e = S.empty(name, parent)
    e.location = (x, y, z)
    e.rotation_euler = (0, 0, math.radians(rot_deg))
    return e


def world(e, p):
    """A point given in empty e's frame, in world coordinates (the scene's empties are not nested past one level)."""
    m = Matrix.Translation(e.location) @ e.rotation_euler.to_matrix().to_4x4()
    if e.parent:
        pe = e.parent
        m = Matrix.Translation(pe.location) @ pe.rotation_euler.to_matrix().to_4x4() @ m
    return m @ Vector(p)


# ------------------------------------------------------------------------------------------------- materials
def board_mat(name, top, L, W, edge, bottom=None, bottom_rgb=None, rough=0.42, coat=0.15):
    """Picture on the faces looking up (and down), mapped by the object's own x/y; plain colour on the sides."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / L, 1 / W, 1)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    def tex(path):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path, check_existing=True)
        t.extension = 'EXTEND'
        t.interpolation = 'Cubic'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t.outputs['Color']
    up = tex(top)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Normal'], sep.inputs['Vector'])
    is_up = nt.nodes.new('ShaderNodeMath'); is_up.operation = 'GREATER_THAN'; is_up.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs['Z'], is_up.inputs[0])
    is_dn = nt.nodes.new('ShaderNodeMath'); is_dn.operation = 'LESS_THAN'; is_dn.inputs[1].default_value = -0.5
    nt.links.new(sep.outputs['Z'], is_dn.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    m1.inputs['A'].default_value = (*edge, 1)
    nt.links.new(is_dn.outputs[0], m1.inputs['Factor'])
    if bottom:
        nt.links.new(tex(bottom), m1.inputs['B'])
    else:
        m1.inputs['B'].default_value = (*(bottom_rgb or edge), 1)
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'
    nt.links.new(is_up.outputs[0], m2.inputs['Factor'])
    nt.links.new(m1.outputs['Result'], m2.inputs['A'])
    nt.links.new(up, m2.inputs['B'])
    nt.links.new(m2.outputs['Result'], b.inputs['Base Color'])
    # gold where the picture is gold (red well above blue)
    rgb = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(m2.outputs['Result'], rgb.inputs['Color'])
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'
    nt.links.new(rgb.outputs['Red'], d.inputs[0]); nt.links.new(rgb.outputs['Blue'], d.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.3, 0.45
    nt.links.new(d.outputs[0], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Metallic'])
    ro = nt.nodes.new('ShaderNodeMapRange')
    ro.inputs['To Min'].default_value, ro.inputs['To Max'].default_value = rough, 0.25
    nt.links.new(mr.outputs['Result'], ro.inputs['Value'])
    nt.links.new(ro.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = coat
    return m


class M:
    """The scene's plain materials, made once."""

    def __init__(self):
        mat = S.mat
        self.gold = mat('gold', (0.95, 0.72, 0.36), 0.25, metal=1.0)
        self.tin = mat('tin', (0.78, 0.78, 0.80), 0.3, metal=1.0)
        self.steel = mat('steel', (0.62, 0.63, 0.66), 0.28, metal=1.0)
        self.brass = mat('brass', (0.80, 0.62, 0.30), 0.32, metal=1.0)
        self.black = mat('black_plastic', (0.018, 0.018, 0.02), 0.45)
        self.chip = mat('chip', (0.03, 0.03, 0.035), 0.35, coat=0.3)
        self.white = mat('white_plastic', (0.85, 0.85, 0.82), 0.5)
        self.cream = mat('cream', (0.86, 0.74, 0.46), 0.4)
        self.ceramic = mat('ceramic', (0.55, 0.46, 0.34), 0.5)
        self.lcd = mat('lcd_body', (0.02, 0.022, 0.025), 0.15, coat=1.0)
        self.flex = mat('flex', (0.85, 0.42, 0.08), 0.35, coat=0.4)
        self.cable = mat('cable', (0.03, 0.03, 0.035), 0.55)
        self.card = mat('card', (0.88, 0.85, 0.78), 0.8)
        self.ink = mat('ink', (0.02, 0.02, 0.025), 0.6)
        self.table = mat('table', (0.11, 0.075, 0.05), 0.55)
        self.wires = {c: mat('wire_' + c, rgb, 0.45) for c, rgb in dict(
            red=(0.55, 0.03, 0.02), black=(0.02, 0.02, 0.022), brown=(0.18, 0.07, 0.02), orange=(0.80, 0.25, 0.02),
            yellow=(0.80, 0.62, 0.02), green=(0.04, 0.38, 0.06), blue=(0.02, 0.10, 0.55), purple=(0.25, 0.05, 0.45),
            grey=(0.30, 0.30, 0.32), white=(0.80, 0.80, 0.78)).items()}


# ------------------------------------------------------------------------------------------------- the parts
def header_row(name, pts, z_pcb, t, m, parent, below=8.4, plastic=2.5, stub=1.2, up=False):
    """Male pins through the PCB at z_pcb (its underside), plastic and long ends below (or above when up)."""
    pins, body = [], []
    s = 0.32
    for x, y in pts:
        if up:
            pins.append((x - s, y - s, z_pcb - stub, x + s, y + s, z_pcb + t + plastic + 6.0))
            body.append((x - 1.27, y - 1.27, z_pcb + t, x + 1.27, y + 1.27, z_pcb + t + plastic))
        else:
            pins.append((x - s, y - s, z_pcb - below, x + s, y + s, z_pcb + t + stub))
            body.append((x - 1.27, y - 1.27, z_pcb - plastic, x + 1.27, y + 1.27, z_pcb))
    boxes(name + '_pins', pins, m.gold, parent)
    boxes(name + '_plastic', body, m.black, parent)


def teensy(m, parent):
    t = D.TEENSY
    T, z = t['T'], 0.0
    o = box('teensy_pcb', 0, 0, z, t['L'], t['W'], T, board_mat('teensy', f'{A}/teensy-top.png', t['L'], t['W'],
                                                                 (0.08, 0.30, 0.15), f'{A}/teensy-bottom.png'), parent)
    zt = T
    u = t['usb']
    box('teensy_usb', u['x'] + u['d'] / 2 - u['over'], 0, zt, u['d'], u['w'], u['h'], m.steel, parent, 0.3)
    sd = t['sd']
    box('teensy_sd', sd['x1'] - sd['l'] / 2, 0, zt, sd['l'], sd['w'], sd['h'], m.steel, parent, 0.15)
    box('teensy_sd_card_slot', sd['x1'] - 0.4, 0, zt + 0.3, 0.9, sd['w'] - 3.0, sd['h'] - 0.6, m.black, parent)
    c = t['mcu']
    box('teensy_mcu', c['x'], c['y'], zt, c['s'], c['s'], c['h'], m.chip, parent, 0.2)
    for i, ch in enumerate(t['chips']):
        box(f'teensy_chip{i}', ch['x'], ch['y'], zt, ch['l'], ch['w'], ch['h'], m.chip, parent, 0.1)
    cr = t['crystal']
    box('teensy_xtal', cr['x'], cr['y'], zt, cr['l'], cr['w'], cr['h'], m.tin, parent, 0.15)
    b = t['button']
    box('teensy_button_base', b['x'], b['y'], zt, b['l'], b['w'], 1.0, m.tin, parent, 0.1)
    box('teensy_button', b['x'], b['y'], zt + 1.0, b['l'] * 0.6, b['w'] * 0.55, b['h'] - 1.0, m.white, parent, 0.3)
    le = t['led']
    box('teensy_led', le['x'], le['y'], zt, 1.6, 0.8, 0.5, S.mat('led_orange', (1.0, 0.45, 0.05), 0.3, emit=((1.0, 0.45, 0.05), 6.0)), parent)
    for i in range(14):                                       # small passives
        x = -27 + (i * 7.3) % 50
        y = (-5.2, 4.8, -2.6, 2.4)[i % 4]
        if abs(x - c['x']) < 6.5 and abs(y) < 6.5 or x > 16:
            continue
        box(f'teensy_cap{i}', x, y, zt, 1.0, 0.5, 0.5, m.ceramic, parent)
    e = t['eth']                                               # 2 x 3, 2 mm pitch, pins up
    pts = [(e['x'] + i * e['pitch'], e['y'] - j * e['pitch']) for i in range(e['nx']) for j in range(e['ny'])]
    pins = [(x - 0.25, y - 0.25, -1.0, x + 0.25, y + 0.25, T + 2.0 + 4.0) for x, y in pts]
    boxes('teensy_eth_pins', pins, m.gold, parent)
    boxes('teensy_eth_plastic', [(e['x'] - 1.0, e['y'] - 2 * e['pitch'] - 1.0, T, e['x'] + e['pitch'] + 1.0, e['y'] + 1.0, T + 2.0)], m.black, parent)
    header_row('teensy_hdr', D.teensy_pins(), 0.0, T, m, parent, below=8.4, plastic=2.5)
    for i, p in enumerate(t['psram']):                         # underside: two SOIC-8 PSRAM chips
        box(f'teensy_psram{i}', p['x'], p['y'], -1.75, p['l'], p['w'] - 0.3, 1.75, m.chip, parent, 0.1)
        legs = []
        for k in range(4):
            x = p['x'] + (k - 1.5) * 1.27
            for sgn in (-1, 1):
                y = sgn * (p['w'] / 2 + 0.4)
                legs.append((x - 0.2, y - 0.6, -0.9, x + 0.2, y + 0.6, -0.05))
        boxes(f'teensy_psram{i}_legs', legs, m.tin, parent)
    return o


def feather(m, parent):
    f = D.FEATHER
    T = f['T']
    pcb = prism('feather_pcb', rrect(f['L'], f['W'], 2.0), 0, T, board_mat('feather', f'{A}/feather-top.png', f['L'], f['W'],
                                                                              (0.06, 0.14, 0.32), bottom_rgb=(0.06, 0.14, 0.32)), parent)
    u = f['usb']
    box('feather_usb', u['x'] + u['d'] / 2 - u['over'], u['y'], T, u['d'], u['w'], u['h'], m.steel, parent, 0.3)
    j = f['jst']
    box('feather_jst', j['x'], j['y'], T, j['l'], j['w'], j['h'], m.black, parent, 0.2)
    mo = f['module']
    # the module: a thin board of its own (dark, its antenna end bare) under a silver can
    box('feather_module_pcb', mo['x'], mo['y'], T, mo['l'], mo['w'], 0.6, S.mat('module_pcb', (0.03, 0.03, 0.035), 0.4), parent)
    box('feather_module_can', mo['x'] - 1.6, mo['y'], T + 0.6, mo['l'] - 3.6, mo['w'] - 0.6, mo['h'] - 0.6, m.tin, parent, 0.15)
    s = f['swd']
    box('feather_swd', s['x'], s['y'], T, s['l'], s['w'], s['h'], m.black, parent, 0.15)
    box('feather_neopixel', 5.0, 2.5, T, 5.0, 5.0, 1.5, m.white, parent, 0.2)
    box('feather_reset', -15.0, 6.0, T, 3.0, 2.0, 1.2, m.tin, parent)
    box('feather_reset_cap', -15.0, 6.0, T + 1.2, 1.4, 1.0, 0.5, m.black, parent)
    box('feather_user_sw', 8.0, -6.5, T, 3.0, 2.0, 1.2, m.tin, parent)
    box('feather_chg_led', -17.5, 3.0, T, 1.6, 0.8, 0.5, S.mat('led_red', (1, 0.1, 0.05), 0.3, emit=((1, 0.1, 0.05), 3)), parent)
    box('feather_reg', -10.0, -4.5, T, 3.0, 1.6, 1.1, m.chip, parent)
    box('feather_flash', -2.0, -5.0, T, 5.0, 4.0, 0.8, m.chip, parent)
    header_row('feather_hdr', D.feather_pins(), 0.0, T, m, parent, below=8.4, plastic=2.5)
    return pcb


def display(m, parent):
    d = D.DISPLAY
    T = d['T']
    box('display_pcb', 0, 0, 0, d['L'], d['W'], T, board_mat('display_pcb', f'{A}/display-pcb.png', d['L'], d['W'],
                                                               (0.05, 0.05, 0.055), bottom_rgb=(0.05, 0.05, 0.055)), parent)
    g = d['glass']
    gx = g['x0'] + g['l'] / 2
    box('display_lcd', gx, 0, T + 0.5, g['l'] - 0.4, g['w'] - 0.4, 2.5, S.mat('lcd_frame', (0.55, 0.56, 0.58), 0.35, metal=0.8), parent)
    box('display_glass', gx, 0, T + 3.5, g['l'], g['w'], 0.8, m.lcd, parent, 0.15)
    a = d['active']
    bpy.ops.mesh.primitive_plane_add(size=1, location=(a['cx'], 0, T + 4.31))
    scr = bpy.context.active_object
    scr.name = 'display_image'
    scr.scale = (a['l'], a['w'], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sm = S.image_mat('screen', f'{A}/screen.png', emit=0.9, rough=0.12)
    sm.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
    for n in sm.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Closest'                       # the panel's pixels stay square in the close-up
    scr.data.materials.append(sm)
    scr.parent = parent
    box('display_flex', g['x0'] + g['l'] + 1.0, 0, T, 2.0, 18.0, 0.15, m.flex, parent)
    h = d['header']
    pts = [(h['x'], (6.5 - i) * D.P) for i in range(h['n'])]
    header_row('display_hdr', pts, 0.0, T, m, parent, below=h['below'], plastic=2.5)
    box('display_sd', 0.0, d['W'] / 2 - 9.0, -1.9, 15.0, 14.5, 1.9, m.steel, parent)
    box('display_backchip', 25.0, -8.0, -1.2, 5.0, 5.0, 1.2, m.chip, parent)
    for i, (x, y) in enumerate(d['holes']):                   # brass standoffs to the mat, screw heads on top
        cyl(f'display_standoff{i}', x, y, -d['standoff'], d['standoff'], 5.5, m.brass, parent, verts=6)
        cyl(f'display_screw{i}', x, y, T, 1.8, 5.4, m.steel, parent)
    return pts


def keyboard(m, parent):
    k = D.KEYBOARD
    T = k['T']
    prism('keyboard_pcb', rrect(k['L'], k['W'], k['radius']), 0, T,
          board_mat('keyboard', f'{A}/keyboard-top.png', k['L'], k['W'], (0.85, 0.85, 0.82), bottom_rgb=(0.9, 0.9, 0.88), rough=0.5), parent)
    s = k['switch']
    bodies, plungers = [], []
    for _, x, y in D.keyboard_keys():
        bodies.append((x - s / 2, y - s / 2, T, x + s / 2, y + s / 2, T + 1.5))
    boxes('keyboard_switches', bodies, m.steel, parent)
    for i, (_, x, y) in enumerate(D.keyboard_keys()):
        plungers.append(cyl(f'key{i}', x, y, T + 1.5, 0.9, 2.3, m.cream, parent, verts=16))
    bpy.ops.object.select_all(action='DESELECT')
    for o in plungers:
        o.select_set(True)
    bpy.context.view_layer.objects.active = plungers[0]
    bpy.ops.object.join()
    plungers[0].name = 'keyboard_plungers'
    mc = k['mcu']
    box('keyboard_mcu', mc['x'], mc['y'], T, 7.0, 7.0, 1.2, m.chip, parent, 0.1)
    legs = []
    for i in range(8):
        o = (i - 3.5) * 0.8
        legs += [(mc['x'] + o - 0.15, mc['y'] - 4.4, T, mc['x'] + o + 0.15, mc['y'] - 3.5, T + 0.3),
                 (mc['x'] + o - 0.15, mc['y'] + 3.5, T, mc['x'] + o + 0.15, mc['y'] + 4.4, T + 0.3),
                 (mc['x'] - 4.4, mc['y'] + o - 0.15, T, mc['x'] - 3.5, mc['y'] + o + 0.15, T + 0.3),
                 (mc['x'] + 3.5, mc['y'] + o - 0.15, T, mc['x'] + 4.4, mc['y'] + o + 0.15, T + 0.3)]
    boxes('keyboard_mcu_legs', legs, m.tin, parent)
    le = k['led']
    box('keyboard_led', le['x'], le['y'], T, 2.0, 2.0, 0.9, m.white, parent)
    g = k['grove']                                             # 4-pin socket on the left edge, opening to the left
    box('keyboard_grove', g['x'] + 1.0, g['y'], T, 6.0, 10.0, 5.0, m.white, parent, 0.2)
    box('keyboard_grove_plug', g['x'] - 3.5, g['y'], T + 0.6, 4.0, 8.6, 3.8, m.white, parent, 0.2)
    for i in range(4):                                         # feet under the corners
        x, y = (k['L'] / 2 - 6) * (1 if i % 2 else -1), (k['W'] / 2 - 6) * (1 if i // 2 else -1)
        cyl(f'keyboard_foot{i}', x, y, -1.0, 1.0, 5.0, m.black, parent)
    return world(parent, (g['x'] - 5.5, g['y'], T + 2.5))


def breadboard(m, parent):
    b = D.BREADBOARD
    box('breadboard', 0, 0, 0, b['L'], b['W'], b['H'], board_mat('breadboard', f'{A}/breadboard-top.png', b['L'], b['W'],
                                                                  (0.86, 0.85, 0.80), bottom_rgb=(0.86, 0.85, 0.80), rough=0.55, coat=0.0), parent, 0.6)


def usb_plug(name, start, direction, m, cable_pts, a_type=False):
    """A micro-B plug (or a USB-A socket lead when a_type) whose metal end is at start, pointing into the connector
    against direction (a unit vector along the plug, away from the connector); the cable follows cable_pts."""
    d = Vector(direction).normalized()
    s = Vector(start)
    ang = math.atan2(d.y, d.x)
    e = S.empty(name)
    e.location = s
    e.rotation_euler = (0, 0, ang)
    if a_type:
        box(name + '_shell', -6.0, 0, -3.25, 12.0, 14.0, 6.5, m.steel, e, 0.2)
        box(name + '_tongue', -5.0, 0, -0.8, 10.0, 11.0, 1.6, m.white, e)
        box(name + '_mould', 9.0, 0, -4.5, 18.0, 17.0, 9.0, m.cable, e, 1.2)
        tail = 18.0
    else:
        box(name + '_metal', 2.5, 0, -0.9, 5.0, 6.8, 1.8, m.steel, e, 0.15)      # micro-B: 6.8 x 1.8 shell
        box(name + '_mould', 9.5, 0, -2.2, 9.0, 8.0, 4.4, m.cable, e, 1.0)
        box(name + '_relief', 16.5, 0, -1.6, 5.0, 4.6, 3.2, m.cable, e, 0.9)
        tail = 18.5
    p0 = s + d * tail
    rr = 1.5 if not a_type else 1.9
    poly_tube(name + '_cable', [tuple(p0)] + [tuple(p) for p in cable_pts], rr, m.cable, floor=-30)
    return e


def jumper_end(name, p, m, male, up=True):
    """A Dupont housing standing vertically: female hanging from a pin (top at p) or male in a breadboard hole
    (bottom at p).  Returns where the wire leaves it."""
    x, y, z = p
    if male:
        box(name, x, y, z + 0.0, 2.5, 2.5, 12.0, m.black, None, 0.15)
        boxes(name + '_pin', [(x - 0.3, y - 0.3, z - 3.0, x + 0.3, y + 0.3, z + 0.5)], m.gold)
        return (x, y, z + 12.0)
    box(name, x, y, z - 14.0, 2.5, 2.5, 14.0, m.black, None, 0.15)
    return (x, y, z - 14.0)


def spline(pts, n=16, floor=0.0):
    """Catmull-Rom through pts, sampled n times per span, kept at or above floor (a Bezier with automatic handles
    swings under the mat where a wire rises steeply from it)."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            q = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            q.z = max(q.z, floor)
            out.append(q)
    out.append(P[-2])
    return out


def poly_tube(name, pts, radius, material, floor=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    q = spline(pts, floor=radius if floor is None else floor)
    sp.points.add(len(q) - 1)
    for p, v in zip(sp.points, q):
        p.co = (v.x, v.y, v.z, 1)
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    o = S.link(bpy.data.objects.new(name, cu))
    o.data.materials.append(material)
    return o


def ribbon(centre, o):
    """The centre line moved o to the right of its direction (a flat cable's wires), mitred at the corners so the
    wires keep their spacing round a bend."""
    def right(a, b):
        t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        return Vector((t.y, -t.x, 0))
    out = []
    for i, p in enumerate(centre):
        ns = [right(centre[i - 1], p)] if i else []
        ns += [right(p, centre[i + 1])] if i < len(centre) - 1 else []
        n = sum(ns, Vector()).normalized()
        k = 1.0 / max(0.5, n.dot(ns[0]))
        out.append((p[0] + o * k * n.x, p[1] + o * k * n.y, p[2]))
    return out


def points_tube(name, pts, radius, material):
    """A wire through the given points as they are (already smooth)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (v[0], v[1], v[2], 1)
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    o = S.link(bpy.data.objects.new(name, cu))
    o.data.materials.append(material)
    return o


def wire(name, pts, colour, m, r=0.65):
    poly_tube(name, pts, r, m.wires[colour])


# ------------------------------------------------------------------------------------------------- the kit
class Kit:
    def __init__(self):
        m = self.m = M()
        L = D.LAYOUT
        # table and mat
        S.cube('table', -1500, -1500, -22, 1500, 1500, -2.0, m.table)
        mw, mh, mt = D.MAT
        box('mat', 0, 0, -mt, mw, mh, mt, board_mat('mat', f'{A}/mat.png', mw, mh, (0.10, 0.16, 0.14), rough=0.8, coat=0.0), None, 1.0)
        # display on its standoffs
        dx, dy, dr = L['display']
        self.display = frame('display', dx, dy, D.DISPLAY['standoff'], dr)
        dpins = display(m, self.display)
        # keyboard flat on its feet
        kx, ky, kr = L['keyboard']
        self.keyboard = frame('keyboard', kx, ky, 1.0, kr)
        grove_exit = keyboard(m, self.keyboard)
        # breadboard with the Teensy in it; the Teensy's USB end towards +Y (rotation -90)
        bx, by, br = L['breadboard']
        bb = frame('breadboard', bx, by, 0, -90)
        breadboard(m, bb)
        bh = D.BREADBOARD['H']
        self.teensy = frame('teensy', 0, D.TEENSY_ON_BB, bh + 2.5, 0, bb)
        teensy(m, self.teensy)
        self.bb = bb
        # Feather on its pins, USB towards +Y
        fx, fy, fr = L['feather']
        self.feather = frame('feather', fx, fy, 8.4, -90)
        feather(m, self.feather)
        self.wires(dpins, grove_exit)
        self.cables()
        self.cards = self.lineage_cards()

    def hole(self, pin_index, row, col):
        """World position of breadboard hole in the strip of Teensy pin pin_index (0 = USB end) on row +1/-1 (Teensy
        local +Y / -Y), column index into D.BB_COLS."""
        x = (pin_index - 11.5) * D.P
        return world(self.bb, (x, D.BB_COLS[col], D.BREADBOARD['H']))

    def wires(self, dpins, grove_exit):
        """Loose Dupont jumpers from the display's header to the breadboard, and the keyboard's 4-wire cable.

        Each jumper has its own seeded length (about 12-13 cm between its housings, so it has slack), its housings
        sit at slightly different angles, and its shape is settled by devkit_wires.relax(): gravity, length,
        bending stiffness, the mat, the parts' boxes and a wire's thickness of clearance to every other wire.
        check_wires() tests the result."""
        import random
        import devkit_wires as DW
        m = self.m
        left, right = -1, 1
        # Display pin -> (Teensy row, pin index from the USB end, breadboard column, colour).  A proposal drawn for
        # the picture (bom/devkit/README.md); the left row (-Y) faces the display.  3.3V: the up row's index 14.
        plan = {'VCC': (right, 14, 9, 'red'), 'GND': (left, 1, 0, 'black'), 'LCD_CS': (right, 11, 9, 'orange'),
                'LCD_RST': (right, 9, 9, 'brown'), 'LCD_RS': (right, 10, 9, 'yellow'), 'SDI': (right, 12, 9, 'green'),
                'SCK': (left, 13, 0, 'blue'), 'LED': (right, 8, 9, 'white'), 'SDO': (right, 13, 9, 'purple'),
                'CTP_SCL': (left, 10, 0, 'grey'), 'CTP_RST': (left, 6, 0, 'brown'), 'CTP_SDA': (left, 9, 0, 'white'),
                'CTP_INT': (left, 5, 0, 'orange')}
        self.housings = {}
        specs = []

        def housing(name, pivot, axis, male):
            """A Dupont housing on a pin, tilted along axis (a unit vector near +Z); returns where the wire leaves it."""
            ax = Vector(axis).normalized()
            o = box(name, 0, 0, 0 if male else -14.0, 2.5, 2.5, 12.0 if male else 14.0, m.black, None, 0.15)
            o.location = pivot
            o.rotation_euler = Vector((0, 0, 1)).rotation_difference(ax).to_euler()
            if male:
                boxes(name + '_pin', [(pivot[0] - 0.3, pivot[1] - 0.3, pivot[2] - 3.0, pivot[0] + 0.3, pivot[1] + 0.3, pivot[2] + 0.5)], m.gold)
            rot = o.rotation_euler.to_matrix()
            zs = (0.0, 12.0) if male else (-14.0, 0.0)
            cs = [Vector(pivot) + rot @ Vector((x, y, z)) for x in (-1.25, 1.25) for y in (-1.25, 1.25) for z in zs]
            self.housings[name] = (min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs),
                                   max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))
            return Vector(pivot) + ax * (12.0 if male else -14.0), ax

        used = [(k, n) for k, n in enumerate(D.DISPLAY['pins']) if n in plan]
        for k, name in used:
            row, idx, col, colour = plan[name]
            rng = random.Random(f'jumper-{k}')
            px, py = dpins[k]
            s, sax = housing(f'dj_f{k}', tuple(world(self.display, (px, py, -2.5))), DW.tilt_x(rng, 12, sign=1), male=False)
            e, eax = housing(f'dj_m{k}', tuple(self.hole(idx, row, col)), DW.tilt_x(rng, 10), male=True)
            length = max(rng.uniform(118, 134), 1.3 * (e - s).length)
            specs.append(dict(name=f'dj_w{k}', start=tuple(s), dstart=tuple(-sax), end=tuple(e), dend=tuple(eax),
                              length=length, r=0.65, colour=colour, own=(f'dj_f{k}', f'dj_m{k}'), lead=[]))
        # the keyboard's 4-wire cable: G (black), 5V (red, to 3.3 V here: see the README), SDA (yellow), SCL (white).
        # Flat as far as the breadboard's corner, then four loose wires.
        gx, gy, gz = grove_exit
        r = 0.55
        centre = [(gx - 6, gy, 2.5), (gx - 13, gy, r), (-114, -64, r), (-114, -84, r), (-100, -100, r), (-30, -101, r),
                  (10, -86, r), (22, -66, r), (26, -50, r), (28, -38, r)]
        statics = []
        for i, (colour, idx) in enumerate((('black', 14), ('red', 2), ('yellow', 8), ('white', 7))):
            o = (i - 1.5) * 1.5
            rng = random.Random(f'kb-{i}')
            lead = spline([(gx, gy + o, gz)] + ribbon(centre, o), floor=r)
            e, eax = housing(f'kb_m{i}', tuple(self.hole(idx, left, 0)), DW.tilt_x(rng, 10), male=True)
            s = lead[-1]
            length = max(rng.uniform(95, 110), 1.45 * (e - s).length)
            specs.append(dict(name=f'kb_w{i}', start=tuple(s), dstart=tuple((lead[-1] - lead[-4]).normalized()), end=tuple(e),
                              dend=tuple(eax), length=length, r=r, colour=colour, own=(f'kb_m{i}',), lead=lead))
            statics.append((np.array([tuple(p) for p in lead[:-24]]), r))
        obs = self.obstacles()
        shapes = DW.relax_cached(specs, obs, statics, A, log=lambda t: print(t, flush=True))
        for sp, pts in zip(specs, shapes):
            body = [Vector(p) for p in pts]
            sp['final'] = sp['lead'][:-1] + body
            dense = []
            for a_, b_ in zip(sp['final'][:-1], sp['final'][1:]):
                dense += [a_, (a_ + b_) * 0.5]
            sp['samples'] = dense + [sp['final'][-1]]
            points_tube(sp['name'], sp['final'], sp['r'], m.wires[sp['colour']])
        self.wire_specs = specs

    @staticmethod
    def hits(sp, obs):
        r = sp['r'] + 0.2
        out = []
        for name, x0, y0, z0, x1, y1, z1 in obs:
            if name in sp['own']:
                continue
            h = [p for p in sp['samples'] if x0 - r < p.x < x1 + r and y0 - r < p.y < y1 + r and z0 - r < p.z < z1 + r]
            if h:
                out.append((name, h))
        return out

    @staticmethod
    def closest(a, b):
        A = np.array([tuple(p) for p in a['samples']])
        B = np.array([tuple(p) for p in b['samples']])
        d = np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1))
        i, j = np.unravel_index(np.argmin(d), d.shape)
        return float(d[i, j]), Vector(A[i])

    @classmethod
    def min_dist(cls, a, b):
        return cls.closest(a, b)[0]

    def obstacles(self):
        """Axis-aligned boxes (name, x0, y0, z0, x1, y1, z1) of everything a wire must keep clear of."""
        bx, by, _ = D.LAYOUT['breadboard']
        bb = D.BREADBOARD
        t = D.TEENSY
        out = [('breadboard', bx - bb['W'] / 2, by - bb['L'] / 2, 0, bx + bb['W'] / 2, by + bb['L'] / 2, bb['H'])]
        tx = bx + D.TEENSY_ON_BB
        out.append(('teensy', tx - t['W'] / 2, by - t['L'] / 2 - 0.5, bb['H'], tx + t['W'] / 2, by + t['L'] / 2 + 1.0, 19.0))
        dx, dy, _ = D.LAYOUT['display']
        d = D.DISPLAY
        zs = d['standoff']
        out.append(('display', dx - d['L'] / 2, dy - d['W'] / 2, zs - 2.6, dx + d['L'] / 2, dy + d['W'] / 2, zs + 6.0))
        for i, (x, y) in enumerate(d['holes']):
            out.append((f'standoff{i}', dx + x - 2.8, dy + y - 2.8, 0, dx + x + 2.8, dy + y + 2.8, zs))
        out.append(('display_header', dx + d['header']['x'] - 1.3, dy - 18.0, zs - d['header']['below'], dx + d['header']['x'] + 1.3,
                    dy + 18.0, zs))
        kx, ky, _ = D.LAYOUT['keyboard']
        k = D.KEYBOARD
        out.append(('keyboard', kx - k['L'] / 2, ky - k['W'] / 2, 0, kx + k['L'] / 2, ky + k['W'] / 2, 4.8))
        fx, fy, _ = D.LAYOUT['feather']
        f = D.FEATHER
        out.append(('feather', fx - f['W'] / 2, fy - f['L'] / 2 - 1, 0, fx + f['W'] / 2, fy + f['L'] / 2 + 1, 15.0))
        out.append(('teensy_usb_plug', tx - 4.5, by + t['L'] / 2, bb['H'], tx + 4.5, by + t['L'] / 2 + 22.0, 17.5))
        for name, x, y in (('card_feather', 150, -50), ('card_teensy', 68, -50)):
            out.append((name, x - 29, y - 6.5, 0, x + 29, y + 6.5, 0.3))
        for name, (x0, y0, z0, x1, y1, z1) in self.housings.items():
            out.append((name, x0, y0, z0, x1, y1, z1))
        return out

    def check_wires(self):
        """Every wire against every box (with 0.2 mm to spare) and against every other wire; prints what touches."""
        bad = 0
        obs = self.obstacles()
        for sp in self.wire_specs:
            for name, h in self.hits(sp, obs):
                bad += 1
                print(f'CHECK {sp["name"]} touches {name} at ({h[0].x:.1f}, {h[0].y:.1f}, {h[0].z:.1f}) [{len(h)} samples]')
        for i, a in enumerate(self.wire_specs):
            for b in self.wire_specs[i + 1:]:
                dmin, p = self.closest(a, b)
                if dmin < a['r'] + b['r'] + 0.1:
                    bad += 1
                    print(f'CHECK {a["name"]} touches {b["name"]} ({dmin:.2f} mm) at ({p.x:.1f}, {p.y:.1f}, {p.z:.1f})')
        print(f'CHECK done: {bad} problems', flush=True)
        return bad

    def cables(self):
        m = self.m
        t = D.TEENSY
        tz = D.BREADBOARD['H'] + 2.5 + t['T'] + t['usb']['h'] / 2
        tusb = world(self.teensy, (t['usb']['x'] - t['usb']['over'], 0, 0))
        usb_plug('teensy_usb_plug', (tusb.x, tusb.y, tz), (0, 1, 0), m,
                 [(tusb.x + 2, tusb.y + 45, 3.0), (tusb.x - 10, tusb.y + 90, 1.6), (tusb.x - 28, 132, 1.6), (tusb.x - 34, 168, -0.4), (tusb.x - 45, 280, -0.4)])
        f = D.FEATHER
        fz = 8.4 + f['T'] + f['usb']['h'] / 2
        fusb = world(self.feather, (f['usb']['x'] - f['usb']['over'], f['usb']['y'], 0))
        usb_plug('feather_usb_plug', (fusb.x, fusb.y, fz), (0, 1, 0), m,
                 [(fusb.x + 3, fusb.y + 45, 3.0), (fusb.x + 20, fusb.y + 90, 1.6), (fusb.x + 32, 132, 1.6), (fusb.x + 38, 168, -0.4), (fusb.x + 55, 280, -0.4)])
        # the USB-A socket lead for the host pads, its four wires stripped and tinned, waiting to be soldered
        hx, hy, hr = D.LAYOUT['hostlead']
        a = math.radians(hr)
        d = (math.cos(a), math.sin(a), 0)
        sock = Vector((hx, hy, 4.5))
        back = sock + Vector(d) * 18
        mid = Vector((118, -70, 2.2))
        usb_plug('host_lead', tuple(sock), d, m, [tuple(back + Vector(d) * 25 + Vector((0, 0, -2.4))), tuple(mid)], a_type=True)
        for i, colour in enumerate(('red', 'white', 'green', 'black')):
            o = (i - 1.5) * 2.2
            tip = Vector((106 + o * 0.4, -46 + o, 0.7))
            wire(f'host_w{i}', [tuple(mid), (mid.x - 4, mid.y + 5 + o * 0.3, 0.8), tuple(tip)], colour, m, r=0.6)
            poly_tube(f'host_tin{i}', [tuple(tip), tuple(tip + Vector((-3.0, 2.5, 0)))], 0.35, m.tin)

    def lineage_cards(self):
        m = self.m
        out = []
        for name, text, x, y in (('card_feather', 'first real board', 150, -50), ('card_teensy', 'next: Teensy 4.1 + 32 MB', 68, -50)):
            c = box(name, x, y, 0, 58, 13, 0.3, m.card, None, 0.2)
            t = S.text(name + '_text', text, x, y, 0.32, 4.2, m.ink)
            t.data.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf', check_existing=True)
            out += [c, t]
        return out

    def show_cards(self, on):
        for o in self.cards:
            o.hide_render = not on


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------------------------------------- shots
SCR = Vector((D.LAYOUT['display'][0] + D.DISPLAY['active']['cx'], D.LAYOUT['display'][1], D.DISPLAY['standoff'] + 6))


def s_top(u):
    return dict(target=(0, 0, 0), az=0, el=89.9, dist=760, lens=50)


def s_hero(u):
    return dict(target=(4, 14, 8), az=22, el=31, dist=520, lens=55)


def s_screen(u):
    return dict(target=tuple(SCR + Vector((1, -1, 0))), az=-3, el=62, dist=215, lens=70)


def s_lineage(u):
    return dict(target=(108, -12, 8), az=12, el=38, dist=300, lens=60, cards=True)


def s_pan(u):
    e = S.ease(u)
    return dict(target=(lerp(-5, 30, e), lerp(5, -5, e), 6), az=lerp(-48, 26, e), el=lerp(42, 30, e), dist=lerp(700, 600, e), lens=55)


def s_wires(u):
    """A check shot, low over the mat at the breadboard, to see that the wires clear everything."""
    return dict(target=(45, 12, 12), az=-62 + 30 * u, el=10, dist=230, lens=50)


SHOTS = {'dk_wires': (s_wires, 2), 'dk_top': (s_top, 1), 'dk_hero': (s_hero, 1), 'dk_screen': (s_screen, 1), 'dk_lineage': (s_lineage, 1),
         'dk_pan': (s_pan, 240)}


def lights(target):
    """The Linux-design scene's three soft lights, moved and scaled to this larger set."""
    t = Vector(target)
    for name, loc, k in (('key', (-260, -260, 520), 4.0), ('fill', (520, -120, 300), 2.4), ('rim', (120, 480, 260), 2.6)):
        o = bpy.data.objects[name]
        o.location = t + Vector(loc)
        o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler()
        o.data.energy *= k
        o.data.size *= 1.6
        o.data.size_y *= 1.6


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, out = argv[0], argv[1]

    def arg(name, n, default):
        if name in argv:
            i = argv.index(name)
            return [type(default[0])(v) for v in argv[i + 1:i + 1 + n]]
        return default
    fn, total = SHOTS[shot]
    a, b = arg('--frames', 2, [0, total - 1])
    size = arg('--size', 2, [1920, 1080])
    samples = arg('--samples', 1, [128])[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit = Kit()
    if kit.check_wires() and '--check' in argv:
        sys.exit(1)
    if '--check' in argv:
        return
    cam = S.stage('cycles', samples, size, floor=False)
    lights((20, 0, 0))
    os.makedirs(out, exist_ok=True)
    for f in range(a, b + 1):
        path = os.path.join(out, f'{shot}-{f:04d}.png')
        if os.path.exists(path) and '--force' not in argv:
            continue
        st = fn(f / max(1, total - 1))
        kit.show_cards(st.get('cards', False))
        S.aim(cam, st['target'], st['az'], st['el'], st['dist'], st.get('lens', 70))
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print('FRAME', shot, f, flush=True)


if __name__ == '__main__':
    main()
