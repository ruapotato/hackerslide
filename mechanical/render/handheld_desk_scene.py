"""The Hamnix handheld (an unbuilt design) beside a Purism Librem 5 on a wooden desk, to show its real size.

  blender -b --factory-startup -P handheld_desk_scene.py -- SHOT OUT_DIR [--size W H] [--samples N]
  SHOT: desk_top desk_34 desk_edge

The handheld is handheld_scene.Handheld: the body STLs of mechanical/src/handheld.py, the KiCad board, the 80 x 24 shell
picture (handheld_screen.py, drawn by devkit_screen.py), all from handheld_assets.sh.  Its size is read from
mechanical/handheld/stack.json.  The phone's lock screen and the ruler's face come from handheld_desk_assets.py
($HH_ASSETS/desk).

The Librem 5 is a stand-in modelled from Purism's published dimensions (152 x 74 x 15 mm, 5.7" 720 x 1440 panel):
a plain dark anodised slab with a black glass front and a generic lock screen.  The plan corner radius, edge rounding,
glass margin and bezels are estimated from photos.  Frame: mm, desk top at z = 0, Y up both devices, which lie
portrait, screens up, bottom edges on y = 0.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handheld_scene as HS  # noqa: E402
import scene as S  # noqa: E402

DESK = os.path.join(HS.A, 'desk')
BW, BH, BT = HS.BW, HS.BH, HS.BT

# Librem 5 (Purism, docs.puri.sm/Hardware/Librem_5/overview/specs.html); the rest estimated from photos
L5_W, L5_H, L5_T = 74.0, 152.0, 15.0
L5_R = 9.0                      # plan corner radius (est.)
L5_EDGE = 2.6                   # rounding of the front and back edges (est.)
L5_GLASS_IN = 2.2               # glass inset from the outline (est.)
DIAG = 5.7 * 25.4               # active area: 5.7", 1:2 (720 x 1440)
SCR_W, SCR_H = DIAG / math.sqrt(5), 2 * DIAG / math.sqrt(5)
GAP = 18.0
L5_X = BW + GAP                 # left edge of the phone


def rrect(w, h, r, n=14):
    pts = []
    for cx, cy, a0 in ((w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, x0, y0, z0, w, h, t, r, edge, material, parent=None):
    """a rounded-corner slab with its front and back edges rounded by `edge`"""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x0 + x, y0 + y, z0)) for x, y in rrect(w, h, r)])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, t))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = S.link(bpy.data.objects.new(name, me), parent)
    if edge:
        bv = o.modifiers.new('bevel', 'BEVEL')
        bv.width, bv.segments, bv.limit_method = edge, 5, 'ANGLE'
        bv.angle_limit = math.radians(50)
        bv.harden_normals = True
    for p in me.polygons:
        p.use_smooth = True
    o.data.materials.append(material)
    return o


def plane(name, x0, y0, x1, y1, z, material, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, z))
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, y1 - y0, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if parent:
        o.parent = parent
    return o


def librem5():
    root = S.empty('librem5')
    body = S.mat('l5_body', (0.035, 0.037, 0.04), 0.48, metal=0.85)
    glass = S.mat('l5_glass', (0.003, 0.003, 0.004), 0.06, coat=0.6)
    slot = S.mat('l5_slot', (0.05, 0.05, 0.055), 0.6)
    x0 = L5_X
    slab('l5_body', x0, 0, 0, L5_W, L5_H, L5_T - 0.4, L5_R, L5_EDGE, body, root)
    g = L5_GLASS_IN
    slab('l5_glass', x0 + g, g, L5_T - 0.9, L5_W - 2 * g, L5_H - 2 * g, 0.9, L5_R - g, 0.5, glass, root)
    sx, sy = x0 + (L5_W - SCR_W) / 2, (L5_H - SCR_H) / 2
    m = S.image_mat('l5_screen', os.path.join(DESK, 'phone_screen.png'), emit=1.6, rough=0.12)
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.6
    plane('l5_screen', sx, sy, sx + SCR_W, sy + SCR_H, L5_T + 0.005, m, root)
    # earpiece slot and front camera in the top bezel (generic)
    slab('l5_ear', x0 + L5_W / 2 - 7, L5_H - 6.2, L5_T - 0.2, 14, 1.4, 0.21, 0.69, 0, slot, root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.3, depth=0.2, location=(x0 + L5_W / 2 + 14, L5_H - 5.5, L5_T + 0.01))
    bpy.context.active_object.data.materials.append(slot)
    bpy.context.active_object.parent = root
    return root


def wood():
    m = bpy.data.materials.new('desk')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.25, 4.0, 1.0)        # grain runs along x
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type, wave.bands_direction = 'BANDS', 'Y'
    wave.inputs['Scale'].default_value = 0.02
    wave.inputs['Distortion'].default_value = 11.0
    wave.inputs['Detail'].default_value = 4.0
    wave.inputs['Detail Scale'].default_value = 2.5
    nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.01
    noise.inputs['Detail'].default_value = 6
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMath')
    mix.operation = 'MULTIPLY_ADD'
    mix.inputs[1].default_value = 0.6
    nt.links.new(wave.outputs['Fac'], mix.inputs[0])
    nt.links.new(noise.outputs['Fac'], mix.inputs[2])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.35, (0.26, 0.12, 0.045, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.95, (0.55, 0.32, 0.15, 1)
    nt.links.new(mix.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    b.inputs['Coat Weight'].default_value = 0.06
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    nt.links.new(mix.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(100, 100, 0))
    o = bpy.context.active_object
    o.name = 'desk'
    o.scale = (1600, 1000, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    return o


def ruler():
    """a 300 mm steel rule along the bottom, its zero at the handheld's left edge"""
    import handheld_desk_assets as DA
    steel = S.mat('ruler_edge', (0.6, 0.62, 0.64), 0.35, metal=1.0)
    z0 = DA.ZERO_MM
    x0, x1, y1 = -z0, DA.RULER_MM - z0, -8.0
    y0 = y1 - DA.RULER_W_MM
    S.cube('ruler', x0, y0, 0, x1, y1, 0.8, steel)
    m = S.image_mat('ruler_face', os.path.join(DESK, 'ruler.png'), rough=0.38)
    m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.7
    plane('ruler_face', x0, y0, x1, y1, 0.81, m)


def pen(x, y, ang):
    root = S.empty('pen')
    barrel = S.mat('pen_barrel', (0.02, 0.06, 0.2), 0.3, coat=0.5)
    metal = S.mat('pen_metal', (0.8, 0.8, 0.82), 0.2, metal=1.0)
    r = 4.6
    def cyl(z0, z1, rad, mt, cone=0.0):
        if cone:
            bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=rad, radius2=cone, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2))
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rad, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2))
        o = bpy.context.active_object
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        o.data.materials.append(mt)
        o.parent = root
        return o
    cyl(0, 118, r, barrel)
    cyl(118, 124, r, metal)
    cyl(124, 136, r, metal, cone=0.6)
    cyl(-6, 0, r * 0.9, metal)
    clip = S.cube('clip', -r - 1.3, -1.4, 4, -r + 0.2, 1.4, 46, metal)
    clip.parent = root
    root.rotation_euler = (0, math.radians(90), ang)
    root.location = (x, y, r)
    return root


def mug(x, y):
    root = S.empty('mug')
    cer = S.mat('mug', (0.85, 0.86, 0.84), 0.25, coat=0.4)
    cof = S.mat('coffee', (0.06, 0.025, 0.01), 0.05, coat=0.8)
    R, H = 41.0, 95.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R, depth=H, location=(x, y, H / 2))
    o = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4 and f.calc_center_median().z > 0], context='FACES_ONLY')
    bm.to_mesh(o.data)
    bm.free()
    sol = o.modifiers.new('wall', 'SOLIDIFY')
    sol.thickness, sol.offset, sol.use_rim = 3.5, -1, True
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    o.data.materials.append(cer)
    o.parent = root
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R - 3.4, depth=0.5, location=(x, y, H - 14))
    c = bpy.context.active_object
    c.data.materials.append(cof)
    c.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=17, minor_radius=4.5, location=(x + R + 8, y, H * 0.55),
                                     rotation=(math.radians(90), 0, 0))
    t = bpy.context.active_object
    t.data.materials.append(cer)
    for p in t.data.polygons:
        p.use_smooth = True
    t.parent = root
    return root


def light(sun_az=-35, sun_el=38):
    sc = bpy.context.scene
    for n in ('key', 'fill', 'rim'):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o)
    nt = sc.world.node_tree
    for n in list(nt.nodes):
        if n.type not in ('BACKGROUND', 'OUTPUT_WORLD'):
            nt.nodes.remove(n)
    bg = nt.nodes['Background']
    bg.inputs['Color'].default_value = (0.62, 0.70, 0.82, 1)
    bg.inputs['Strength'].default_value = 0.9
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy, sun.angle, sun.color = 4.2, math.radians(4), (1.0, 0.95, 0.87)
    so = S.link(bpy.data.objects.new('sun', sun))
    az, el = math.radians(sun_az), math.radians(sun_el)
    d = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
    so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def wall():
    m = S.mat('wall', (0.72, 0.70, 0.66), 0.9)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(100, 560, 400), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.scale = (3000, 1000, 1)
    o.data.materials.append(m)


def caption(body, x, y, z, size, mat, align='CENTER'):
    t = S.text('cap', body, x, y, z, size, mat, align=align)
    t.rotation_euler = (math.radians(90), 0, 0)
    return t


def thickness(x, y, t, label, mat, side):
    """bar with end ticks from 0 to t at (x, y), facing -Y, the label to `side` (-1 left, +1 right)"""
    w = 0.18
    S.cube('dim_bar', x - w, y - w, 0, x + w, y + w, t, mat)
    for z in (w, t - w):
        S.cube('dim_tick', x - 2.5, y - w, z - w, x + 2.5, y + w, z + w, mat)
    caption(label, x + side * 4, y, t / 2, 5.0, mat, align='LEFT' if side > 0 else 'RIGHT')


SHOTS = ('desk_top', 'desk_34', 'desk_edge')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    shot, out = argv[0], argv[1]
    def arg(name, n, default):
        if name in argv:
            i = argv.index(name)
            return [type(default[0])(v) for v in argv[i + 1:i + 1 + n]]
        return default
    size = arg('--size', 2, [1920, 1080])
    samples = arg('--samples', 1, [256])[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    HS.Handheld()
    bpy.data.materials['hh_screen'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.6
    librem5()
    cam = S.stage('cycles', samples, size, floor=False)
    cam.data.clip_start = 2
    light()
    wood()
    mid_x = (L5_X + L5_W) / 2
    if shot == 'desk_top':
        ruler()
        pen(L5_X + L5_W + 34, 8, math.radians(80))
        mug(-62, 150)
        S.aim(cam, (mid_x + 4, 62, 0), 0, 90, 800, 70)
        cam.rotation_euler = (0, 0, 0)
    elif shot == 'desk_34':
        wall()
        pen(L5_X + L5_W + 30, 4, math.radians(78))
        mug(-30, 250)
        S.aim(cam, (mid_x + 6, 62, 4), -24, 26, 470, 55)
    elif shot == 'desk_edge':
        wall()
        ink = S.mat('dim_ink', (0.012, 0.012, 0.014), 0.6)
        y = -4
        thickness(-5, y, BT, f'{BT:.1f} mm', ink, -1)
        thickness(L5_X + L5_W + 5, y, L5_T, f'{L5_T:.0f} mm', ink, +1)
        caption('Hamnix handheld', BW / 2, y, 30, 5.0, ink)
        caption('Librem 5 (approx. model)', L5_X + L5_W / 2, y, 30, 5.0, ink)
        S.aim(cam, (mid_x - 4, 0, 10), 0, 4, 720, 96)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'{shot}.png')
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', shot, flush=True)


if __name__ == '__main__':
    main()
