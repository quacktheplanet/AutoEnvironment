# SPDX-License-Identifier: GPL-3.0-or-later
"""Water and lava that really run over the finished terrain.

Bundles of strands start at springs, are pulled down by gravity, slide along the surface and leave it where the
ground drops away. The path of every strand becomes a thin tube, so a cascade is a braid of separate threads that
split round ledges and fall free from overhangs. Where a flow reaches the sea it raises foam (used by the foam
sheet) and mist or steam.

Water follows what CodeWorld's docs/FALLING_WATER.md teaches. Every thread has a weight: heavy ones reach some 40 m/s,
fine spray gives up near 11, so they part on the way down. A thread knows its age in seconds (ft), so the shader can
tear it into pieces that belong to the moment they left the lip: they stretch as they speed up, come in surges, and
move with the timeline without the landscape being worked out again. fwht says how torn and white the water is.
All parameters come from the geology; the modifier's Flows input scales the number of springs.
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
    pts = store(pts, "fside", T.add(ja, T.mul(jb, 1.7)))                               # place across the stream: neighbours share surges
    pts = store(pts, "fid", T.out(T.new("GeometryNodeInputIndex")))
    pts = store(pts, "fgrp", T.m('FLOOR', T.m('DIVIDE', T.add(T.out(T.new("GeometryNodeInputIndex")), 0.5), T.m('FLOOR', pval("flow_n")))))
    pts = store(pts, "fv", (0.0, 0.0, 0.0), 'FLOAT_VECTOR')
    pts = store(pts, "fgnd", 0.0)
    pts = store(pts, "fw", T.m('POWER', rnd(0.0, 1.0, 1207), 1.4))                      # weight: few heavy threads, much spray
    pts = store(pts, "fwht", 0.0)
    pts = store(pts, "fspd", 0.0)
    air = pval("flow_air")                                                             # 1 water, 0 lava

    ri, ro = T.new("GeometryNodeRepeatInput"), T.new("GeometryNodeRepeatOutput")
    ri.pair_with_output(ro)
    ro.repeat_items.new('GEOMETRY', "Trail")
    T.inp(ri, "Iterations", steps)
    T.L.new(pts, ri.inputs["Geometry"])
    g = ri.outputs["Geometry"]
    dt, fric, drag = pval("flow_dt"), pval("flow_friction"), 0.045
    wander = T.v('SCALE', T.v('SUBTRACT', T.noise(T.v('ADD', P, T.xyz(0.0, 0.0, T.mul(A("fid"), 0.31))), 0.8, 3.0, 0.65, out="Color"),
                              (0.5, 0.5, 0.5)), scale=T.mul(T.mul(pval("flow_wander"), dt), T.add(0.5, T.mul(T.mn(T.v('LENGTH', A("fv", 'FLOAT_VECTOR')), 14.0), 0.16))))
    v0 = T.v('LENGTH', A("fv", 'FLOAT_VECTOR'))
    vt = T.add(11.0, T.mul(A("fw"), 32.0))                                             # speed at which the air holds it
    drag = T.mixf(air, drag, T.mn(T.mul(T.mul(T.m('DIVIDE', 9.8, T.mul(vt, vt)), v0), dt), 0.5))
    vel = T.v('ADD', T.v('SCALE', A("fv", 'FLOAT_VECTOR'), scale=T.sub(1.0, drag)), T.xyz(0.0, 0.0, T.mul(dt, -9.8)))
    wander = T.v('SCALE', wander, scale=T.mixf(air, 1.0, T.sub(1.0, T.mul(A("fw"), 0.75))))    # spray strays, slugs do not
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
    sp1 = T.v('LENGTH', A("fv", 'FLOAT_VECTOR'))
    g = store(g, "fspd", sp1)
    white = T.add(A("fwht"), T.mul(dt, T.mixf(hit, T.mul(T.ss(sp1, 3.0, 9.0), 1.5),
                                              T.sub(T.mul(T.ss(sp1, 3.0, 8.0), 1.2), 0.25))))
    g = store(g, "fwht", T.clamp01(T.add(white, T.mul(T.ss(A("fimp"), 1.0, 5.0), 0.5))))
    g = store(g, "ft", T.mul(T.out(ri, "Iteration"), dt))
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
    # water: heavy threads are thicker; every fifth thread is a wide faint veil of drops around the others
    veil = T.mul(air, T.m('LESS_THAN', T.out(T.new("ShaderNodeTexWhiteNoise", {"Vector": T.xyz(A("fid"), 7.0, 2.0)},
                                                   noise_dimensions='3D'), "Value"), 0.3))
    wr = T.mul(T.mul(pval("flow_strand"), T.add(0.35, T.mul(A("fw"), 1.25))), T.ss(A("fs"), 0.0, 10.0))
    wr = T.mul(wr, T.mixf(veil, T.add(0.8, T.mul(A("fwht"), 0.5)), T.add(1.0, T.mul(A("fwht"), 7.0))))
    rad = T.mixf(air, rad, wr)
    cur = store(cur, "fveil", veil)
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
    """A real cloud where water lands hard, or steam columns where lava meets the sea. Returns a volume."""
    A = lambda n: T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": n}, data_type='FLOAT'), "Attribute")
    rnd = lambda lo, hi, s: T.out(T.new("FunctionNodeRandomValue", {"Min": lo, "Max": hi, "Seed": s}, data_type='FLOAT'))
    P = T.out(T.new("GeometryNodeInputPosition"))
    low = T.m('LESS_THAN', T.sep(P)[2], T.add(sea, 0.9))
    foot = T.inv(T.ss(T.sep(P)[2], T.add(sea, 0.5), T.add(sea, 5.0)))                       # spray hangs at the foot of a fall
    wet = T.m('LESS_THAN', pval("steam"), 0.001)
    chance = T.add(T.mul(T.mul(T.clamp01(T.mul(A("fimp"), 0.10)), 0.35), wet),
                   T.add(T.mul(T.mul(foot, wet), 0.12), T.mul(low, pval("steam"))))
    sel = T.m('LESS_THAN', rnd(0.0, 1.0, 1301), chance)
    pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": trail, "Selection": sel}, domain='POINT'), "Selection")
    st = T.m('GREATER_THAN', pval("steam"), 0.001)
    pts = T.out(T.new("GeometryNodeDuplicateElements", {"Geometry": pts, "Amount": T.add(1.0, T.mul(st, 29.0))}, domain='POINT'), "Geometry")
    up = T.mul(st, T.mul(T.m('POWER', rnd(0.0, 1.0, 1302), 1.3), 24.0))                      # steam rises and drifts
    far = T.mixf(wet, T.add(1.5, T.mul(up, 0.22)), T.mul(T.m('POWER', rnd(0.0, 1.0, 1306), 1.5), 5.0))         # spray runs outward along the ground first
    off = T.xyz(T.add(T.mul(rnd(-1.0, 1.0, 1303), far), T.mul(up, 0.55)), T.add(T.mul(rnd(-1.0, 1.0, 1304), far), T.mul(up, 0.25)),
                T.add(up, T.mixf(wet, 0.6, T.mul(rnd(0.0, 1.0, 1307), 2.2))))
    pts = T.out(T.new("GeometryNodeSetPosition", {"Geometry": pts, "Offset": off}))
    size = T.mul(T.mul(rnd(0.7, 1.9, 1305), T.mixf(wet, 1.0, 1.25)), T.add(1.0, T.mul(st, T.mul(T.mx(T.sub(T.sep(P)[2], sea), 0.0), 0.11))))
    vol = T.new("GeometryNodePointsToVolume", {"Points": pts, "Radius": size, "Density": 1.0, "Voxel Size": 0.8})
    rm = next((x for x in vol.inputs if x.name == "Resolution Mode"), None)
    if rm is not None:
        rm.default_value = 'Size'
    elif hasattr(vol, "resolution_mode"):
        vol.resolution_mode = 'VOXEL_SIZE'
    return T.out(vol)


def splash(T, pval, trail, sea):
    """Drops thrown up where water lands hard: small streaks, more and higher the harder it lands."""
    A = lambda n, t='FLOAT': T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": n}, data_type=t), "Attribute")
    rnd = lambda lo, hi, s: T.out(T.new("FunctionNodeRandomValue", {"Min": lo, "Max": hi, "Seed": s}, data_type='FLOAT'))
    P = T.out(T.new("GeometryNodeInputPosition"))
    foot = T.mul(T.inv(T.ss(T.sep(P)[2], T.add(sea, 0.0), T.add(sea, 0.6))), T.ss(A("fspd"), 4.0, 9.0))
    n = T.m('FLOOR', T.add(T.mul(T.clamp01(T.add(T.mul(A("fimp"), 0.09), foot)), 24.0), rnd(0.0, 0.6, 1401)))
    n = T.mul(T.mul(n, 2.0), T.mul(pval("flow_air"), T.mul(T.m('GREATER_THAN', A("fspd"), 2.0), T.m('GREATER_THAN', A("fs"), 14.0))))
    dup = T.new("GeometryNodeDuplicateElements", {"Geometry": trail, "Amount": n}, domain='POINT')
    a = rnd(0.0, 6.2832, 1402)
    go = T.mul(T.m('POWER', rnd(0.0, 1.0, 1403), 1.6), 2.4)
    up = T.mul(rnd(0.0, 1.0, 1404), T.sub(2.6, T.mul(go, 0.8)))
    dirv = T.xyz(T.m('COSINE', a), T.m('SINE', a), 0.0)
    off = T.v('ADD', T.v('SCALE', dirv, scale=go), T.xyz(0.0, 0.0, T.mx(up, 0.0)))
    pts = T.out(T.new("GeometryNodeSetPosition", {"Geometry": T.out(dup, "Geometry"), "Offset": off}))
    drop = T.out(T.new("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 1}), "Mesh")
    rot = T.new("FunctionNodeAlignRotationToVector", {"Vector": T.v('ADD', off, T.xyz(0.0, 0.0, 0.3))}, axis='Z')
    sz = T.mul(T.m('POWER', rnd(0.3, 1.0, 1405), 2.0), 0.016)
    return T.out(T.new("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": drop, "Rotation": T.out(rot),
                       "Scale": T.xyz(sz, sz, T.mul(sz, rnd(1.5, 6.0, 1406)))}))
