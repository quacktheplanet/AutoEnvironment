# SPDX-License-Identifier: GPL-3.0-or-later
"""Demo input: a plain grid edited only with 'artist moves' (proportional grab + extrude)."""
import math
import bmesh
from mathutils import Vector, noise


def _smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _blob_r(theta, base, wobble):
    return base + sum(a * math.sin(k * theta + ph) for k, a, ph in wobble)


def _in_blob(x, y, cx, cy, base, wobble, sx=1.0, sy=1.0):
    dx, dy = (x - cx) / sx, (y - cy) / sy
    return math.hypot(dx, dy) < _blob_r(math.atan2(dy, dx), base, wobble)


def _extrude(bm, faces, vec):
    """Extrude a face region and move it; returns the moved (top) faces."""
    if not faces:
        return []
    r = bmesh.ops.extrude_face_region(bm, geom=faces)
    verts = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts, vec=vec)
    vs = set(verts)
    bm.normal_update()
    return [f for f in bm.faces if all(v in vs for v in f.verts)]


def _top_faces(bm, pred):
    bm.normal_update()
    out = []
    for f in bm.faces:
        if f.normal.z > 0.9:
            c = f.calc_center_median()
            if pred(c):
                out.append(f)
    return out


def build_demo_bmesh(size=256.0, cell=2.0, seabed=-6.0, stage=99, t=1.0):
    """stage/t build the blockout part-way, for the demo film: pulls 1..5 are island, mesa + mountain,
    sea cliff, overhang + cave, sea stacks + reef. Pulls before `stage` are complete, pull `stage` is
    at fraction t, later pulls are not made. The defaults give the finished blockout."""
    def amt(k):
        return 1.0 if stage > k else (max(0.0, min(1.15, t)) if stage == k else 0.0)

    bm = bmesh.new()
    n = int(size / cell)
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts:
        v.co.z = seabed

    # 1. Island: proportional grab of an irregular region up through the water line
    icx, icy = 15.0, 20.0
    wob = [(3, 13.0, 1.0), (5, 7.0, 2.1), (7, 3.0, 0.4)]
    for v in bm.verts:
        dx, dy = v.co.x - icx, v.co.y - icy
        d = math.hypot(dx, dy)
        th = math.atan2(dy, dx)
        R = _blob_r(th, 74.0, wob)
        # coves and headlands: higher-frequency wobble of the coastline
        R += 9.0 * noise.fractal(Vector((math.cos(th) * 2.2, math.sin(th) * 2.2, 0.3)), 0.6, 2.0, 4)
        R += 5.0 * noise.noise(Vector((v.co.x * 0.03, v.co.y * 0.03, 1.7)))
        v.co.z = seabed + 9.5 * _smooth(-30.0, 8.0, R - d)
        # continental shelf: seabed drops away toward the map edge
        e = max(abs(v.co.x), abs(v.co.y))
        v.co.z -= 14.0 * _smooth(92.0, 124.0, e)

    # 2. Rolling hills and a western ridge (proportional grab, smooth falloff)
    bumps = [(-22, 42, 26, 4.5), (28, 58, 34, 6.0), (-40, -5, 22, 3.0), (60, 10, 20, 3.5)]
    for v in bm.verts:
        for bx, by, br, bh in bumps:
            d = math.hypot(v.co.x - bx, v.co.y - by)
            if d < br and v.co.z > -1.0:
                v.co.z += bh * _smooth(br, 0.0, d)

    # 3. Lake: proportional grab down below sea level
    for v in bm.verts:
        d = math.hypot((v.co.x + 34) / 1.3, v.co.y - 22)
        if d < 16:
            v.co.z = min(v.co.z, v.co.z - 6.5 * _smooth(16, 3, d))

    # 3b. Wave-cut platform: proportional grab of the seabed up to just below the surface,
    #     tying the future stacks to the headland
    for v in bm.verts:
        if v.co.z < -1.2:
            d = math.hypot((v.co.x + 34.0) / 38.0, (v.co.y + 66.0) / 22.0)
            w = _smooth(1.0, 0.6, d)
            v.co.z = max(v.co.z, seabed + 4.6 * w + 0.5 * w * noise.noise(Vector((v.co.x * 0.08, v.co.y * 0.08, 3.1))))

    a1 = amt(1)
    for v in bm.verts:
        base = seabed - 14.0 * _smooth(92.0, 124.0, max(abs(v.co.x), abs(v.co.y)))
        v.co.z = base + (v.co.z - base) * a1
    a2, a3, a4, a5 = amt(2), amt(3), amt(4), amt(5)
    if a2 < 0.02:
        bm.normal_update()
        return bm

    # 4. Mesa + stepped mountain: four stacked extrusions
    mesa_wob = [(2, 5.0, 0.3), (3, 6.0, 1.7), (5, 3.0, 0.2)]
    steps = [((36, 44), 36.0, 21.0), ((44, 54), 22.0, 17.0), ((49, 60), 12.0, 15.0), ((51, 62), 5.5, 13.0)]
    zmin = -1.0
    for (cx, cy), r, dz in steps:
        faces = _top_faces(bm, lambda c, cx=cx, cy=cy, r=r: c.z > zmin and _in_blob(c.x, c.y, cx, cy, r, mesa_wob))
        top = _extrude(bm, faces, (0.0, 0.0, dz * a2))
        zmin = min(f.calc_center_median().z for f in top) - 0.5 if top else zmin

    if a3 < 0.02:
        bm.normal_update()
        return bm

    # 5. South sea cliffs: extrude twice, then push the upper wall out over the beach (sea cave)
    in_cliff = lambda c: c.z > -4.0 and _in_blob(c.x, c.y, -8.0, -44.0, 1.0, [], sx=31.0, sy=13.0)
    top = _extrude(bm, _top_faces(bm, in_cliff), (0.0, 0.0, 15.0 * a3))
    z_mid = min(f.calc_center_median().z for f in top)
    top = _extrude(bm, top, (0.0, 0.0, 12.0 * a3))
    bm.normal_update()
    if a4 < 0.02:
        return bm
    wall = [f for f in bm.faces
            if f.normal.y < -0.6 and abs(f.normal.z) < 0.3
            and f.calc_center_median().z > z_mid and -18.0 < f.calc_center_median().x < 4.0]
    _extrude(bm, wall, (0.0, -9.0 * a4, 0.0))
    # flood the cave: grab the floor under the overhang down below sea level
    for v in bm.verts:
        if v.co.z < 9.0 and -19.0 < v.co.x < 5.0 and -72.0 < v.co.y < -52.0:
            wx = _smooth(-19.0, -14.0, v.co.x) * _smooth(5.0, 0.0, v.co.x)
            wy = _smooth(-52.0, -56.0, v.co.y)
            v.co.z = v.co.z + (min(v.co.z, -2.2) - v.co.z) * wx * wy * a4
    if a5 < 0.02:
        bm.normal_update()
        return bm

    # 6. Sea stacks: small columns extruded straight up out of the seabed
    # centres sit on odd coordinates (2 m face centres) so the columns come out 10 x 10 m and 6 x 6 m
    for (sx, sy, half, top_z) in [(-47, -77, 5.0, 30.0), (-31, -89, 3.0, 18.0), (-61, -61, 3.0, 11.0)]:
        faces = _top_faces(bm, lambda c, sx=sx, sy=sy, half=half: abs(c.x - sx) < half and abs(c.y - sy) < half
                           and c.z < 0.0)
        top = _extrude(bm, faces, (0.0, 0.0, 1.0))
        vs = {v for f in top for v in f.verts}
        for v in vs:
            v.co.z = v.co.z + (top_z - v.co.z) * a5

    # 7. Offshore reef: proportional grab up to just under the surface
    for v in bm.verts:
        d = math.hypot(v.co.x - 68, v.co.y + 62)
        if d < 18 and v.co.z < -0.8:          # only ever raise the bed, so the reef blends into the shore slope
            v.co.z += max(0.0, seabed + 5.2 * _smooth(18, 2, d) - v.co.z) * a5

    bm.normal_update()
    return bm
