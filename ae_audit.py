# SPDX-License-Identifier: GPL-3.0-or-later
"""Mesh audit: measures the generated terrain for the faults that show up as render artifacts.
usage: python ae_audit.py BLEND "Preset Name" OUT.json [--set "Name=val;..."]
Counts self-intersections (overlapping geometry), fold-overs, loose shells, holes, non-manifold edges,
degenerate and sliver triangles, and shading normals that disagree with the surface.
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import ae_geonodes

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[-3:]
blend, preset, out = argv[0], argv[1], argv[2]
sets = {}
if "--set" in argv:
    for kv in argv[argv.index("--set") + 1].split(";"):
        k, v = kv.split("=")
        sets[k.strip()] = v.strip()

bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects["AE_Terrain"]
mod = [m for m in ob.modifiers if m.type == 'NODES'][0]
for sm in ob.modifiers:
    if sm.type == 'SUBSURF':
        sm.show_viewport = False
S = ae_geonodes.set_input
S(mod, "Geology", preset)
S(mod, "Show Water", False)
S(mod, "Show Scatter", False)
S(mod, "Flows", 0.0)
S(mod, "Viewport Voxel Size", 0.4)        # audit at render resolution
for k, v in sets.items():
    try:
        v = float(v)
    except ValueError:
        v = {"true": True, "false": False}.get(v.lower(), v)
    S(mod, k, v)

t0 = time.time()
dg = bpy.context.evaluated_depsgraph_get()
me = ob.evaluated_get(dg).to_mesh()
me.calc_loop_triangles()
nv, nt = len(me.vertices), len(me.loop_triangles)
co = np.zeros(nv * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
vn = np.zeros(nv * 3); me.vertices.foreach_get("normal", vn); vn = vn.reshape(-1, 3)
tri = np.zeros(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
t_eval = time.time() - t0
R = {"preset": preset, "verts": nv, "tris": nt, "eval_s": round(t_eval, 1)}

a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
fn = np.cross(b - a, c - a)
area = 0.5 * np.linalg.norm(fn, axis=1)
fnu = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
cen = (a + b + c) / 3.0
el = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
R["area_m2"] = round(float(area.sum()), 1)
R["degenerate_tris"] = int((area < 1e-7).sum())
# sliver: longest edge much longer than the triangle's height
height = 2 * area / np.maximum(el.max(1), 1e-12)
R["sliver_tris"] = int(((height / np.maximum(el.max(1), 1e-12)) < 0.05).sum())
R["stretched_tris"] = int((el.max(1) > 5 * np.median(el)).sum())
R["median_edge_m"] = round(float(np.median(el)), 3)
R["max_edge_m"] = round(float(el.max()), 2)

# ---- edges: holes, non-manifold, folds
e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
ef = np.concatenate([np.arange(nt)] * 3)
es = np.sort(e, axis=1)
key = es[:, 0] * nv + es[:, 1]
order = np.argsort(key, kind="stable")
ks, fs = key[order], ef[order]
uniq, start, counts = np.unique(ks, return_index=True, return_counts=True)
R["non_manifold_edges"] = int((counts > 2).sum())
bidx = start[counts == 1]
bverts = np.unique(es[order][bidx].ravel())
# boundary edges on the crop frame are expected; anything else is a hole
mn, mx = co.min(0), co.max(0)
bp = co[bverts]
on_frame = ((bp[:, 0] < mn[0] + 1.0) | (bp[:, 0] > mx[0] - 1.0) | (bp[:, 1] < mn[1] + 1.0) | (bp[:, 1] > mx[1] - 1.0)
            | (bp[:, 2] < mn[2] + 1.0))
R["boundary_edges"] = int(len(bidx))
R["hole_verts"] = int((~on_frame).sum())
two = start[counts == 2]
f1, f2 = fs[two], fs[two + 1]
dots = (fnu[f1] * fnu[f2]).sum(1)
ok = (area[f1] > 1e-7) & (area[f2] > 1e-7)
R["folds_over_120deg"] = int(((dots < -0.5) & ok).sum())
R["creases_over_80deg"] = int(((dots < 0.17) & ok).sum())
fold_pos = cen[f1[(dots < -0.5) & ok]]

# ---- loose shells (floating bits, buried bubbles)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ue = np.unique(es, axis=0)
_, lab = connected_components(coo_matrix((np.ones(len(ue), dtype=np.int8), (ue[:, 0], ue[:, 1])), shape=(nv, nv)),
                              directed=False)
ids, cnt = np.unique(lab, return_counts=True)
R["shells"] = int(len(ids))
main = ids[np.argmax(cnt)]
small = ids[ids != main]
R["loose_shells"] = int(len(small))
R["loose_shell_verts"] = int(cnt[ids != main].sum())
loose = []
for sid in small[np.argsort(-cnt[ids != main])][:12]:
    p = co[lab == sid]
    loose.append({"verts": int(len(p)), "center": [round(float(x), 1) for x in p.mean(0)],
                  "size": [round(float(x), 1) for x in (p.max(0) - p.min(0))]})
R["loose_examples"] = loose

# ---- shading normals vs surface
tn = (vn[tri[:, 0]] * fnu).sum(1), (vn[tri[:, 1]] * fnu).sum(1), (vn[tri[:, 2]] * fnu).sum(1)
worst = np.minimum(np.minimum(tn[0], tn[1]), tn[2])
R["normals_off_over_75deg"] = int(((worst < 0.26) & (area > 1e-7)).sum())
R["normals_flipped"] = int(((worst < 0.0) & (area > 1e-7)).sum())

# ---- self-intersections
t1 = time.time()
tree = BVHTree.FromPolygons(co.tolist(), tri.tolist(), epsilon=0.0)
pairs = np.array(tree.overlap(tree), dtype=np.int64)
if len(pairs):
    pairs = pairs[pairs[:, 0] < pairs[:, 1]]
    ta, tb = tri[pairs[:, 0]], tri[pairs[:, 1]]
    share = (ta[:, :, None] == tb[:, None, :]).any(axis=(1, 2))
    pairs = pairs[~share]
    pairs = pairs[(area[pairs[:, 0]] > 1e-7) & (area[pairs[:, 1]] > 1e-7)]
R["self_intersecting_pairs"] = int(len(pairs))
R["bvh_s"] = round(time.time() - t1, 1)
isect_pos = cen[pairs[:, 0]] if len(pairs) else np.zeros((0, 3))


def clusters(pts, cell=4.0, top=10):
    if not len(pts):
        return []
    q = np.floor(pts / cell).astype(np.int64)
    u, inv, c = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    res = []
    for i in np.argsort(-c)[:top]:
        res.append({"n": int(c[i]), "at": [round(float(x), 1) for x in pts[inv.ravel() == i].mean(0)]})
    return res


R["hole_clusters"] = clusters(bp[~on_frame], 8.0)
R["isect_clusters"] = clusters(isect_pos)
R["fold_clusters"] = clusters(fold_pos)
json.dump(R, open(out, "w"), indent=1)
keys = ["verts", "tris", "self_intersecting_pairs", "folds_over_120deg", "creases_over_80deg", "loose_shells",
        "loose_shell_verts", "hole_verts", "non_manifold_edges", "degenerate_tris", "sliver_tris", "stretched_tris",
        "normals_off_over_75deg", "normals_flipped", "max_edge_m", "eval_s"]
print("AUDIT", preset, " ".join(f"{k}={R[k]}" for k in keys), flush=True)
