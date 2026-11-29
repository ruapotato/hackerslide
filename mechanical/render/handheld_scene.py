"""Blender scene of the Hamnix handheld (an unbuilt design), for stills.

  blender -b --factory-startup -P handheld_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: hh_hero hh_explode hh_board_top hh_board_bottom hh_side hh_card

Loads what handheld_assets.sh writes (default /var/tmp/hackerslide-agent/render/handheld, or $HH_ASSETS): the body STLs
from mechanical/src/handheld.py, the board GLB exported by KiCad from hardware/handheld/handheld.kicad_pcb (its real
placement and parts; footprints without a maker model carry the simple bodies of hardware/scripts/handheld_models.py), the
board textures and the screen picture (handheld_screen.py, composited).  Frame: handheld_layout (mm, Y up the device).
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

A = os.environ.get('HH_ASSETS', '/var/tmp/hackerslide-agent/render/handheld')
MODEL = os.environ.get('HH_MODEL', os.path.join(HERE, '..', 'handheld'))
ST = json.load(open(os.path.join(MODEL, 'stack.json')))
BW, BH, BT = ST['body']
Z = ST['z']
CX, CY = BW / 2, BH / 2
# exploded view: how far each part rises (mm), back to front
EXPLODE = {'back_shell': 0, 'speaker': 9, 'cell': 9, 'board': 20, 'membrane': 33, 'keycaps': 40, 'legends': 40,
           'panel': 50, 'lens': 50, 'screen': 50, 'front_plate': 62, 'power_button': 20}


def load(name, material, parent):
    path = os.path.join(MODEL, 'scene', name + '.stl')
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path)
    o = (set(bpy.data.objects) - before).pop()
    o.name = name
    o.data.materials.append(material)
    S.smooth(o)
    o.parent = parent
    return o


def board(parent):
    """KiCad's GLB: metres, x = pcb x, y = -pcb y, z = 0 at the board's bottom face.  layout x = pcb x - X0, y = Y0 - pcb y."""
    x0, y0 = ST['pcb_origin']
    root = S.empty('board_holder', parent)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, 'board.glb'))
    new = list(set(bpy.data.objects) - before)
    r = S.empty('board_root', root)
    r.scale = (1000, 1000, 1000)
    r.location = (-x0, y0, Z['pcb'])
    meshes = [o for o in new if o.type == 'MESH']
    body = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y)
    bm = S.board_mat('hh_board', os.path.join(A, 'board'))
    for o in new:
        if o.parent is None:
            o.parent = r
    for o in meshes:
        if o is body:
            o.data.materials.clear()
            o.data.materials.append(bm)
        else:
            for s in o.material_slots:
                if s.material and not s.material.get('fixed'):
                    S.fix_part_material(s.material)
                    s.material['fixed'] = True
    return root


def screen(parent):
    x, y, z, w, h = ST['screen']
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + w / 2, y + h / 2, z + 0.01))
    o = bpy.context.active_object
    o.name = 'screen'
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(S.image_mat('hh_screen', os.path.join(A, 'screen.png'), emit=1.0, rough=0.85))
    o.parent = parent
    return o


def legends(parent, material):
    root = S.empty('legends', parent)
    z = Z['top'] + 0.02
    names = {'Bksp': '⌫', 'Enter': '⏎', 'Shift': '⇧', 'Up': '▲', 'Down': '▼', 'Left': '◀', 'Right': '▶', 'Space': ''}
    small = S.mat('hh_sym', (0.95, 0.62, 0.18), 0.5, emit=((0.95, 0.62, 0.18), 0.25))
    for k in ST['keys']:
        lab = names.get(k['name'], k['name'])
        if lab:
            S.text('lg_' + k['name'], lab, k['x'], k['y'] - (0.6 if k['sym'] else 0), z, 2.4 if len(lab) == 1 else 1.6, material, root)
        if k['sym']:
            S.text('sy_' + k['name'], k['sym'], k['x'], k['y'] + 1.6, z, 1.3, small, root)
    return root


class Handheld:
    def __init__(self, parts=None):
        M = dict(shell=S.mat('hh_shell', (0.10, 0.105, 0.115), 0.42, coat=0.25),
                 plate=S.mat('hh_plate', (0.05, 0.052, 0.058), 0.35, coat=0.35),
                 cap=S.mat('hh_cap', (0.13, 0.135, 0.145), 0.5, coat=0.1),
                 legend=S.mat('hh_legend', (0.88, 0.89, 0.86), 0.5, emit=((0.88, 0.89, 0.86), 0.15)),
                 membrane=S.mat('hh_membrane', (0.03, 0.03, 0.035), 0.7),
                 cell=S.mat('hh_cell', (0.70, 0.71, 0.74), 0.35, metal=0.6),
                 speaker=S.mat('hh_speaker', (0.08, 0.08, 0.09), 0.5),
                 panel=S.mat('hh_panel', (0.55, 0.56, 0.58), 0.4, metal=0.6),
                 lens=S.mat('hh_lens', (0.004, 0.004, 0.006), 0.18, coat=0.3),
                 button=S.mat('hh_button', (0.16, 0.17, 0.18), 0.4))
        self.root = S.empty('handheld')
        self.o = {}
        for n, m in (('back_shell', 'shell'), ('front_plate', 'plate'), ('keycaps', 'cap'), ('membrane', 'membrane'),
                     ('cell', 'cell'), ('speaker', 'speaker'), ('panel', 'panel'), ('lens', 'lens'), ('power_button', 'button')):
            if parts is None or n in parts:
                self.o[n] = load(n, M[m], self.root)
        if parts is None or 'board' in parts:
            self.o['board'] = board(self.root)
        if parts is None or 'screen' in parts:
            self.o['screen'] = screen(self.root)
        if parts is None or 'legends' in parts:
            self.o['legends'] = legends(self.root, M['legend'])
        self.base = {n: o.location.copy() for n, o in self.o.items()}

    def set(self, explode=0.0):
        for n, o in self.o.items():
            o.location = self.base[n] + Vector((0, 0, EXPLODE.get(n, 0) * explode))


def dimension(x, y, z0, z1, label, mat, rot_z=0.0):
    """a thickness mark: two ticks, a bar, the number"""
    root = S.empty('dim')
    S.cube('dim_bar', x - 0.12, y - 0.12, z0, x + 0.12, y + 0.12, z1, mat, root)
    for z in (z0, z1):
        S.cube('dim_tick', x - 2.5, y - 0.12, z - 0.12, x + 2.5, y + 0.12, z + 0.12, mat, root)
    t = S.text('dim_txt', label, x + 3.5, y, (z0 + z1) / 2, 3.2, mat, root, align='LEFT')
    t.rotation_euler = (math.radians(90), 0, 0)
    root.rotation_euler = (0, 0, rot_z)
    return root


def label(body, x, y, z, size, mat, rot=(0, 0, 0)):
    t = S.text('lab_' + body[:8], body, x, y, z, size, mat)
    t.rotation_euler = rot
    return t


SHOTS = ('hh_hero', 'hh_explode', 'hh_board_top', 'hh_board_bottom', 'hh_side', 'hh_card')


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
    white = S.mat('hh_label', (0.92, 0.92, 0.9), 0.5, emit=((0.92, 0.92, 0.9), 0.8))
    if shot in ('hh_board_top', 'hh_board_bottom'):
        dev = Handheld(parts=('board',))
    else:
        dev = Handheld()
    cam = S.stage('cycles', samples, size)
    floor = bpy.data.objects.get('floor')
    if floor:
        floor.location = (CX, CY, -0.05)
    if shot == 'hh_hero':
        S.aim(cam, (CX, CY - 4, 3), -28, 38, 360, 70)
    elif shot == 'hh_explode':
        dev.set(1.0)
        floor.location.z = -6
        S.aim(cam, (CX, CY, 32), -34, 24, 520, 70)
    elif shot in ('hh_board_top', 'hh_board_bottom'):
        b = dev.o['board']
        b.location.z = -Z['pcb'] + 2.0 if shot == 'hh_board_top' else 0
        if shot == 'hh_board_bottom':
            # turn the board over about its long axis so the parts side faces up
            dev.root.rotation_euler = (math.pi, 0, 0)
            dev.root.location = (0, 2 * 23.5, Z['pcb'] + 0.8 + 2.0)
        floor.location.z = -0.05
        S.aim(cam, (CX, 23.5, 2), 0, 62, 230, 70)
    elif shot == 'hh_side':
        floor.location.z = -0.05
        fm = floor.data.materials[0].node_tree.nodes['Principled BSDF']
        fm.inputs['Roughness'].default_value = 0.95
        fm.inputs['Base Color'].default_value = (0.008, 0.009, 0.012, 1)
        dimension(-5, 0, 0, BT, '', white)
        t = S.text('dim_txt2', f'{BT:.1f} mm', -9, 0, BT / 2, 3.6, white, align='RIGHT')
        t.rotation_euler = (math.radians(90), 0, 0)
        S.aim(cam, (CX - 10, 0, BT / 2), 0, 5, 380, 100)
    elif shot == 'hh_card':
        card = S.mat('hh_card', (0.78, 0.80, 0.84), 0.35, coat=0.4)
        before = set(bpy.data.objects)
        bpy.ops.wm.stl_import(filepath=os.path.join(MODEL, 'scene', 'card.stl'))
        c = (set(bpy.data.objects) - before).pop()
        c.data.materials.append(card)
        c.location = (BW + 12, (BH - ST['card']['h']) / 2, 0)
        stripe = S.cube('stripe', BW + 12 + 6, (BH - ST['card']['h']) / 2 + 38, 0.77, BW + 12 + 16, (BH - ST['card']['h']) / 2 + 46, 0.8,
                        S.mat('chip', (0.85, 0.68, 0.25), 0.3, metal=1.0))
        label(f'{BW:.0f} x {BH:.1f} x {BT:.1f} mm', CX, -9, 0.1, 4.5, white)
        label('credit card 85.6 x 54.0 mm', BW + 12 + ST['card']['w'] / 2, (BH - ST['card']['h']) / 2 - 9, 0.1, 4.5, white)
        S.aim(cam, (CX + 46, CY - 6, 0), 0, 70, 470, 60)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
