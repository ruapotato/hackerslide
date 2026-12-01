"""Blender scene of the Hamnix handheld, PORTRAIT layout (an unbuilt design), for stills.

  HH_MODEL=mechanical/handheld_portrait HH_ASSETS=/var/tmp/hackerslide-agent/render/handheld_portrait \\
  blender -b --factory-startup -P handheld_portrait_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: portrait_hero portrait_explode portrait_side portrait_desk portrait_board_top portrait_board_bottom

Body STLs from mechanical/src/handheld_portrait.py, the board as KiCad's GLB of hardware/handheld/handheld.kicad_pcb with its
textures (handheld_portrait_assets.sh), the screen from handheld_portrait_screen.py (53 x 36 console, composited).  portrait_desk lays it beside the
landscape design (its STLs from mechanical/handheld/) and the Librem 5 stand-in of handheld_desk_scene.py, ruler included.
"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('HH_MODEL', os.path.join(HERE, '..', 'handheld_portrait'))
os.environ.setdefault('HH_ASSETS', '/var/tmp/hackerslide-agent/render/handheld_portrait')
sys.path.insert(0, HERE)
import handheld_scene as HS  # noqa: E402
import scene as S  # noqa: E402

LAND = os.path.join(HERE, '..', 'handheld')
LAND_ASSETS = '/var/tmp/hackerslide-agent/render/handheld'
HS.EXPLODE.update({'parts_bottom': 18, 'board': 18, 'switches': 18, 'speaker': 18, 'cell': 7, 'membrane': 30, 'keycaps': 38,
                   'legends': 38, 'panel': 50, 'lens': 50, 'screen': 50, 'front_plate': 62, 'power_button': 18})


class Portrait(HS.Handheld):
    def __init__(self, board_only=False):
        if board_only:
            super().__init__(parts=('board',))
            return
        super().__init__(parts=('back_shell', 'front_plate', 'keycaps', 'membrane', 'cell', 'speaker', 'panel', 'lens',
                                'power_button', 'screen', 'legends', 'board'))


def landscape(x0):
    """the landscape design, closed, from its STLs and its 80 x 24 screen"""
    st = json.load(open(os.path.join(LAND, 'stack.json')))
    root = S.empty('landscape')
    M = dict(back_shell=S.mat('ls_shell', (0.10, 0.105, 0.115), 0.42, coat=0.25), front_plate=S.mat('ls_plate', (0.05, 0.052, 0.058), 0.35, coat=0.35),
             keycaps=S.mat('ls_cap', (0.13, 0.135, 0.145), 0.5, coat=0.1), lens=S.mat('ls_lens', (0.004, 0.004, 0.006), 0.18, coat=0.3))
    for n, m in M.items():
        before = set(bpy.data.objects)
        bpy.ops.wm.stl_import(filepath=os.path.join(LAND, 'scene', n + '.stl'))
        o = (set(bpy.data.objects) - before).pop()
        o.data.materials.append(m)
        S.smooth(o)
        o.parent = root
    x, y, z, w, h = st['screen']
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + w / 2, y + h / 2, z + 0.01))
    o = bpy.context.active_object
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(S.image_mat('ls_screen', os.path.join(LAND_ASSETS, 'screen.png'), emit=1.6, rough=0.85))
    o.parent = root
    root.location.x = x0
    return root, st['body']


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
    white = S.mat('pt_label', (0.92, 0.92, 0.9), 0.5, emit=((0.92, 0.92, 0.9), 0.8))
    BW, BH, BT = HS.BW, HS.BH, HS.BT
    if shot == 'portrait_desk':
        import handheld_desk_scene as DS
        lw = json.load(open(os.path.join(LAND, 'stack.json')))['body'][0]
        gap = 18.0
        landscape(0.0)
        dev = Portrait()
        dev.root.location.x = lw + gap
        bpy.data.materials['hh_screen'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.6
        DS.L5_X = lw + gap + BW + gap
        DS.librem5()
        cam = S.stage('cycles', samples, size, floor=False)
        cam.data.clip_start = 2
        DS.light()
        DS.wood()
        DS.ruler()
        ink = S.mat('dim_ink', (0.92, 0.92, 0.9), 0.6, emit=((0.92, 0.92, 0.9), 0.3))
        for body, x in (('landscape  92 x 102.5', lw / 2), (f'portrait  {BW:.0f} x {BH:.0f}', lw + gap + BW / 2),
                        ('Librem 5  74 x 152', DS.L5_X + DS.L5_W / 2)):
            S.text('cap_' + body[:4], body, x, 157, 0.2, 6.5, ink)
        mid = (DS.L5_X + DS.L5_W) / 2
        S.aim(cam, (mid, 70, 0), 0, 90, 900, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot in ('portrait_board_top', 'portrait_board_bottom'):
        dev = Portrait(board_only=True)
        cam = S.stage('cycles', samples, size)
        floor = bpy.data.objects.get('floor')
        bcy = 29.6
        b = dev.o['board']
        if shot == 'portrait_board_top':
            b.location.z = -HS.Z['pcb'] + 2.0
        else:
            dev.root.rotation_euler = (math.pi, 0, 0)
            dev.root.location = (0, 2 * bcy, HS.Z['pcb'] + 0.8 + 2.0)
        floor.location = (BW / 2, bcy, -0.05)
        S.aim(cam, (BW / 2, bcy, 2), 0, 62, 200, 70)
    else:
        dev = Portrait()
        cam = S.stage('cycles', samples, size)
        floor = bpy.data.objects.get('floor')
        floor.location = (BW / 2, BH / 2, -0.05)
        if shot == 'portrait_hero':
            S.aim(cam, (BW / 2, BH / 2 - 6, 3), -24, 40, 380, 70)
        elif shot == 'portrait_explode':
            dev.set(1.0)
            floor.location.z = -6
            S.aim(cam, (BW / 2, BH / 2, 30), -38, 24, 560, 70)
        elif shot == 'portrait_side':
            fm = floor.data.materials[0].node_tree.nodes['Principled BSDF']
            fm.inputs['Roughness'].default_value = 0.95
            fm.inputs['Base Color'].default_value = (0.008, 0.009, 0.012, 1)
            HS.dimension(-5, 0, 0, BT, '', white)
            t = S.text('dim_txt2', f'{BT:.1f} mm', -9, 0, BT / 2, 3.6, white, align='RIGHT')
            t.rotation_euler = (math.radians(90), 0, 0)
            S.aim(cam, (BW / 2 - 8, 0, BT / 2), 0, 5, 300, 100)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
