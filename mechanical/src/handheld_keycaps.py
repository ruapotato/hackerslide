"""Hamnix handheld v2: the printable key sheet, with legends (David, 2026-12-03: resin print).

One piece: the 0.3 mm sheet, the 37 caps on it and each cap's 2 mm plunger down to its switch, exactly as the body
model has them (handheld_portrait.keycaps / sheet).  Each cap top carries its legend sunk DEPTH mm into it: the key
on the upper line, its Alt character below, smaller (the same pairs as the board's silkscreen, handheld_silk.py).
Wipe paint across the tops after printing and scrape it flush, so the paint stays in the letters.

  VENV/bin/python handheld_keycaps.py [--out DIR]     (default mechanical/handheld_portrait/print/)

Font: DejaVu Sans Bold (Bitstream Vera licence, free to use and embed), from the system's fonts-dejavu.
"""
import argparse
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handheld_portrait as HP  # noqa: E402
L = HP.L

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
DEPTH = 0.25                          # legend depth into the 1.05 mm cap top
MAIN_H, ALT_H = 2.0, 1.3              # target glyph heights, mm (capital letters)
MAIN_DY, ALT_DY = 0.75, -1.35         # line centres from the cap centre
MARGIN = 0.5                          # from the cap edge (the top is filleted 0.3)


def glyphs(txt, h, x, y, wmax):
    """txt cut-tool: solid text DEPTH+0.1 tall, its ink box centred on (x, y), scaled to capital height h and
    narrowed (smaller) if wider than wmax"""
    def make(size):
        return (cq.Workplane('XY').text(txt, size, DEPTH + 0.1, fontPath=FONT, halign='center', valign='center',
                                        combine=False))
    hh = cq.Workplane('XY').text('H', 10.0, 1, fontPath=FONT, combine=False).val().BoundingBox().ylen
    size = 10.0 * h / hh
    t = make(size)
    bb = t.val().BoundingBox()
    if bb.xlen > wmax:
        size *= wmax / bb.xlen
        t = make(size)
        bb = t.val().BoundingBox()
    return t.translate((x - bb.center.x, y - bb.center.y, L.Z_TOP - DEPTH - bb.zmin))


def keysheet():
    body = HP.sheet().union(HP.keycaps())
    for (k, x0, y0, x1, y1) in HP.caps_layout():
        cx, cy, w = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
        wmax = w - 2 * MARGIN
        mh = MAIN_H if len(k['name']) == 1 else 1.6      # words (Tab, Esc, Bksp) as tall as the other words
        if k['sym']:
            body = body.cut(glyphs(k['name'], mh, cx, cy + MAIN_DY, wmax))
            body = body.cut(glyphs(k['sym'], ALT_H, cx, cy + ALT_DY, wmax))
        else:
            body = body.cut(glyphs(k['name'], mh, cx, cy, wmax))
    return body


def preview(stl, png, s=40):
    """top view of the caps from the STL: cap tops light, legends dark (a picture for the docs, no renderer needed)"""
    import struct
    import numpy as np
    from PIL import Image
    data = open(stl, 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    v = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))['v']
    v = v.reshape(-1, 3, 3).astype(float)
    x0, y0, zmax = v[..., 0].min(), v[..., 1].min(), v[..., 2].max()
    W, H = int((v[..., 0].max() - x0) * s) + 2, int((v[..., 1].max() - y0) * s) + 2
    z = np.full((H, W), -1e9)
    for t in v:
        if t[:, 2].min() < zmax - 0.4:
            continue
        xs, ys = (t[:, 0] - x0) * s, (t[:, 1] - y0) * s
        X, Y = np.meshgrid(np.arange(int(xs.min()), int(xs.max()) + 2), np.arange(int(ys.min()), int(ys.max()) + 2))
        (ax, ay), (bx, by), (cx, cy) = zip(xs, ys)
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6) & (X < W) & (Y < H)
        np.maximum.at(z, (Y[m], X[m]), (l1 * t[0, 2] + l2 * t[1, 2] + l3 * t[2, 2])[m])
    img = np.full((H, W, 3), 40, np.uint8)
    top = z > zmax - 0.05
    img[top] = (225, 225, 220)
    img[(z > zmax - 0.4) & ~top] = (30, 30, 30)
    Image.fromarray(img[::-1]).save(png)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'handheld_portrait', 'print'))
    ap.add_argument('--preview', help='also write a top-view PNG here')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ks = keysheet()
    bb = ks.val().BoundingBox()
    p = os.path.join(a.out, 'keysheet.stl')
    cq.exporters.export(ks, p, tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(ks, os.path.join(a.out, 'keysheet.step'))
    print(f'{p}: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm, volume {ks.val().Volume() / 1000:.2f} ml')
    if a.preview:
        preview(p, a.preview)
