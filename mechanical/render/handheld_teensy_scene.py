"""Blender scene: today's portrait handheld (63 mm) beside the TEENSY VARIANT (a concept, branch teensy-variant), for stills.

  blender -b --factory-startup -P handheld_teensy_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: tv_hero tv_front tv_side tv_explode tv_xray

Today's body: the committed STLs of mechanical/handheld_portrait/ and KiCad's GLB of hardware/handheld/handheld.kicad_pcb with
its textures.  The variant: the STLs and stack.json of mechanical/src/handheld_teensy.py (mechanical/handheld_teensy/); its
main board is the variant outline in plain solder mask (not laid out) carrying today's parts, moved or left out as that
script says; the Teensy 4.1 is drawn as in the development-kit scene (devkit_parts.py sizes) without headers, its edge
pins wired to pads on the main board.  Assets: handheld_teensy_assets.sh.  Screen: a frame of the Flick-style shell,
composited (neither device is built).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S  # noqa: E402
import devkit_parts as D  # noqa: E402
import devkit_scene as DKS  # noqa: E402  (box, board picture material, the plain materials)

A = os.environ.get('TV_ASSETS', '/var/tmp/hackerslide-agent/render/teensy-variant/assets')
TODAY = os.path.join(HERE, '..', 'handheld_portrait')
VARIANT = os.path.join(HERE, '..', 'handheld_teensy')
GAP = 30.0
# exploded view: how far each part rises (mm); the keys go high enough that, seen from above the front, they clear the Teensy
EXPLODE = {'back_shell': 0, 'speaker': 18, 'board': 18, 'teensy': 18, 'wires': 18, 'cell': 7, 'membrane': 68, 'keycaps': 78,
           'legends': 78, 'panel': 96, 'lens': 96, 'screen': 96, 'front_plate': 116, 'power_button': 18}
FRONT = ('front_plate', 'keycaps', 'legends', 'membrane', 'lens', 'screen')     # hidden in the x-ray; the panel stays as a ghost
SHOTS = ('tv_hero', 'tv_front', 'tv_side', 'tv_explode', 'tv_xray')


def materials():
    m = DKS.M()
    m.shell = S.mat('hh_shell', (0.10, 0.105, 0.115), 0.42, coat=0.25)
    m.plate = S.mat('hh_plate', (0.05, 0.052, 0.058), 0.35, coat=0.35)
    m.cap = S.mat('hh_cap', (0.13, 0.135, 0.145), 0.5, coat=0.1)
    m.legend = S.mat('hh_legend', (0.88, 0.89, 0.86), 0.5, emit=((0.88, 0.89, 0.86), 0.15))
    m.sym = S.mat('hh_sym', (0.95, 0.62, 0.18), 0.5, emit=((0.95, 0.62, 0.18), 0.25))
    m.membrane = S.mat('hh_membrane', (0.03, 0.03, 0.035), 0.7)
    m.cell = S.mat('hh_cell', (0.70, 0.71, 0.74), 0.35, metal=0.6)
    m.speaker = S.mat('hh_speaker', (0.08, 0.08, 0.09), 0.5)
    m.panel = S.mat('hh_panel', (0.55, 0.56, 0.58), 0.4, metal=0.6)
    m.lens = S.mat('hh_lens', (0.004, 0.004, 0.006), 0.18, coat=0.3)
    m.button = S.mat('hh_button', (0.16, 0.17, 0.18), 0.4)
    m.mask = S.mat('tv_mask', (0.03, 0.20, 0.08), 0.4, coat=0.3)
    m.screen = S.image_mat('hh_screen', os.path.join(A, 'screen.png'), emit=1.3, rough=0.85)
    m.label = S.mat('tv_label', (0.92, 0.92, 0.9), 0.5, emit=((0.92, 0.92, 0.9), 0.8))
    m.accent = S.mat('tv_accent', (0.95, 0.62, 0.18), 0.5, emit=((0.95, 0.62, 0.18), 0.9))
    m.ink = S.mat('tv_ink', (0.02, 0.02, 0.025), 0.6)
    m.ghost = S.mat('tv_ghost', (0.55, 0.75, 1.0), 0.2, emit=((0.55, 0.75, 1.0), 0.15), alpha=0.16)
    m.teensy = DKS.board_mat('teensy_pcb', os.path.join(A, 'teensy-top.png'), D.TEENSY['L'], D.TEENSY['W'], (0.08, 0.30, 0.15),
                             os.path.join(A, 'teensy-bottom.png'))
    return m


def stl(model, name, material, parent, tag):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=os.path.join(model, 'scene', name + '.stl'))
    o = (set(bpy.data.objects) - before).pop()
    o.name = f'{tag}_{name}'
    o.data.materials.append(material)
    S.smooth(o)
    o.parent = parent
    return o


def glb(st, parent, tag):
    """KiCad's GLB (metres, x = pcb x, y = -pcb y, z = 0 at the board's bottom face) under a mm holder; returns the holder,
    the board body and the part objects by reference"""
    x0, y0 = st['pcb_origin']
    holder = S.empty(f'{tag}_board', parent)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, 'board.glb'))
    new = list(set(bpy.data.objects) - before)
    r = S.empty(f'{tag}_board_root', holder)
    r.scale = (1000, 1000, 1000)
    r.location = (-x0, y0, st['z']['pcb'])
    meshes = [o for o in new if o.type == 'MESH']
    body = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y)
    for o in new:
        if o.parent is None:
            o.parent = r
    for o in meshes:
        if o is not body:
            for s in o.material_slots:
                if s.material and not s.material.get('fixed'):
                    S.fix_part_material(s.material)
                    s.material['fixed'] = True
    parts = {o.name.split('.')[0]: o for o in new if o is not body and o.parent and o.parent.name.split('.')[0] == 'Node_0'}
    return holder, body, parts


def drop(o):
    for c in list(o.children_recursive) + [o]:
        bpy.data.objects.remove(c, do_unlink=True)


def teensy(m, parent, t):
    """PJRC's Teensy 4.1 without headers, turned so its USB faces +x; frame: PCB underside at z = 0"""
    T = D.TEENSY
    root = S.empty('teensy', parent)
    root.location = (t['cx'], t['cy'], t['z'])
    root.rotation_euler = (0, 0, math.radians(t['turned']))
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
    for x, y in D.teensy_pins():                       # solder fillets where the wires go in
        box('teensy_joint', x, y, zt, 1.3, 1.3, 0.12, m.tin, root, 0.05)
    return root


WIRE_COLOUR = {'GND': 'black', 'VIN': 'red', '3V3': 'orange'}
CYCLE = ['blue', 'green', 'yellow', 'white', 'purple', 'grey', 'brown']


def wires(m, parent, st):
    root = S.empty('wires', parent)
    zb = st['z']['pcb_top']
    for i, w in enumerate(st['wires']):
        x, y0, y1, z0, z1 = w['x'], w['y0'], w['y1'], w['z0'], w['z1']
        s = 1 if y1 > y0 else -1
        pk = max(z0, z1) + 0.8
        pts = [(x, y0, z0 + 0.12), (x, y0 + s * 0.3, z0 + 0.6), (x, (y0 + y1) / 2, pk), (x, y1 - s * 0.3, z1 + 0.55), (x, y1, z1 + 0.12)]
        col = WIRE_COLOUR.get(w['pin'], CYCLE[i % len(CYCLE)])
        S.tube(f'wire_{i}', pts, 0.25, m.wires[col], root)
        S.cube(f'pad_{i}', x - 0.5, y1 - 0.65, zb, x + 0.5, y1 + 0.65, zb + 0.06, m.tin, root)
    return root


class Device:
    def __init__(self, tag, model, x0, m, variant=False):
        self.st = st = json.load(open(os.path.join(model, 'stack.json')))
        self.W, self.H, self.T = st['body']
        self.x0 = x0
        self.root = S.empty(tag)
        self.root.location.x = x0
        self.o = {}
        for n, mat in (('back_shell', m.shell), ('front_plate', m.plate), ('keycaps', m.cap), ('membrane', m.membrane),
                       ('cell', m.cell), ('speaker', m.speaker), ('panel', m.panel), ('lens', m.lens), ('power_button', m.button)):
            self.o[n] = stl(model, n, mat, self.root, tag)
        holder, body, parts = glb(st, self.root, tag)
        if variant:
            drop(body)
            b = stl(model, 'board', m.mask, holder, tag)
            b.name = f'{tag}_board_mask'
            off = st['part_offsets']
            for ref, o in parts.items():
                if ref in off:
                    o.location.x += off[ref][0] / 1000
                    o.location.y += off[ref][1] / 1000
                else:
                    drop(o)
            zb = st['z']['pcb_top']
            for i, (x, y) in enumerate(st['switches']):       # the key switches' lands (today's board shows them in its picture)
                S.cube(f'{tag}_land{i}', x - 1.6, y - 1.6, zb, x + 1.6, y + 1.6, zb + 0.04, m.gold, holder)
            self.o['teensy'] = teensy(m, self.root, st['numbers']['teensy'])
            self.o['wires'] = wires(m, self.root, st)
        else:
            body.data.materials.clear()
            body.data.materials.append(S.board_mat(f'{tag}_board_tex', os.path.join(A, 'board')))
        self.o['board'] = holder
        x, y, z, w, h = st['screen']
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x + w / 2, y + h / 2, z + 0.01))
        o = bpy.context.active_object
        o.name = f'{tag}_screen'
        o.scale = (w, h, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(m.screen)
        o.parent = self.root
        self.o['screen'] = o
        self.o['legends'] = self.legends(m, tag)
        self.base = {n: o.location.copy() for n, o in self.o.items()}

    def legends(self, m, tag):
        root = S.empty(f'{tag}_legends', self.root)
        z = self.T + 0.02
        names = {'Bksp': '⌫', 'Enter': '⏎', 'Shift': '⇧', 'Space': ''}
        for k in self.st['keys']:
            lab = names.get(k['name'], k['name'])
            if lab:
                S.text(f'{tag}_lg_' + k['name'], lab, k['x'], k['y'] - (0.6 if k['sym'] else 0), z, 2.4 if len(lab) == 1 else 1.6, m.legend, root)
            if k['sym']:
                S.text(f'{tag}_sy_' + k['name'], k['sym'], k['x'], k['y'] + 1.6, z, 1.3, m.sym, root)
        return root

    def set(self, explode=0.0):
        for n, o in self.o.items():
            o.location = self.base[n] + Vector((0, 0, EXPLODE.get(n, 0) * explode))

    def hide(self, names):
        for n in names:
            if n in self.o:
                for c in [self.o[n]] + list(self.o[n].children_recursive):
                    c.hide_render = True


def dimension(x, y, z0, z1, label, mat):
    S.cube('dim_bar', x - 0.12, y - 0.12, z0, x + 0.12, y + 0.12, z1, mat)
    for z in (z0, z1):
        S.cube('dim_tick', x - 2.5, y - 0.12, z - 0.12, x + 2.5, y + 0.12, z + 0.12, mat)
    t = S.text('dim_txt', label, x - 3.5, y, (z0 + z1) / 2, 3.4, mat, align='RIGHT')
    t.rotation_euler = (math.radians(90), 0, 0)


def leader(x0, y, x1, label, mat, align):
    S.cube('lead', min(x0, x1), y - 0.18, 14.0, max(x0, x1), y + 0.18, 14.2, mat)
    S.cube('lead_dot', x0 - 0.7, y - 0.7, 14.0, x0 + 0.7, y + 0.7, 14.2, mat)
    S.text('lead_txt', label, x1 + (1.5 if align == 'LEFT' else -1.5), y, 14.1, 3.6, mat, align=align)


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
    today = Device('today', TODAY, 0.0, m)
    var = Device('variant', VARIANT, today.W + GAP, m, variant=True)
    N = var.st['numbers']
    span = var.x0 + var.W
    mid = span / 2
    H = today.H
    cam = S.stage('cycles', samples, size)
    floor = bpy.data.objects['floor']
    floor.location = (mid, H / 2, -0.05)
    cap_today = f'today  {today.W:.0f} x {today.H:.0f} x {today.T:.1f} mm'
    cap_var = f'Teensy 4.1 variant  {var.W:g} x {var.H:.0f} x {var.T:.1f} mm'

    def captions(y, size_=4.6):
        S.text('cap_today', cap_today, today.W / 2, y, 0.1, size_, m.label)
        S.text('cap_var', cap_var, var.x0 + var.W / 2, y, 0.1, size_, m.accent)

    if shot == 'tv_hero':
        captions(-13)
        S.aim(cam, (mid, H / 2 - 10, 4), 34, 38, 640, 70)
    elif shot == 'tv_front':
        captions(-11)
        S.aim(cam, (mid, H / 2 - 7, 0), 0, 90, 600, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'tv_side':
        fm = floor.data.materials[0].node_tree.nodes['Principled BSDF']
        fm.inputs['Roughness'].default_value = 0.95
        fm.inputs['Base Color'].default_value = (0.008, 0.009, 0.012, 1)
        for d, mat, cap in ((today, m.label, 'today'), (var, m.accent, 'Teensy variant')):
            dimension(d.x0 - 4, 0, 0, d.T, f'{d.T:.1f} mm', mat)
            t = S.text('side_cap', cap, d.x0 + d.W / 2, 0, d.T + 24, 4.2, mat)
            t.rotation_euler = (math.radians(90), 0, 0)
        S.aim(cam, (mid - 6, 0, today.T / 2 + 8), 0, 4, 560, 100)
    elif shot == 'tv_explode':
        today.set(1.0)
        var.set(1.0)
        floor.location.z = -6
        captions(-16, 5.5)
        S.aim(cam, (mid, H / 2 + 6, 52), 24, 46, 950, 70)
    elif shot == 'tv_xray':
        for d in (today, var):
            d.hide(FRONT)
            d.o['panel'].data.materials[0] = m.ghost
            S.text('cell_txt', '1,200 mAh cell', d.x0 + d.W / 2, 99.0, d.T, 4.0, m.ink)
        captions(-11)
        t = N['teensy']
        vx = var.x0
        leader(vx + var.W + 0.5, t['cy'], vx + var.W + 8, 'micro-USB: data + charging', m.accent, 'LEFT')
        leader(vx + var.W + 0.5, N['power_key_y'], vx + var.W + 8, 'power key (moved up)', m.accent, 'LEFT')
        leader(vx + var.W - 12, t['y0'] - 1.0, vx + var.W + 8, 'wires to pads on the main board', m.accent, 'LEFT')
        leader(vx + 3.0, t['y0'] - 11, vx + var.W + 8, f"main board: cut-out, {N['width']['bridge']:.1f} mm bridge at the left", m.accent, 'LEFT')
        leader(vx + var.W - 8, t['y1'] + 8.5, vx + var.W + 8, 'strip: panel + battery plugs (underside)', m.accent, 'LEFT')
        leader(26.0, 47.5, -8, 'RT1062, PSRAM, flash, crystals (underside)', m.label, 'RIGHT')
        leader(8.0, 118.0, -8, 'panel, drawn see-through', m.label, 'RIGHT')
        S.aim(cam, (mid + 12, H / 2 - 8, 0), 0, 90, 700, 70)
        cam.rotation_euler = (0, 0, 0)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
