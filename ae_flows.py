# SPDX-License-Identifier: GPL-3.0-or-later
"""Water and lava that really run over the finished terrain.

Bundles of strands start at springs, are pulled down by gravity, slide along the surface and leave it where the
ground drops away. The path of every strand becomes a thin tube, so a cascade is a braid of separate threads that
split round ledges and fall free from overhangs. Where a flow reaches the sea it raises foam (used by the foam
sheet) and mist or steam. All parameters come from the geology; the modifier's Flows input scales the number of springs.
"""


def trace(T, pval, switch, terrain, spring_field, sea, voxel, seed, amount, steps=170):
    """Returns (tube mesh, points of the flow near the sea, mist points). Attributes on all: fs step, fid strand."""
    A = lambda n, t='FLOAT': T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": n}, data_type=t), "Attribute")
    store = lambda g, n, v, t='FLOAT': T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": g, "Name": n, "Value": v},
                                                    data_type=t, domain='POINT'))
    rnd = lambda lo, hi, s: T.out(T.new("FunctionNodeRandomValue", {"Min": lo, "Max": hi, "Seed": s}, data_type='FLOAT'))
    P = T.out(T.new("GeometryNodeInputPosition"))
    sel = T.out(T.new("FunctionNodeCompare", {"A": spring_field, "B": 0.3}, data_type='FLOAT', operation='GREATER_THAN'))
    d = T.new("GeometryNodeDistributePointsOnFaces", {"Mesh": terrain, "Selection": sel, "Distance Min": pval("flow_gap"),
              "Density Max": T.mul(amount, 0.25), "Density Factor": spring_field, "Seed": T.add(seed, 1201)},
              distribute_method='POISSON')
    pts = store(T.out(d, "Points"), "fbig", rnd(0.55, 1.25, 1202))
    dup = T.new("GeometryNodeDuplicateElements", {"Geometry": pts, "Amount": pval("flow_n")}, domain='POINT')
    w = T.mul(T.mul(pval("flow_width"), 0.5), A("fbig"))
    # denser in the middle of the stream
    ja = T.mul(rnd(-1.0, 1.0, 1203), rnd(0.2, 1.0, 1204))
    jb = T.mul(rnd(-1.0, 1.0, 1205), rnd(0.2, 1.0, 1206))
    pts = T.out(T.new("GeometryNodeSetPosition", {"Geometry": T.out(dup, "Geometry"),
                                                   "Offset": T.xyz(T.mul(ja, w), T.mul(jb, w), 0.4)}))
    pts = store(pts, "fid", T.out(T.new("GeometryNodeInputIndex")))
    pts = store(pts, "fgrp", T.m('FLOOR', T.m('DIVIDE', T.add(T.out(T.new("GeometryNodeInputIndex")), 0.5), T.m('FLOOR', pval("flow_n")))))
    pts = store(pts, "fv", (0.0, 0.0, 0.0), 'FLOAT_VECTOR')
    pts = store(pts, "fgnd", 0.0)

    ri, ro = T.new("GeometryNodeRepeatInput"), T.new("GeometryNodeRepeatOutput")
    ri.pair_with_output(ro)
    ro.repeat_items.new('GEOMETRY', "Trail")
    T.inp(ri, "Iterations", steps)
    T.L.new(pts, ri.inputs["Geometry"])
    g = ri.outputs["Geometry"]
    dt, fric, drag = pval("flow_dt"), pval("flow_friction"), 0.045
    wander = T.v('SCALE', T.v('SUBTRACT', T.noise(T.v('ADD', P, T.xyz(0.0, 0.0, T.mul(A("fid"), 0.31))), 0.8, 3.0, 0.65, out="Color"),
                              (0.5, 0.5, 0.5)), scale=T.mul(T.mul(pval("flow_wander"), dt), T.add(0.5, T.mul(T.mn(T.v('LENGTH', A("fv", 'FLOAT_VECTOR')), 14.0), 0.16))))
    vel = T.v('ADD', T.v('SCALE', A("fv", 'FLOAT_VECTOR'), scale=1.0 - drag), T.xyz(0.0, 0.0, T.mul(dt, -9.8)))
    vel = T.v('ADD', vel, wander)
    # a stream holds together: on the ground its threads are drawn to their common centre, in free fall they spread
    acc = T.new("GeometryNodeAccumulateField", {"Value": P, "Group ID": A("fgrp")}, data_type='FLOAT_VECTOR', domain='POINT')
    mean = T.v('SCALE', T.out(acc, "Total"), scale=T.m('DIVIDE', 1.0, T.m('FLOOR', pval("flow_n"))))
    pull = T.v('SUBTRACT', mean, P)
    pull = T.v('SCALE', pull, scale=T.mul(T.mul(pval("flow_hold"), dt), T.inv(T.ss(T.v('LENGTH', pull), 6.0, 12.0))))
    vel = T.v('ADD', vel, T.v('SCALE', pull, scale=A("fgnd")))
    alive = T.m('GREATER_THAN', T.sep(P)[2], T.sub(sea, 0.4))
    vel = T.v('SCALE', vel, scale=alive)
    new = T.v('ADD', P, T.v('SCALE', vel, scale=dt))
    near = T.new("GeometryNodeProximity", {"Geometry": terrain, "Source Position": new}, target_element='FACES')
    nrm = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": terrain, "Value": T.out(T.new("GeometryNodeInputNormal"), "Normal"),
                      "Sample Position": new}, data_type='FLOAT_VECTOR'), "Value")
    nrm = T.v('NORMALIZE', nrm)
    lift = T.mul(pval("flow_strand"), 0.6)
    away = T.v('DOT_PRODUCT', T.v('SUBTRACT', new, T.out(near, "Position")), nrm)
    hit = T.mul(T.m('LESS_THAN', away, lift), alive)
    slide = T.v('SUBTRACT', vel, T.v('SCALE', nrm, scale=T.mn(T.v('DOT_PRODUCT', vel, nrm), 0.0)))
    slide = T.v('SCALE', slide, scale=fric)
    mixv = lambda a, b: T.v('ADD', T.v('SCALE', a, scale=T.sub(1.0, hit)), T.v('SCALE', b, scale=hit))
    g = store(g, "fp", mixv(new, T.v('ADD', T.out(near, "Position"), T.v('SCALE', nrm, scale=lift))), 'FLOAT_VECTOR')
    # impact: how hard a falling thread lands (drives the mist)
    g = store(g, "fimp", T.mul(hit, T.mx(T.sub(T.mul(T.v('DOT_PRODUCT', vel, nrm), -1.0), 3.0), 0.0)))
    g = store(g, "fv", mixv(vel, slide), 'FLOAT_VECTOR')
    g = store(g, "fgnd", hit)
    g = store(g, "fs", T.out(ri, "Iteration"))
    g = T.out(T.new("GeometryNodeSetPosition", {"Geometry": g, "Position": A("fp", 'FLOAT_VECTOR')}))
    j = T.new("GeometryNodeJoinGeometry")
    T.L.new(g, j.inputs[0])
    T.L.new(ri.outputs["Trail"], j.inputs[0])
    T.L.new(g, ro.inputs["Geometry"])
    T.L.new(T.out(j), ro.inputs["Trail"])

    trail = ro.outputs["Trail"]
    dead = T.m('LESS_THAN', T.sep(P)[2], T.sub(sea, 0.3))
    trail = T.out(T.new("GeometryNodeDeleteGeometry", {"Geometry": trail, "Selection": dead}, domain='POINT', mode='ALL'))
    cur = T.out(T.new("GeometryNodePointsToCurves", {"Points": trail, "Curve Group ID": A("fid"), "Weight": A("fs")}))
    prof = T.out(T.new("GeometryNodeCurvePrimitiveCircle", {"Resolution": 6, "Radius": 1.0}, mode='RADIUS'), "Curve")
    speed = T.v('LENGTH', A("fv", 'FLOAT_VECTOR'))
    r_id = T.out(T.new("ShaderNodeTexWhiteNoise", {"Vector": T.xyz(A("fid"), 3.0, 1.0)}, noise_dimensions='3D'), "Value")
    rad = T.mul(T.mul(pval("flow_strand"), T.mixf(r_id, 0.55, 1.3)), T.ss(A("fs"), 0.0, 14.0))
    rad = T.mul(rad, T.add(0.7, T.mul(T.noise(T.xyz(T.mul(A("fid"), 1.7), T.mul(A("fs"), 0.35), 0.0), 1.0, 3.0, 0.65), 0.9)))
    c2m = T.new("GeometryNodeCurveToMesh", {"Curve": cur, "Profile Curve": prof, "Fill Caps": True})
    if "Scale" in c2m.inputs:
        T.inp(c2m, "Scale", rad)
    else:
        T.L.new(T.out(T.new("GeometryNodeSetCurveRadius", {"Curve": cur, "Radius": rad})), c2m.inputs["Curve"])
    tubes = T.out(T.new("GeometryNodeSetShadeSmooth", {"Mesh": T.out(c2m), "Shade Smooth": True}))
    at_sea = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": trail, "Selection":
                         T.m('LESS_THAN', T.sep(P)[2], T.add(sea, 0.7))}, domain='POINT'), "Selection")
    return tubes, at_sea, trail


def mist(T, pval, trail, sea, seed):
    """Soft puffs where water lands hard, or steam columns where lava meets the sea."""
    A = lambda n: T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": n}, data_type='FLOAT'), "Attribute")
    rnd = lambda lo, hi, s: T.out(T.new("FunctionNodeRandomValue", {"Min": lo, "Max": hi, "Seed": s}, data_type='FLOAT'))
    P = T.out(T.new("GeometryNodeInputPosition"))
    low = T.m('LESS_THAN', T.sep(P)[2], T.add(sea, 0.9))
    foot = T.inv(T.ss(T.sep(P)[2], T.add(sea, 0.5), T.add(sea, 5.0)))                       # spray hangs at the foot of a fall
    wet = T.m('LESS_THAN', pval("steam"), 0.001)
    chance = T.add(T.mul(T.mul(T.clamp01(T.mul(A("fimp"), 0.14)), 0.12), wet),
                   T.add(T.mul(T.mul(foot, wet), 0.07), T.mul(low, pval("steam"))))
    sel = T.m('LESS_THAN', rnd(0.0, 1.0, 1301), chance)
    pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": trail, "Selection": sel}, domain='POINT'), "Selection")
    st = T.m('GREATER_THAN', pval("steam"), 0.001)
    up = T.mul(st, T.mul(rnd(0.0, 1.0, 1302), 26.0))                      # steam rises and drifts
    off = T.xyz(T.add(rnd(-1.2, 1.2, 1303), T.mul(up, 0.55)), T.add(rnd(-1.2, 1.2, 1304), T.mul(up, 0.25)), T.add(up, 0.6))
    pts = T.out(T.new("GeometryNodeSetPosition", {"Geometry": pts, "Offset": off}))
    ball = T.out(T.new("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 3}), "Mesh")
    size = T.mul(rnd(0.7, 1.9, 1305), T.add(1.0, T.mul(st, T.mul(T.sub(T.sep(P)[2], sea), 0.13))))
    return T.out(T.new("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": ball, "Scale": size}))
