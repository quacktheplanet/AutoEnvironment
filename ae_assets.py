# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural proxy assets. Swap any collection's contents for real assets (Megascans, SpeedTree...)
and the scatter picks them up: one object per variant, origin at the base, +Z up, metres."""
import math
import random
import json
import os
import bpy
import bmesh
from mathutils import Vector, noise

ROOT = "AE_Assets"
SLOTS = {
    "Trees Lowland": "AE_TreesLowland",
    "Trees Highland": "AE_TreesHighland",
    "Shrubs": "AE_Shrubs",
    "Grass": "AE_Grass",
    "Boulders": "AE_Boulders",
    "Scree": "AE_Scree",
    "Pebbles": "AE_Pebbles",
    "Stalactites": "AE_Stalactites",
    "Cliff Rocks": "AE_CliffRocks",
}


def _collection(name, parent):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        parent.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return c


def _finish(bm, name, coll, mats, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------------------------------
# conifers
# ------------------------------------------------------------------------------------------
def _ring(bm, z, r_fn, seg, phase):
    vs = []
    for i in range(seg):
        a = phase + 2 * math.pi * i / seg
        r, dz = r_fn(a)
        vs.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z + dz)))
    return vs


def _bridge(bm, a, b, mat):
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i]))
        f.material_index = mat


def make_conifer(name, coll, mats, H, R, tiers, tips, seed, lean=0.0):
    """Spruce/fir: whorls of drooping branch sprays at random azimuths around a dark core cone."""
    rng = random.Random(seed)
    bm = bmesh.new()
    tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.028 * H + 0.04,
                               radius2=0.004 * H, depth=0.97 * H)
    for v in tr['verts']:
        v.co.z += 0.97 * H / 2 - 0.4
    bark_faces = set(bm.faces)
    for f in bark_faces:
        f.material_index = 0

    def lean_x(z):
        return lean * (z / H) ** 1.5 * H * 0.08

    # core: narrow cone of foliage so the crown never reads as see-through sticks
    core = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=R * 0.42, radius2=0.02,
                                 depth=H * 0.82)
    for v in core['verts']:
        v.co.z += H * 0.82 / 2 + H * 0.14
        v.co.x += lean_x(v.co.z)
        k = 1.0 + 0.25 * noise.noise(v.co * 0.8 + Vector((seed, 0, 0)))
        v.co.x *= k
        v.co.y *= k
    zs, z = [], H * 0.13
    while z < H * 0.96:
        if rng.random() > 0.15:
            zs.append(z)
        z += 0.5 * rng.uniform(0.7, 1.3)
    for z0 in zs:
        t = (z0 / H - 0.13) / 0.83
        L = (R * (1.0 - t) ** 0.85 + 0.12) * rng.uniform(0.8, 1.15)
        nb = rng.randint(tips - 2, tips + 1)
        a0 = rng.uniform(0, 6.28)
        for b in range(nb):
            if rng.random() < 0.12 and t < 0.85:
                continue                        # gaps
            a = a0 + 2 * math.pi * b / nb + rng.uniform(-0.25, 0.25)
            Lb = L * rng.uniform(0.75, 1.1)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            side = Vector((-d.y, d.x, 0.0))
            droop = rng.uniform(0.18, 0.34) * Lb
            rows = []
            S = 4
            for k in range(S + 1):
                u = k / S
                r = 0.06 + Lb * u
                z = z0 + 0.06 * Lb * u - droop * u ** 1.6
                w = Lb * 0.62 * math.sin(math.pi * min(1.0, u * 0.92 + 0.08)) * (1.0 - 0.35 * u)
                c = d * r + Vector((lean_x(z), 0, z))
                ridge = Vector((0, 0, 0.12 * w))
                tip_drop = Vector((0, 0, -0.18 * w))
                rows.append([bm.verts.new(c - side * w + tip_drop), bm.verts.new(c + ridge),
                             bm.verts.new(c + side * w + tip_drop)])
            for k in range(S):
                a_, b_ = rows[k], rows[k + 1]
                for j in range(2):
                    f = bm.faces.new((a_[j], a_[j + 1], b_[j + 1], b_[j]))
                    f.material_index = 1
    top = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.12 + 0.03 * R, radius2=0.0,
                                depth=H * 0.1)
    for v in top['verts']:
        v.co.z += H * 0.99
        v.co.x += lean_x(H)
    for f in bm.faces:
        f.material_index = 0 if f in bark_faces else 1
    return _finish(bm, name, coll, mats)


# ------------------------------------------------------------------------------------------
# shrubs, grass
# ------------------------------------------------------------------------------------------
def make_shrub(name, coll, mats, w, h, lobes, seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(lobes):
        r = rng.uniform(0.28, 0.5) * w
        c = Vector((rng.uniform(-0.5, 0.5) * w, rng.uniform(-0.5, 0.5) * w, rng.uniform(0.25, 0.75) * h))
        n0 = len(bm.verts)
        _lobe(bm, Vector((0.0, 0.0, 0.0)), r, seed, i, rough=0.35, flat=0.8, leaf=max(0.05, 0.17 * r))
        bm.verts.ensure_lookup_table()
        for v in bm.verts[n0:]:
            v.co = c + v.co
            v.co.z = max(v.co.z * (h / w) * 1.2, 0.02)
    return _finish(bm, name, coll, mats)


def make_grass(name, coll, mats, blades, hmin, hmax, radius, seed, wmax=0.016):
    rng = random.Random(seed)
    bm = bmesh.new()
    S = 4
    for _ in range(blades):
        a = rng.uniform(0, 2 * math.pi)
        rr = radius * math.sqrt(rng.random())
        base = Vector((rr * math.cos(a), rr * math.sin(a), 0.0))
        d = Vector((math.cos(a), math.sin(a), 0.0))
        if rng.random() < 0.3:
            d = Vector((math.cos(a + 1.5), math.sin(a + 1.5), 0.0))
        side = Vector((-d.y, d.x, 0.0))
        hb = rng.uniform(hmin, hmax)
        lean = rng.uniform(0.15, 0.55) * hb
        w = rng.uniform(0.55, 1.0) * wmax
        rows = []
        for s in range(S + 1):
            t = s / S
            p = base + d * lean * t * t + Vector((0, 0, hb * t * (1 - 0.15 * t * t)))
            if s == S:
                rows.append([bm.verts.new(p)])
            else:
                ww = w * (1 - t * 0.85)
                rows.append([bm.verts.new(p - side * ww), bm.verts.new(p + side * ww)])
        for s in range(S):
            a_, b_ = rows[s], rows[s + 1]
            if len(b_) == 1:
                bm.faces.new((a_[0], a_[1], b_[0]))
            else:
                bm.faces.new((a_[0], a_[1], b_[1], b_[0]))
    return _finish(bm, name, coll, mats)


# ------------------------------------------------------------------------------------------
# rocks
# ------------------------------------------------------------------------------------------
def make_rock(name, coll, mats, size, seed, cuts=6, subdiv=4, aniso=(1.0, 0.8, 0.55), rough=0.22, smooth=True,
              sink=0.25):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=0.5)
    planes = []
    for _ in range(cuts):
        n = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.6))).normalized()
        planes.append((n, rng.uniform(0.28, 0.42)))
    for v in bm.verts:
        p = v.co.copy()
        for n, d in planes:
            k = p.dot(n)
            if k > d:
                p -= n * (k - d) * 0.92
        p += p.normalized() * rough * noise.fractal(p * 2.2 + Vector((seed, 0, 0)), 0.55, 2.0, 4) * 0.5
        v.co = Vector((p.x * aniso[0], p.y * aniso[1], p.z * aniso[2])) * size
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin + (zmax - zmin) * sink
    if cuts:
        bm.normal_update()
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.55:
                e.smooth = False
    return _finish(bm, name, coll, mats, smooth=smooth)


def make_hull_rock(name, coll, mats, size, seed, npts=26, aniso=(1.0, 0.8, 0.45), sink=0.5, cuts=2,
                   jitter=0.02):
    """Angular fractured rock: convex hull of random points -> flat facets and sharp edges."""
    rng = random.Random(seed)
    bm = bmesh.new()
    pts = []
    for _ in range(npts):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(0.7, 1.0)
        pts.append(bm.verts.new((d.x * aniso[0] * 0.5, d.y * aniso[1] * 0.5, d.z * aniso[2] * 0.5)))
    res = bmesh.ops.convex_hull(bm, input=pts)
    junk = list({g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(bm, geom=junk, context='VERTS')
    bm.normal_update()
    # Subdivide, then relax: the facets stay readable as a fractured block but every edge is rounded, so
    # the rock shades smoothly instead of as a low-poly polyhedron with hard creases.
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=max(cuts, 1) + 2, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        n = noise.fractal(v.co * 4.0 + Vector((seed, 0, 0)), 0.6, 2.0, 3)
        v.co += v.normal * n * jitter
    for v in bm.verts:
        v.co *= size
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin + (zmax - zmin) * sink
    return _finish(bm, name, coll, mats, smooth=True)


def make_stalactite(name, coll, mats, length, radius, seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    rings, seg = 7, 10
    prev = None
    for i in range(rings):
        t = i / (rings - 1)
        r = radius * (1 - t) ** 1.3 * (1 + 0.25 * math.sin(t * 9 + seed)) + 0.004
        z = -length * t + 0.05
        ring = [bm.verts.new((r * math.cos(2 * math.pi * k / seg) * rng.uniform(0.85, 1.15),
                              r * math.sin(2 * math.pi * k / seg) * rng.uniform(0.85, 1.15), z))
                for k in range(seg)]
        if prev:
            _bridge(bm, prev, ring, 0)
        prev = ring
    tip = bm.verts.new((0, 0, -length * 1.04))
    for k in range(seg):
        bm.faces.new((prev[k], prev[(k + 1) % seg], tip))
    return _finish(bm, name, coll, mats)


# ------------------------------------------------------------------------------------------
def build_all(mats):
    scene_root = bpy.context.scene.collection
    root = bpy.data.collections.get(ROOT)
    if root is None:
        root = bpy.data.collections.new(ROOT)
        scene_root.children.link(root)
    c = {k: _collection(v, root) for k, v in SLOTS.items()}

    bark, nd, ndh = mats["bark"], mats["needles"], mats["needles_hi"]
    for i, (H, R, tiers, tips, seed) in enumerate([(14.0, 3.0, 14, 8, 3), (17.0, 3.4, 16, 9, 7),
                                                   (11.0, 2.6, 12, 7, 11), (8.0, 2.1, 10, 7, 19)]):
        make_conifer(f"AE_Spruce_{i:02d}", c["Trees Lowland"], [bark, nd], H, R, tiers, tips, seed)
    for i, (H, R, tiers, tips, seed, lean) in enumerate([(7.0, 1.3, 10, 6, 5, 1.0), (5.0, 1.1, 8, 6, 9, -0.6),
                                                         (8.5, 1.4, 11, 7, 13, 0.4)]):
        make_conifer(f"AE_Fir_{i:02d}", c["Trees Highland"], [bark, ndh], H, R, tiers, tips, seed, lean=lean)
    for i, (w, h, lobes, seed) in enumerate([(1.6, 1.0, 7, 2), (1.1, 0.8, 5, 4), (2.2, 1.3, 9, 6)]):
        make_shrub(f"AE_Shrub_{i:02d}", c["Shrubs"], [mats["leaves"]], w, h, lobes, seed)
    for i, (n, hmin, hmax, r, seed) in enumerate([(26, 0.18, 0.42, 0.12, 1), (34, 0.3, 0.7, 0.16, 2),
                                                  (20, 0.12, 0.3, 0.1, 3), (30, 0.25, 0.55, 0.14, 4)]):
        make_grass(f"AE_Grass_{i:02d}", c["Grass"], [mats["grass"]], n, hmin, hmax, r, seed)
    for i, (sz, seed) in enumerate([(1.4, 1), (1.1, 2), (1.8, 3), (1.0, 4), (1.5, 5), (1.2, 6)]):
        make_hull_rock(f"AE_Boulder_{i:02d}", c["Boulders"], [mats["rock"]], sz, seed, npts=30,
                       aniso=(1.0, 0.85, 0.62), sink=0.3, jitter=0.025)
    for i, seed in enumerate(range(10, 16)):
        make_hull_rock(f"AE_Scree_{i:02d}", c["Scree"], [mats["rock"]], 0.5, seed, npts=16,
                       aniso=(1.0, 0.75, 0.5), sink=0.25, cuts=1, jitter=0.01)
    for i, seed in enumerate(range(20, 24)):
        make_rock(f"AE_Pebble_{i:02d}", c["Pebbles"], [mats["pebble"]], 0.5, seed, cuts=0, subdiv=3,
                  aniso=(1.0, 0.72, 0.38), rough=0.06, sink=0.25)
    for i, (seed, cuts) in enumerate([(31, 12), (32, 14), (33, 11), (34, 13), (35, 15)]):
        make_hull_rock(f"AE_CliffRock_{i:02d}", c["Cliff Rocks"], [mats["rock"]], 1.6, seed, npts=cuts + 10,
                       aniso=(1.0, 0.7, 0.32), sink=0.6, jitter=0.03)
    for i, (L, r, seed) in enumerate([(0.9, 0.12, 1), (1.4, 0.16, 2), (2.0, 0.2, 3)]):
        make_stalactite(f"AE_Stalactite_{i:02d}", c["Stalactites"], [mats["rock_wet"]], L, r, seed)

    # keep prototypes out of renders (the scatter instances them)
    lc = bpy.context.view_layer.layer_collection.children.get(ROOT)
    if lc:
        lc.exclude = True
    return c


# ==========================================================================================
# Geology presets: extra proxy families + per-preset collections
# ==========================================================================================
def _lobe(bm, center, r, seed, i, rough=0.45, flat=0.75, leaf=None):
    """One clump of foliage: a dark core and a loose shell of leaf sprays standing off it at many angles."""
    rng = random.Random(seed * 131 + i)
    def shell(d):
        return 1.0 + rough * noise.fractal(d * 2.6 + Vector((seed, i, 0)), 0.6, 2.2, 3)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in res['verts']:
        d = v.co.normalized()
        p = d * r * 0.74 * shell(d)
        p.z *= flat if p.z < 0 else 1.0
        v.co = center + p
    leaf = leaf or max(0.07, 0.2 * r ** 0.6)
    n = int(min(420, 2.3 * 12.57 * r * r / (leaf * leaf)))
    for _ in range(n):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.15, 1))).normalized()
        p = d * r * shell(d) * rng.uniform(0.72, 1.08)
        p.z *= flat if p.z < 0 else 1.0
        up = (d + Vector((rng.gauss(0, 0.55), rng.gauss(0, 0.55), rng.gauss(0.35, 0.5)))).normalized()
        t = up.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))).normalized()
        b = up.cross(t)
        L, W = leaf * rng.uniform(0.7, 1.35), leaf * rng.uniform(0.3, 0.55)
        o = center + p
        vs = [bm.verts.new(o - t * L * 0.5), bm.verts.new(o + b * W * 0.5 - up * W * 0.15),
              bm.verts.new(o + t * L * 0.5 - up * L * 0.18), bm.verts.new(o - b * W * 0.5 - up * W * 0.15)]
        bm.faces.new(vs)
    return res['verts']


def make_broadleaf(name, coll, mats, H, crown_w, seed, lobes=9, trunks=1, crown_h=0.42):
    """Deciduous / tropical broadleaf: trunk + branches + clumped leafy crown."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bark = set()
    for t in range(trunks):
        off = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0)) * (t > 0)
        lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 1.0)).normalized()
        L = H * 0.62
        tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.035 * H + 0.05,
                                   radius2=0.012 * H, depth=L)
        rot = lean.to_track_quat('Z', 'Y').to_matrix()
        for v in tr['verts']:
            v.co.z += L / 2 - 0.3
            v.co = rot @ v.co + off
        bark |= {f for v in tr['verts'] for f in v.link_faces}
        for b in range(4):
            a = rng.uniform(0, 6.28)
            bl = H * rng.uniform(0.2, 0.3)
            br = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.018 * H, radius2=0.005 * H, depth=bl)
            dirv = Vector((math.cos(a) * 0.8, math.sin(a) * 0.8, 1.0)).normalized()
            rb = dirv.to_track_quat('Z', 'Y').to_matrix()
            base = off + lean * L * rng.uniform(0.6, 0.9)
            for v in br['verts']:
                v.co.z += bl / 2
                v.co = rb @ v.co + base
            bark |= {f for v in br['verts'] for f in v.link_faces}
    cz = H * (1.0 - crown_h * 0.7)
    for i in range(int(lobes * 1.8)):
        a = rng.uniform(0, 6.28)
        rr = crown_w * 0.5 * math.sqrt(rng.uniform(0.05, 1.0)) * 0.85
        zt = cz + rng.uniform(-0.4, 0.45) * H * crown_h * (1.0 - 0.5 * rr / (crown_w * 0.5))
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, zt))
        _lobe(bm, c, crown_w * rng.uniform(0.13, 0.22), seed, i, rough=0.6, flat=0.55)
    for f in bm.faces:
        f.material_index = 0 if f in bark else 1
    return _finish(bm, name, coll, mats)


def make_juniper(name, coll, mats, H, seed, clumps=6, width=0.9):
    """Utah juniper / pinyon: short twisted trunk(s) and irregular, asymmetric foliage clumps."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bark = set()
    for t in range(rng.choice((1, 2, 2, 3))):
        a = rng.uniform(0, 6.28)
        dirv = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.0)).normalized()
        L = H * rng.uniform(0.35, 0.55)
        tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.06 * H + 0.04, radius2=0.02 * H, depth=L)
        rot = dirv.to_track_quat('Z', 'Y').to_matrix()
        for v in tr['verts']:
            v.co.z += L / 2 - 0.15
            v.co = rot @ v.co
            v.co.x += 0.05 * math.sin(v.co.z * 3 + seed)
        bark |= {f for v in tr['verts'] for f in v.link_faces}
    side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * 0.25 * H
    for i in range(clumps):
        a = rng.uniform(0, 6.28)
        rr = H * width * 0.35 * math.sqrt(rng.random())
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, H * rng.uniform(0.45, 0.85))) + side * rng.uniform(0, 1)
        _lobe(bm, c, H * rng.uniform(0.16, 0.27), seed, i, rough=0.55, flat=0.6)
    for f in bm.faces:
        f.material_index = 0 if f in bark else 1
    return _finish(bm, name, coll, mats)


def make_palm(name, coll, mats, H, seed, fronds=12, lean=0.35):
    """Coconut palm: a slender ringed trunk that leans and curves back up, and a crown of arching fronds,
    each a midrib with a comb of leaflets on both sides."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bark = set()
    a0 = rng.uniform(0, 6.28)
    lean_dir = Vector((math.cos(a0), math.sin(a0), 0.0))
    segs, seg_v = 14, 8

    def spine(t):           # trunk centre line: leans out, then curves back toward vertical
        off = lean_dir * (H * lean * (t - 0.55 * t * t))
        return Vector((off.x, off.y, H * t))
    rings = []
    for i in range(segs + 1):
        t = i / segs
        r = 0.18 * (1.0 - 0.35 * t) + 0.08 * max(0.0, 0.12 - t) / 0.12       # swollen base
        r *= 1.0 + 0.04 * math.sin(i * 2.7)                                 # leaf-scar rings
        c = spine(t)
        ring = []
        for k in range(seg_v):
            ang = 2 * math.pi * k / seg_v
            ring.append(bm.verts.new(c + Vector((math.cos(ang) * r, math.sin(ang) * r, 0.0))))
        rings.append(ring)
    for i in range(segs):
        for k in range(seg_v):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % seg_v], rings[i + 1][(k + 1) % seg_v], rings[i + 1][k]))
            bark.add(f)
    top = spine(1.0)
    for j in range(fronds):
        az = 2 * math.pi * j / fronds + rng.uniform(-0.2, 0.2)
        rise = rng.uniform(-0.15, 0.75)                    # some fronds up, older ones hanging
        L = H * rng.uniform(0.32, 0.42)
        d = Vector((math.cos(az), math.sin(az), 0.0))
        side = Vector((-d.y, d.x, 0.0))
        n = 16
        prev = None
        for i in range(n + 1):
            t = i / n
            p = top + d * (L * t) + Vector((0, 0, L * (rise * t - 0.75 * t * t)))
            w = L * 0.16 * math.sin(math.pi * min(1.0, t * 1.15)) + 0.02
            if prev is not None and i % 1 == 0:
                for sgn in (-1.0, 1.0):                    # one leaflet each side, drooping
                    tip = p + side * (sgn * w) + Vector((0, 0, -w * 0.45)) + d * (-0.08 * L / n)
                    q = p + d * (0.35 * L / n)
                    bm.faces.new((bm.verts.new(prev), bm.verts.new(q), bm.verts.new(tip + d * 0.05),
                                  bm.verts.new(tip)))
            prev = p.copy()
    for f in bm.faces:
        f.material_index = 0 if f in bark else 1
    return _finish(bm, name, coll, mats)


def make_column_piece(name, coll, mats, d, L, seed, tilt_top=0.08):
    """Hexagonal basalt column section (fallen or broken), origin at the base."""
    rng = random.Random(seed)
    bm = bmesh.new()
    sides = rng.choice((5, 6, 6, 6, 7))
    ring = []
    for k in range(sides):
        a = 2 * math.pi * k / sides + rng.uniform(-0.12, 0.12)
        r = d * 0.5 * rng.uniform(0.9, 1.1)
        ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0.0)))
    bottom = bm.faces.new(ring)
    ext = bmesh.ops.extrude_face_region(bm, geom=[bottom])
    top_verts = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in top_verts:
        v.co.z += L + tilt_top * d * (v.co.x / d)
    top_face = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMFace)]
    if top_face:
        r = bmesh.ops.poke(bm, faces=top_face)
        for v in r['verts']:
            v.co.z += rng.choice((-1, 1)) * 0.08 * d
    bmesh.ops.reverse_faces(bm, faces=[bottom]) if bottom.is_valid else None
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.5:
            e.smooth = False
    # Broken columns lie where they fell. Standing on end they poke out of rims like fence posts.
    for v in bm.verts:
        x, y, z = v.co
        v.co = (x, z - L * 0.5, -y + d * 0.3)
    bm.normal_update()
    return _finish(bm, name, coll, mats, smooth=True)


def _family(fam, coll, M, key):
    """Create one proxy family into `coll`. M is the dict from ae_materials.build_presets()."""
    F, bark = M["fol"], M["bark"]
    rock, rock_wet, peb = M["rock"][key], M["rock_wet"][key], M["pebble"][key]
    if fam == "none":
        return
    if fam == "spruce":
        for i, (H, R, tiers, tips, seed) in enumerate([(14.0, 3.0, 14, 8, 3), (17.0, 3.4, 16, 9, 7),
                                                       (11.0, 2.6, 12, 7, 11), (8.0, 2.1, 10, 7, 19)]):
            make_conifer(f"{coll.name}_spruce{i}", coll, [bark, F["needles"]], H, R, tiers, tips, seed)
    elif fam == "fir":
        for i, (H, R, tiers, tips, seed, lean) in enumerate([(7.0, 1.3, 10, 6, 5, 1.0), (5.0, 1.1, 8, 6, 9, -0.6),
                                                             (8.5, 1.4, 11, 7, 13, 0.4)]):
            make_conifer(f"{coll.name}_fir{i}", coll, [bark, F["needles_hi"]], H, R, tiers, tips, seed, lean=lean)
    elif fam in ("heath", "gorse", "tropical_shrub", "sage", "moss"):
        fol = {"heath": "heath", "gorse": "gorse", "tropical_shrub": "tropical", "sage": "sage", "moss": "moss"}[fam]
        dims = {"heath": [(1.6, 1.0, 7), (1.1, 0.8, 5), (2.2, 1.3, 9)],
                "gorse": [(1.8, 1.2, 8), (1.2, 0.9, 6), (2.4, 1.4, 10)],
                "tropical_shrub": [(2.4, 1.8, 9), (1.6, 1.3, 7), (3.0, 2.2, 11)],
                "sage": [(0.9, 0.6, 6), (0.7, 0.5, 5), (1.2, 0.7, 7)],
                "moss": [(1.3, 0.3, 6), (0.9, 0.25, 5), (1.8, 0.35, 8)]}[fam]
        for i, (w, h, lobes) in enumerate(dims):
            make_shrub(f"{coll.name}_{fam}{i}", coll, [F[fol]], w, h, lobes, 2 * i + 2)
    elif fam == "broadleaf":
        for i, (H, W, seed) in enumerate([(12.0, 8.0, 3), (9.0, 6.5, 5), (15.0, 9.5, 8)]):
            make_broadleaf(f"{coll.name}_broadleaf{i}", coll, [bark, F["broadleaf"]], H, W, seed)
    elif fam == "tropical":
        for i, (H, W, seed, tr) in enumerate([(10.0, 7.0, 4, 1), (7.0, 6.0, 6, 2), (13.0, 9.0, 9, 1), (5.5, 4.5, 12, 2)]):
            make_broadleaf(f"{coll.name}_tropical{i}", coll, [bark, F["tropical"]], H, W, seed, lobes=12,
                           trunks=tr, crown_h=0.55)
    elif fam == "palm":
        for i, (H, seed, lean) in enumerate([(12.0, 3, 0.35), (9.0, 7, 0.5), (14.0, 11, 0.2), (7.0, 13, 0.6)]):
            make_palm(f"{coll.name}_palm{i}", coll, [bark, F["tropical"]], H, seed, lean=lean)
    elif fam == "juniper":
        for i, (H, seed) in enumerate([(4.0, 2), (3.0, 5), (5.0, 7)]):
            make_juniper(f"{coll.name}_juniper{i}", coll, [bark, F["juniper"]], H, seed)
    elif fam == "pinyon":
        for i, (H, seed) in enumerate([(6.0, 11), (4.5, 13), (7.0, 17)]):
            make_juniper(f"{coll.name}_pinyon{i}", coll, [bark, F["pinyon"]], H, seed, clumps=8, width=0.7)
    elif fam in ("temperate", "iceland", "lush", "dry", "tropical_grass"):
        gm = M["grass"]["tropical" if fam == "tropical_grass" else fam]
        spec = {"dry": [(14, 0.25, 0.6, 0.12, 1), (10, 0.2, 0.45, 0.1, 2), (18, 0.3, 0.7, 0.14, 3)],
                "lush": [(34, 0.25, 0.55, 0.14, 1), (40, 0.3, 0.7, 0.16, 2), (28, 0.2, 0.4, 0.12, 3)]}.get(
            fam, [(26, 0.18, 0.42, 0.12, 1), (34, 0.3, 0.7, 0.16, 2), (20, 0.12, 0.3, 0.1, 3), (30, 0.25, 0.55, 0.14, 4)])
        for i, (n, hmin, hmax, r, seed) in enumerate(spec):
            make_grass(f"{coll.name}_grass{i}", coll, [gm], n, hmin, hmax, r, seed)
    elif fam == "hull":
        for i, (sz, seed) in enumerate([(1.4, 1), (1.1, 2), (1.8, 3), (1.0, 4), (1.5, 5), (1.2, 6)]):
            make_hull_rock(f"{coll.name}_boulder{i}", coll, [rock], sz, seed, npts=30, aniso=(1.0, 0.85, 0.62),
                           sink=0.3, jitter=0.025)
    elif fam == "hull_small":
        for i, seed in enumerate(range(10, 16)):
            make_hull_rock(f"{coll.name}_scree{i}", coll, [rock], 0.5, seed, npts=16, aniso=(1.0, 0.75, 0.5),
                           sink=0.25, cuts=1, jitter=0.01)
    elif fam == "column":
        for i, (L, seed) in enumerate([(1.2, 1), (0.6, 2), (2.0, 3), (0.9, 4), (1.6, 5)]):
            make_column_piece(f"{coll.name}_column{i}", coll, [rock], 0.9, L, seed)
    elif fam == "column_small":
        for i, (L, seed) in enumerate([(0.35, 6), (0.5, 7), (0.25, 8), (0.45, 9)]):
            make_column_piece(f"{coll.name}_colbit{i}", coll, [rock], 0.45, L, seed)
    elif fam in ("round", "flint"):
        for i, seed in enumerate(range(20, 24)):
            make_rock(f"{coll.name}_pebble{i}", coll, [peb], 0.5, seed, cuts=0, subdiv=3,
                      aniso=(1.0, 0.72, 0.38) if fam == "round" else (1.0, 0.8, 0.6),
                      rough=0.06 if fam == "round" else 0.2, sink=0.25)
    elif fam == "stalactite":
        for i, (L, r, seed) in enumerate([(0.9, 0.12, 1), (1.4, 0.16, 2), (2.0, 0.2, 3)]):
            make_stalactite(f"{coll.name}_stalactite{i}", coll, [rock_wet], L, r, seed)
    elif fam == "slab":
        for i, (seed, cuts) in enumerate([(31, 12), (32, 14), (33, 11), (34, 13), (35, 15)]):
            make_hull_rock(f"{coll.name}_slab{i}", coll, [rock], 1.6, seed, npts=cuts + 10,
                           aniso=(1.0, 0.7, 0.32), sink=0.6, jitter=0.03)


ROCK_FAMILIES = {"hull", "hull_small", "column", "column_small", "round", "flint", "stalactite", "slab", "none"}  # own rock colours


PLANT_SLOTS = ("Trees Lowland", "Trees Highland", "Shrubs", "Grass")


def load_plants():
    """The real plants (plants/plants.blend, made by plant_bridge.py): {family: collection}. Gives them the landscape's
    distance haze, or far trees would stand out dark and sharp."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plants", "plants.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n.startswith("AEP_")]
    out = {c.name[4:].split(".")[0]: c for c in dst.collections}
    for m in {m for c in out.values() for o in c.objects for m in o.data.materials}:
        nt = m.node_tree
        o = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
        into = o.inputs["Surface"]
        n = into.links[0].from_node
        if n.bl_idname == "ShaderNodeMixShader":       # cut-out leaves: haze on the leaf, not on the holes around it
            into = n.inputs[2]
        src = into.links[0].from_socket
        hz = nt.nodes.new("ShaderNodeGroup")
        hz.node_tree = bpy.data.node_groups["AE_Haze"]
        nt.links.new(src, hz.inputs[0])
        nt.links.new(hz.outputs[0], into)
    return out


def plant_names():
    """{slot: [family per preset]} for the four plant slots, as plant-lab assigns them; "none" where there is none."""
    from ae_geology import PRESETS
    land = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plants", "plants.json")))["landscapes"]
    return {slot: [land[p["name"]].get(slot, "none") for p in PRESETS] for slot in PLANT_SLOTS}


def plant_collections():
    fam = load_plants()
    fam["none"] = bpy.data.collections.new("AEP_none")
    return {slot: [fam[n] for n in names] for slot, names in plant_names().items()}


def build_presets(M):
    """Collections AE_Assets/<preset>/<slot>; returns {slot: [collection per preset]}."""
    from ae_geology import PRESETS, SLOTS
    scene_root = bpy.context.scene.collection
    root = bpy.data.collections.get(ROOT) or bpy.data.collections.new(ROOT)
    if root.name not in scene_root.children:
        scene_root.children.link(root)
    out = {s: [] for s in SLOTS}
    done = {}
    for pr in PRESETS:
        key, a = pr["key"], pr["assets"]
        pc = bpy.data.collections.get("AE_" + key) or bpy.data.collections.new("AE_" + key)
        if pc.name not in root.children:
            root.children.link(pc)
        fams = {"Trees Lowland": a["trees"], "Trees Highland": a["trees_high"], "Shrubs": a["shrubs"],
                "Grass": "tropical_grass" if a["grass"] == "tropical" else a["grass"],
                "Boulders": "column" if a["rocks"] == "column" else "hull",
                "Scree": "column_small" if a["rocks"] == "column" else "hull_small",
                "Pebbles": a["pebbles"], "Stalactites": a["stalactites"], "Cliff Rocks": a["cliffrocks"]}
        for slot, fam in fams.items():
            c = _collection(f"AE_{key}_{slot.replace(' ', '')}", pc)
            if fam in done:                       # plants look the same everywhere: share the meshes
                for src in done[fam]:
                    c.objects.link(bpy.data.objects.new(f"{c.name}_{src.name.rsplit('_', 1)[-1]}", src.data))
            else:
                _family(fam, c, M, key)
                if fam not in ROCK_FAMILIES:
                    done[fam] = list(c.objects)
            out[slot].append(c)
    lc = bpy.context.view_layer.layer_collection.children.get(ROOT)
    if lc:
        lc.exclude = True
    return out
