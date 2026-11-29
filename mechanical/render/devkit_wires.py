"""Loose jumper wires for devkit_scene.py: a small rope relaxation (numpy, no Blender), so the module can be tried
outside Blender.

Each wire is a chain of points about 1.5 mm apart with a set length (a jumper's real length, so it has slack).  Its
two end points and their neighbours are pinned where the wire leaves its housings, in the housings' directions.
Starting from a seeded, randomly drifting Bezier, the chain settles under gravity (Verlet), keeping its segment
lengths, with some bending stiffness (Laplacian smoothing), on the mat, out of the parts' boxes, and at least one
wire's thickness clear of every other wire (fixed points, such as a flat cable's run, can be given as obstacles too).
"""
import math
import random

import numpy as np


def bezier(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def initial(w, rng, seg):
    """A cubic Bezier from the start along its direction to the end against its direction, its handles drifting
    sideways and up by seeded amounts; returned resampled to equal steps along it."""
    s, e = np.array(w['start'], float), np.array(w['end'], float)
    ds, de = np.array(w['dstart'], float), np.array(w['dend'], float)
    ds /= np.linalg.norm(ds)
    de /= np.linalg.norm(de)
    span = e - s
    flat = np.array([span[0], span[1], 0.0])
    side = np.array([-flat[1], flat[0], 0.0]) / (np.linalg.norm(flat) + 1e-9)
    L = w['length']
    a, b = rng.uniform(0.22, 0.38) * L, rng.uniform(0.22, 0.38) * L
    up = np.array([0, 0, 1.0])
    p1 = s + ds * a + side * rng.uniform(-0.18, 0.18) * L + up * rng.uniform(0.0, 0.12) * L
    p2 = e + de * b + side * rng.uniform(-0.18, 0.18) * L + up * rng.uniform(0.0, 0.12) * L
    dense = bezier(s, p1, p2, e, 400)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    n = max(8, int(round(L / seg)) + 1)
    u = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(u, cum, dense[:, k]) for k in range(3)], axis=1), n


def relax(wires, boxes, statics=(), seed=7, seg=1.5, iters=900, gravity=0.06, clear=0.8, floor=0.0, log=None):
    """wires: dicts with start, dstart (direction out of the start housing), end, dend (direction out of the end
    housing, i.e. back along the wire), length, r, own (names of boxes the wire may touch: its housings).
    boxes: (name, x0, y0, z0, x1, y1, z1).  statics: (points (n, 3), r) the wires must keep clear of.
    Returns one (n, 3) array per wire."""
    chains, wid, idx, rad, pinned = [], [], [], [], []
    for k, w in enumerate(wires):
        rng = random.Random(f'{seed}-{w["name"]}')
        pts, n = initial(w, rng, seg)
        ds = np.array(w['dstart'], float); ds /= np.linalg.norm(ds)
        de = np.array(w['dend'], float); de /= np.linalg.norm(de)
        rest = w['length'] / (n - 1)
        pts[1] = pts[0] + ds * rest                       # the wire leaves each housing along its axis
        pts[-2] = pts[-1] + de * rest
        chains.append(pts)
        wid += [k] * n
        idx += list(range(n))
        rad += [w['r']] * n
        pin = np.zeros(n, bool)
        pin[[0, 1, -2, -1]] = True
        pinned.append(pin)
    X = np.concatenate(chains)
    wid, idx, rad = np.array(wid), np.array(idx), np.array(rad)
    pin = np.concatenate(pinned)
    free = ~pin
    starts = np.cumsum([0] + [len(c) for c in chains])[:-1]
    # segments and their rest lengths
    A = np.concatenate([np.arange(s, s + len(c) - 1) for s, c in zip(starts, chains)])
    B = A + 1
    rest = np.array([wires[wid[a]]['length'] / (len(chains[wid[a]]) - 1) for a in A])
    inner = np.array([i for s, c in zip(starts, chains) for i in range(s + 1, s + len(c) - 1)])
    # boxes, and which wires may touch which
    bx = np.array([b[1:] for b in boxes], float).reshape(-1, 6)
    owns = np.array([[b[0] in w['own'] for b in boxes] for w in wires]).reshape(len(wires), len(boxes))
    if statics:
        SP = np.concatenate([np.asarray(p, float) for p, _ in statics])
        SR = np.concatenate([np.full(len(p), r) for p, r in statics])
    else:
        SP, SR = np.zeros((0, 3)), np.zeros(0)
    same_far = None
    order = {}
    prev = X.copy()
    g = np.array([0, 0, -gravity])
    margin = rad + 0.8              # to the parts: more than the check asks, so chords round a corner clear it too

    seg_local = np.array([i for c in chains for i in range(len(c) - 1)])
    groups = [seg_local % 2 == 0, seg_local % 2 == 1]

    def lengths():
        """Segment lengths, even segments then odd ones (no point is in two segments of one group): stable, where
        averaged (Jacobi) corrections let a compressed chain buckle into a zigzag."""
        for gm in groups:
            a, b, rl = A[gm], B[gm], rest[gm]
            d = X[b] - X[a]
            ln = np.linalg.norm(d, axis=1) + 1e-9
            c = ((ln - rl) / ln)[:, None] * d
            fa, fb = free[a], free[b]
            wa = np.where(fa & fb, 0.5, np.where(fa, 1.0, 0.0))
            wb = np.where(fa & fb, 0.5, np.where(fb, 1.0, 0.0))
            X[a] += c * wa[:, None]
            X[b] -= c * wb[:, None]

    def parts():
        low = X[:, 2] < floor + rad
        X[low & free, 2] = (floor + rad)[low & free]
        for j in range(len(bx)):
            x0, y0, z0, x1, y1, z1 = bx[j]
            r = margin
            inside = free & ~owns[wid, j] & (X[:, 0] > x0 - r) & (X[:, 0] < x1 + r) & (X[:, 1] > y0 - r) & \
                (X[:, 1] < y1 + r) & (X[:, 2] > z0 - r) & (X[:, 2] < z1 + r)
            if not inside.any():
                continue
            P = X[inside]
            rr = r[inside]
            pen = np.stack([P[:, 0] - (x0 - rr), (x1 + rr) - P[:, 0], P[:, 1] - (y0 - rr), (y1 + rr) - P[:, 1],
                            P[:, 2] - (z0 - rr), (z1 + rr) - P[:, 2]], axis=1)
            if z0 <= floor + 0.01:
                pen[:, 4] = 1e9                              # a box standing on the mat cannot be passed under
            f = np.argmin(pen, axis=1)
            sgn = np.array([-1, 1, -1, 1, -1, 1])[f]
            P[np.arange(len(P)), f // 2] += sgn * pen[np.arange(len(P)), f]
            X[inside] = P

    def wires_apart(strength):
        nonlocal same_far
        D = X[:, None, :] - X[None, :, :]
        dist = np.sqrt((D ** 2).sum(-1)) + 1e-9
        need = rad[:, None] + rad[None, :] + clear
        if same_far is None:
            same_far = (wid[:, None] != wid[None, :]) | (np.abs(idx[:, None] - idx[None, :]) > 4)
            np.fill_diagonal(same_far, False)
        close = same_far & (dist < need)
        if close.any():
            # crossing wires go over one another: of two wires that touch, the one found higher (or, level, the
            # later one) is lifted, once decided for good so that the push cannot flip from point to point; a
            # little sideways push as well
            dz = D[..., 2]
            ii, jj = np.nonzero(close)
            for a_, b_ in set(zip(wid[ii].tolist(), wid[jj].tolist())):
                if a_ != b_ and (a_, b_) not in order:          # which of two wires lies on top: decided once
                    sel = (wid[ii] == a_) & (wid[jj] == b_)
                    up = dz[ii[sel], jj[sel]].mean() > 0 if abs(dz[ii[sel], jj[sel]].mean()) > 0.2 else a_ > b_
                    order[(a_, b_)], order[(b_, a_)] = up, not up
            U = np.zeros((len(wires), len(wires)), bool)
            for (a_, b_), up in order.items():
                U[a_, b_] = up
            upper = U[wid[:, None], wid[None, :]]
            amount = np.where(close, (need - dist) * 0.5, 0.0)
            side = (amount / dist)[..., None] * D * 0.3
            vert = np.where(upper, amount * 1.6, 0.0)
            mv = side.sum(1)
            mv[:, 2] += vert.sum(1)
            X[free] += mv[free] * strength
        if len(SP):
            D2 = X[:, None, :] - SP[None, :, :]
            d2 = np.sqrt((D2 ** 2).sum(-1)) + 1e-9
            need2 = rad[:, None] + SR[None, :] + clear
            c2 = d2 < need2
            if c2.any():
                X[free] += (np.where(c2, (need2 - d2) / d2, 0.0)[..., None] * D2).sum(1)[free] * 0.9

    settle = iters // 3
    inner2 = np.array([i for s_, c in zip(starts, chains) for i in range(s_ + 2, s_ + len(c) - 2)])

    def bend(k1, k2):
        mid = 0.5 * (X[inner - 1] + X[inner + 1])
        m = free[inner]
        X[inner[m]] += k1 * (mid[m] - X[inner[m]])
        mid2 = 0.5 * (X[inner2 - 2] + X[inner2 + 2])
        m2 = free[inner2]
        X[inner2[m2]] += k2 * (mid2[m2] - X[inner2[m2]])
    for it in range(iters + settle):
        dyn = it < iters
        v = (X - prev) * (0.9 if dyn else 0.0)
        prev = X.copy()
        X[free] += v[free] + (g if dyn else 0.0)
        for _ in range(4):
            lengths()
            parts()
        bend(0.25, 0.12)                                      # bending stiffness
        if dyn:
            on = (X[:, 2] <= floor + rad + 0.05) & free       # friction on the mat
            X[on, :2] = prev[on, :2] + (X[on, :2] - prev[on, :2]) * 0.3
        if dyn and it % 2 == 0:
            wires_apart(0.5)
        elif not dyn:
            for _ in range(2):
                wires_apart(1.0)
                lengths()
                parts()
        parts()
        if log and it % 300 == 0:
            log(f'relax {it}')
    for k in range(80):                                       # last: smooth out kinks, then clear again
        bend(0.5, 0.25)
        lengths()
        parts()
        wires_apart(1.0)
        parts()
    for k in range(25):
        bend(0.15, 0.05)
        wires_apart(1.0)
        parts()
        lengths()
        parts()
    for k in range(60):         # a final smoothing: no crinkles; wires may touch, parts are still kept clear
        bend(0.5, 0.3)
        parts()
    return [X[s:s + len(c)].copy() for s, c in zip(starts, chains)]


def tilt_dir(rng, max_deg):
    """A unit vector near +Z, tilted by up to max_deg in a random direction."""
    a, t = rng.uniform(0, 2 * math.pi), math.radians(rng.uniform(0.3, 1.0) * max_deg)
    return (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t))


def tilt_x(rng, max_deg, sign=None):
    """A unit vector near +Z leaning along X (across a row of housings, so neighbours do not touch)."""
    t = math.radians(rng.uniform(0.5, 1.0) * max_deg) * (sign or rng.choice((-1, 1)))
    y = math.radians(rng.uniform(-0.6, 0.6))
    return (math.sin(t), math.sin(y), math.cos(t))


def relax_cached(wires, boxes, statics, cache_dir, **kw):
    """relax(), its result kept in cache_dir under a hash of everything it depends on (this file included)."""
    import hashlib
    import os
    h = hashlib.sha1()
    h.update(open(__file__, 'rb').read())
    h.update(repr([(w['name'], w['start'], w['dstart'], w['end'], w['dend'], w['length'], w['r'], w['own'])
                   for w in wires]).encode())
    h.update(repr(boxes).encode())
    for p, r in statics:
        h.update(np.asarray(p, float).round(4).tobytes())
        h.update(repr(r).encode())
    h.update(repr(sorted(kw.items(), key=lambda q: q[0]) if 'log' not in kw else
                  sorted((k, v) for k, v in kw.items() if k != 'log')).encode())
    path = os.path.join(cache_dir, f'wires-{h.hexdigest()[:16]}.npz')
    if os.path.exists(path):
        z = np.load(path)
        return [z[f'w{i}'] for i in range(len(wires))]
    out = relax(wires, boxes, statics, **kw)
    os.makedirs(cache_dir, exist_ok=True)
    np.savez(path, **{f'w{i}': a for i, a in enumerate(out)})
    return out
