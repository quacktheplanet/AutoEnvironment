# SPDX-License-Identifier: GPL-3.0-or-later
"""Geometry-level rock styles (macro + meso forms) for each geology preset.

Every style returns the same dict of fields so the preset dropdown can switch between them:
  rock   meso relief in [-1, ~0.3] (scaled by the preset's relief, metres)
  big    large forms in [-1, ~0.5] (scaled by the preset's big-form amplitude, metres)
  joint  0..1, 1 inside joints / bands (the shader darkens these)
  block  0..1 per-block random id (the shader tints by it)
  carve  0..1 how deeply a block was carved (fresh pale scars)
  extra  0..1 style-specific mask (basalt: entablature, chalk: flint, sandstone: set hardness, karst: pockets)
Fine detail at centimetre scale is NOT here: it lives in each preset's shader as Cycles micro-displacement,
built from the same noise functions so the two layers line up.
"""


def _wn(T, vec):
    n = T.new("ShaderNodeTexWhiteNoise", {"Vector": vec}, noise_dimensions='3D')
    r, g, b = T.sep(T.out(n, "Color"))
    return T.out(n, "Value"), r, g, b


def _band_dist(T, f, scale):
    """distance in metres to the nearest band boundary, given fract coordinate f and band size."""
    return T.mul(T.mn(f, T.sub(1.0, f)), scale)


def granite(T, P, feat, jdir, voxel):
    sp = feat
    n1 = T.xyz(T.m('SINE', jdir), T.m('COSINE', jdir), 0.0)
    j2 = T.add(jdir, 1.43)
    n2 = T.xyz(T.m('SINE', j2), T.m('COSINE', j2), 0.0)
    wob1 = T.mul(T.snoise(P, T.m('DIVIDE', 0.16, sp), 2.0, 0.5), 0.35)
    wob2 = T.mul(T.snoise(T.v('ADD', P, (37.0, 11.0, 5.0)), T.m('DIVIDE', 0.16, sp), 2.0, 0.5), 0.35)
    wob3 = T.mul(T.snoise(T.v('ADD', P, (5.0, 61.0, 19.0)), T.m('DIVIDE', 0.1, sp), 2.0, 0.5), 0.3)
    u1 = T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', P, n1), sp), wob1)
    u2 = T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', P, n2), T.mul(sp, 1.35)), wob2)
    _, _, pz = T.sep(P)
    u3 = T.add(T.m('DIVIDE', T.add(pz, T.mul(T.v('DOT_PRODUCT', P, n1), 0.18)), T.mul(sp, 2.4)), wob3)
    k1, k2, k3 = T.m('FLOOR', u1), T.m('FLOOR', u2), T.m('FLOOR', u3)
    f1, f2, f3 = T.m('FRACT', u1), T.m('FRACT', u2), T.m('FRACT', u3)
    cell_r, _, cg, cb = _wn(T, T.xyz(k1, k2, k3))
    carve = T.m('POWER', cell_r, 1.4)
    tilt = T.add(T.mul(T.sub(f1, 0.5), T.madd(cg, 2.0, -1.0)), T.mul(T.sub(f3, 0.5), T.madd(cb, 2.0, -1.0)))
    c2, _, _, _ = _wn(T, T.xyz(T.m('FLOOR', T.mul(u1, 2.7)), T.m('FLOOR', T.mul(u2, 2.4)),
                               T.m('FLOOR', T.mul(u3, 3.1))))
    carve2 = T.m('POWER', c2, 2.0)
    jmin = T.mn(T.mn(_band_dist(T, f1, sp), _band_dist(T, f2, T.mul(sp, 1.35))), _band_dist(T, f3, T.mul(sp, 2.4)))
    jw = T.mx(T.mul(voxel, 1.6), 0.3)
    joint = T.inv(T.ss(jmin, 0.0, jw))
    rock = T.sub(T.mul(tilt, 0.22), T.add(T.mul(carve, 0.85), T.mul(carve2, 0.1)))
    rock = T.mixf(joint, rock, -1.0)
    rock = T.add(rock, T.mul(T.snoise(P, 0.22, 5.0, 0.6), 0.06))
    # bays, spurs and geos on the same joint frame at 3x spacing
    K1 = T.m('FLOOR', T.m('DIVIDE', u1, 3.2))
    F1 = T.m('FRACT', T.m('DIVIDE', u1, 3.2))
    G1 = T.m('FRACT', T.m('DIVIDE', u2, 2.6))
    G3 = T.m('FRACT', T.m('DIVIDE', u3, 2.0))
    bigcarve, _, _, _ = _wn(T, T.xyz(K1, T.m('FLOOR', T.m('DIVIDE', u2, 2.6)), T.m('FLOOR', T.m('DIVIDE', u3, 2.0))))
    gsel = T.ss(_wn(T, T.xyz(K1, 3.7, 0.0))[0], 0.55, 0.7)
    gully = T.mul(T.inv(T.ss(_band_dist(T, F1, T.mul(sp, 3.2)), 0.4, 1.8)), gsel)
    bj = T.mn(T.mn(_band_dist(T, F1, T.mul(sp, 3.2)), _band_dist(T, G1, T.mul(sp, 3.5))), _band_dist(T, G3, T.mul(sp, 4.8)))
    bigcarve = T.mixf(T.inv(T.ss(bj, 0.0, T.mul(jw, 1.5))), bigcarve, 0.6)
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 20.0, 1.0 / 20.0, 1.0 / 60.0)), 1.0, 2.0, 0.5)
    big = T.sub(T.mul(butt, 0.3), T.add(T.mul(bigcarve, 0.7), T.mul(gully, 0.8)))
    return dict(rock=rock, big=big, joint=joint, block=cell_r, carve=carve, extra=gully, n1=n1)


def basalt(T, P, feat, jdir, voxel):
    """Columnar basalt: lava-flow units, each a regular colonnade below a chaotic entablature."""
    d = feat
    px, py, pz = T.sep(P)
    Hf = T.mul(d, 16.0)
    wz = T.add(pz, T.mul(T.snoise(P, 0.03, 2.0, 0.5), T.mul(Hf, 0.15)))
    fz = T.m('FRACT', T.m('DIVIDE', wz, Hf))
    unit = T.m('FLOOR', T.m('DIVIDE', wz, Hf))
    entab = T.ss(T.add(fz, T.mul(T.snoise(P, 0.15, 2.0, 0.5), 0.05)), 0.55, 0.62)
    # column groups: stepped pillars several columns wide
    gv = T.new("ShaderNodeTexVoronoi", {"Vector": T.xyz(T.m('DIVIDE', px, T.mul(d, 5.0)),
                                                        T.m('DIVIDE', py, T.mul(d, 5.0)), T.mul(unit, 1.7)),
                                        "Scale": 1.0, "Randomness": 0.8}, voronoi_dimensions='3D', feature='F1')
    g_r, _, _ = T.sep(T.out(gv, "Color"))
    # individual columns (coarse here; crisp in the shader)
    cvec = T.xyz(T.m('DIVIDE', px, d), T.m('DIVIDE', py, d), 0.0)
    cv = T.new("ShaderNodeTexVoronoi", {"Vector": cvec, "Scale": 1.0, "Randomness": 0.35},
               voronoi_dimensions='3D', feature='F1')
    c_r, _, _ = T.sep(T.out(cv, "Color"))
    ev = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('SCALE', P, scale=T.m('DIVIDE', 1.0, T.mul(d, 0.7))),
                                        "Scale": 1.0, "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    e_r, _, _ = T.sep(T.out(ev, "Color"))
    col = T.mixf(entab, c_r, e_r)
    rock = T.sub(T.mul(T.sub(col, 0.5), 0.45), T.mul(entab, 0.25))
    contact = T.mul(T.ss(fz, 0.5, 0.555), T.inv(T.ss(fz, 0.555, 0.6)))
    big = T.sub(T.mul(T.sub(g_r, 0.5), 1.0), T.mul(contact, 0.5))
    return dict(rock=rock, big=big, joint=T.mul(contact, 0.5), block=col, carve=T.mul(T.inv(g_r), 0.6),
                extra=entab)


def chalk(T, P, feat, jdir, voxel):
    """Chalk: smooth sheer walls, rain runnels, gentle bays, sparse vertical fissures, flint bands."""
    band = feat
    px, py, pz = T.sep(P)
    runnel = T.snoise(T.v('MULTIPLY', P, (1.0 / 2.5, 1.0 / 2.5, 1.0 / 25.0)), 1.0, 3.0, 0.5)
    bays = T.snoise(T.v('MULTIPLY', P, (1.0 / 30.0, 1.0 / 30.0, 1.0 / 80.0)), 1.0, 2.0, 0.5)
    fis_v = T.xyz(T.m('DIVIDE', px, 18.0), T.m('DIVIDE', py, 18.0), 0.3)
    fis_e = T.voronoi(fis_v, 1.0, feature='DISTANCE_TO_EDGE')
    fis_on = T.ss(T.out(T.new("ShaderNodeTexWhiteNoise", {"Vector": T.v('SCALE', fis_v, scale=0.5)},
                              noise_dimensions='3D'), "Value"), 0.65, 0.75)
    fissure = T.mul(T.inv(T.ss(fis_e, 0.0, 0.05)), fis_on)
    wz = T.add(pz, T.mul(T.snoise(P, 0.05, 2.0, 0.5), T.mul(band, 0.6)))
    wz = T.add(wz, T.mul(T.snoise(P, 0.012, 2.0, 0.5), T.mul(band, 2.0)))
    fz = T.m('FRACT', T.m('DIVIDE', wz, band))
    flint = T.inv(T.ss(_band_dist(T, fz, band), 0.0, T.mx(voxel, 0.12)))
    blk = T.noise(P, 0.08, 2.0, 0.5)
    rock = T.add(T.mul(runnel, 0.35), T.mul(flint, 0.02))
    rock = T.add(rock, T.mul(T.snoise(P, 0.3, 4.0, 0.55), 0.25))
    big = T.sub(T.mul(bays, 0.8), T.mul(fissure, 0.25))
    return dict(rock=rock, big=big, joint=T.mul(fissure, 0.6), block=blk, carve=T.ss(runnel, -0.2, 0.6),
                extra=flint)


def sandstone(T, P, feat, jdir, voxel):
    """Cross-bedded aeolian sandstone: dune sets of differing hardness, rounded alcoves, slot joints."""
    setH = feat
    px, py, pz = T.sep(P)
    wz = T.add(pz, T.mul(T.snoise(P, 0.02, 2.0, 0.5), T.mul(setH, 0.35)))
    k = T.m('FLOOR', T.m('DIVIDE', wz, setH))
    fz = T.m('FRACT', T.m('DIVIDE', wz, setH))
    hard, _, _, _ = _wn(T, T.xyz(k, 1.3, 7.1))
    boundary = T.inv(T.ss(_band_dist(T, fz, setH), 0.0, T.mx(T.mul(voxel, 1.6), 0.5)))
    av = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('SCALE', P, scale=1.0 / 14.0), "Scale": 1.0,
                                       "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    a_d = T.out(av, "Distance")
    a_r, _, _ = T.sep(T.out(av, "Color"))
    alcove = T.mul(T.inv(T.ss(a_d, 0.0, 0.55)), T.ss(a_r, 0.55, 0.7))
    sl_e = T.voronoi(T.xyz(T.m('DIVIDE', px, 22.0), T.m('DIVIDE', py, 22.0), 0.7), 1.0, feature='DISTANCE_TO_EDGE')
    slot = T.inv(T.ss(sl_e, 0.0, 0.05))
    rock = T.sub(T.mul(T.sub(hard, 0.5), 0.7), T.mul(boundary, 0.45))
    rock = T.add(rock, T.mul(T.snoise(P, 0.12, 3.0, 0.5), 0.15))
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 25.0, 1.0 / 25.0, 1.0 / 50.0)), 1.0, 2.0, 0.5)
    big = T.sub(T.mul(butt, 0.3), T.add(T.mul(alcove, 1.0), T.mul(slot, 0.7)))
    return dict(rock=rock, big=big, joint=boundary, block=hard, carve=alcove, extra=hard)


def karst(T, P, feat, jdir, voxel):
    """Tropical tower karst: vertical solution flutes, spongework pockets, jagged phytokarst."""
    fl = feat
    n = T.noise(T.v('MULTIPLY', P, T.xyz(T.m('DIVIDE', 1.0, fl), T.m('DIVIDE', 1.0, fl),
                                       T.m('DIVIDE', 1.0, T.mul(fl, 12.0)))), 1.0, 3.0, 0.5)
    ridged = T.inv(T.m('ABSOLUTE', T.madd(n, 2.0, -1.0)))
    pv = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('SCALE', P, scale=1.0 / 4.0), "Scale": 1.0,
                                       "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    p_r, _, _ = T.sep(T.out(pv, "Color"))
    pit = T.mul(T.inv(T.ss(T.out(pv, "Distance"), 0.0, 0.38)), T.ss(p_r, 0.55, 0.65))
    rock = T.sub(T.mul(T.sub(ridged, 0.6), 0.8), T.mul(pit, 0.9))
    rock = T.add(rock, T.mul(T.snoise(P, 0.35, 4.0, 0.65), 0.18))
    bigfl = T.noise(T.v('MULTIPLY', P, (1.0 / 8.0, 1.0 / 8.0, 1.0 / 90.0)), 1.0, 2.0, 0.5)
    bigr = T.inv(T.m('ABSOLUTE', T.madd(bigfl, 2.0, -1.0)))
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 15.0, 1.0 / 15.0, 1.0 / 40.0)), 1.0, 2.0, 0.5)
    big = T.add(T.mul(butt, 0.6), T.mul(T.sub(bigr, 0.6), 0.9))
    return dict(rock=rock, big=big, joint=T.inv(T.ss(ridged, 0.2, 0.5)), block=p_r, carve=pit, extra=pit)


def sheet(T, P, feat, jdir, voxel):
    """Massive granite: exfoliation shells peeling off in broad arcs, one sparse vertical joint set."""
    sp = feat
    n1 = T.xyz(T.m('SINE', jdir), T.m('COSINE', jdir), 0.0)
    # shell edges are level lines of a smooth noise: thin steps in long curved arcs, never a lattice
    q = T.mul(T.noise(T.v('MULTIPLY', P, (1.0, 1.0, 0.55)), T.m('DIVIDE', 0.28, sp), 2.0, 0.45), 7.0)
    k = T.m('FLOOR', q)
    f = T.sub(q, k)
    shell_r, _, _, _ = _wn(T, T.xyz(k, 2.1, 0.3))
    lip = T.ss(f, 0.0, 0.10)
    shell = T.add(T.mul(T.sub(shell_r, 0.5), 0.75), T.mul(T.sub(lip, 1.0), 0.35))
    u = T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', P, n1), T.mul(sp, 1.5)),
              T.mul(T.snoise(P, T.m('DIVIDE', 0.12, sp), 2.0, 0.5), 0.45))
    kv = T.m('FLOOR', u)
    fv = T.sub(u, kv)
    slab_r, on, _, _ = _wn(T, T.xyz(kv, 7.7, 1.0))
    crack = T.mul(T.inv(T.ss(_band_dist(T, fv, T.mul(sp, 1.5)), 0.0, T.mx(T.mul(voxel, 1.4), 0.25))), T.ss(on, 0.45, 0.55))
    rock = T.sub(T.add(T.mul(shell, 0.7), T.mul(T.snoise(P, 0.18, 3.0, 0.5), 0.12)), T.mul(crack, 0.55))
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 18.0, 1.0 / 18.0, 1.0 / 90.0)), 1.0, 2.0, 0.5)
    big = T.add(T.mul(butt, 0.45), T.sub(T.mul(T.sub(slab_r, 0.5), 0.7), T.mul(crack, 0.3)))
    return dict(rock=rock, big=big, joint=T.mul(crack, 0.7), block=shell_r, carve=T.mul(T.inv(shell_r), 0.5),
                extra=T.inv(lip), n1=n1)


def _beds(T, w, unit):
    """Layers of uneven thickness and hardness: (hardness 0..1, distance to the nearest contact in m)."""
    q = T.add(T.m('DIVIDE', w, unit), T.mul(T.snoise(T.xyz(0.0, 0.0, T.m('DIVIDE', w, T.mul(unit, 3.0))), 1.0, 1.0, 0.5), 0.8))
    k = T.m('FLOOR', q)
    f = T.sub(q, k)
    hard, _, _, _ = _wn(T, T.xyz(k, 3.3, 5.1))
    q2 = T.mul(q, 3.7)
    k2 = T.m('FLOOR', q2)
    thin, _, _, _ = _wn(T, T.xyz(k2, 9.2, 0.4))
    f2 = T.sub(q2, k2)
    return hard, thin, _band_dist(T, f, unit), _band_dist(T, f2, T.m('DIVIDE', unit, 3.7))


def bedded(T, P, feat, jdir, voxel):
    """Level sedimentary beds: hard layers stand out as ledges, soft ones are cut back; vertical joints."""
    px, py, pz = T.sep(P)
    w = T.add(pz, T.mul(T.snoise(P, 0.025, 2.0, 0.5), T.mul(feat, 0.35)))
    hard, thin, d1, d2 = _beds(T, w, feat)
    jw = T.mx(T.mul(voxel, 1.5), 0.3)
    contact = T.inv(T.ss(d1, 0.0, jw))
    jv = T.new("ShaderNodeTexVoronoi", {"Vector": T.xyz(T.m('DIVIDE', px, T.mul(feat, 1.7)), T.m('DIVIDE', py, T.mul(feat, 1.7)), 0.4),
                                        "Scale": 1.0, "Randomness": 0.9}, voronoi_dimensions='3D', feature='F1')
    b_r, _, _ = T.sep(T.out(jv, "Color"))
    rock = T.add(T.mul(T.sub(hard, 0.55), 0.95), T.mul(T.sub(thin, 0.5), 0.35))
    rock = T.sub(rock, T.add(T.mul(contact, 0.25), T.mul(b_r, 0.3)))
    rock = T.add(rock, T.mul(T.snoise(P, 0.3, 4.0, 0.6), 0.1))
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 14.0, 1.0 / 14.0, 1.0 / 70.0)), 1.0, 3.0, 0.55)
    big = T.sub(T.mul(butt, 0.6), T.mul(b_r, 0.25))
    return dict(rock=rock, big=big, joint=T.mul(contact, 0.6), block=b_r, carve=T.mul(T.inv(hard), 0.4), extra=w)


def folded(T, P, feat, jdir, voxel):
    """Slate and sandstone beds tilted and folded: hard beds run across the cliff as ribs and zigzags."""
    n1 = T.xyz(T.m('SINE', jdir), T.m('COSINE', jdir), 0.0)
    _, _, pz = T.sep(P)
    u = T.v('DOT_PRODUCT', P, n1)
    uw = T.add(u, T.mul(T.snoise(P, 0.02, 2.0, 0.5), 12.0))
    ph = T.add(T.m('DIVIDE', T.add(uw, T.mul(pz, 0.45)), 34.0), T.mul(T.snoise(P, 0.012, 1.0, 0.5), 0.5))
    tri = T.m('PINGPONG', ph, 0.5)                               # chevron limbs, rounded at the hinges
    hinge = T.mul(T.m('COSINE', T.mul(ph, 6.28318)), -0.25)
    fold = T.mul(T.add(T.mul(tri, 0.6), T.mul(T.add(hinge, 0.25), 0.4)), 38.0)
    w = T.add(T.add(T.mul(pz, 0.8), T.mul(u, 0.35)), fold)
    w = T.add(w, T.mul(T.snoise(P, 0.09, 2.0, 0.5), T.mul(feat, 0.4)))
    hard, thin, d1, d2 = _beds(T, w, feat)
    contact = T.inv(T.ss(d1, 0.0, T.mx(T.mul(voxel, 1.4), 0.25)))
    rock = T.add(T.mul(T.sub(hard, 0.6), 1.0), T.mul(T.sub(thin, 0.5), 0.4))
    rock = T.add(T.sub(rock, T.mul(contact, 0.25)), T.mul(T.snoise(P, 0.35, 4.0, 0.6), 0.12))
    butt = T.snoise(T.v('MULTIPLY', P, (1.0 / 16.0, 1.0 / 16.0, 1.0 / 45.0)), 1.0, 3.0, 0.55)
    big = T.add(T.mul(butt, 0.6), T.mul(T.sub(hard, 0.5), 0.4))
    return dict(rock=rock, big=big, joint=T.mul(contact, 0.6), block=thin, carve=T.mul(T.inv(hard), 0.4), extra=w)


def lava(T, P, feat, jdir, voxel):
    """Young lava: overlapping toes and lobes, ropy skin, clinker rubble, open cooling cracks."""
    wp = T.v('ADD', P, T.v('SCALE', T.v('SUBTRACT', T.noise(P, 0.12, 2.0, 0.5, out="Color"), (0.5, 0.5, 0.5)), scale=5.0))
    lv = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('SCALE', T.v('MULTIPLY', wp, (1.0, 1.0, 2.2)), scale=T.m('DIVIDE', 1.0, feat)),
                                        "Scale": 1.0, "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    l_d, l_r = T.out(lv, "Distance"), T.sep(T.out(lv, "Color"))[0]
    lobe = T.sub(1.0, T.mul(T.mul(l_d, l_d), 1.6))
    clink = T.mul(T.snoise(P, 0.7, 4.0, 0.7), T.ss(T.noise(P, 0.03, 2.0, 0.5), 0.45, 0.6))
    ce = T.voronoi(T.v('SCALE', wp, scale=1.0 / 9.0), 1.0, feature='DISTANCE_TO_EDGE')
    crack = T.inv(T.ss(ce, 0.0, 0.035))
    rock = T.sub(T.add(T.mul(T.sub(lobe, 0.6), 0.8), T.mul(clink, 0.45)), T.mul(crack, 0.5))
    big = T.sub(T.mul(T.snoise(T.v('MULTIPLY', P, (1.0 / 13.0, 1.0 / 13.0, 1.0 / 9.0)), 1.0, 3.0, 0.6), 0.7), T.mul(crack, 0.2))
    return dict(rock=rock, big=big, joint=T.mul(crack, 0.8), block=l_r, carve=T.mul(T.inv(l_r), 0.3), extra=clink)


def blocky(T, P, feat, jdir, voxel):
    """Sea-cliff granite: the sheeted pattern, broken into tall flat-faced blocks along one joint set. Each slab
    breaks at its own heights, so the breaks never line up into a lattice."""
    r = sheet(T, P, feat, jdir, voxel)
    sp = T.mul(feat, 1.15)
    n1 = r["n1"]
    tx, ty, _ = T.sep(n1)
    _, _, pz = T.sep(P)
    wob = lambda s, a: T.mul(T.snoise(T.v('ADD', P, (s, s * 1.7, 0.0)), 0.05, 2.0, 0.5), a)
    u = T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', P, n1), sp), wob(3.0, 0.5))
    ku = T.m('FLOOR', u)
    v = T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', P, T.xyz(T.mul(ty, -1.0), tx, 0.0)), T.mul(sp, 1.4)), T.mul(ku, 0.37))
    v = T.add(v, wob(11.0, 0.5))
    kv = T.m('FLOOR', v)
    h_r, h_p, _, _ = _wn(T, T.xyz(ku, kv, 8.0))
    w = T.add(T.m('DIVIDE', pz, T.mul(sp, 2.3)), T.mul(h_p, 5.0))
    kw = T.m('FLOOR', w)
    b_r, _, bg, bb = _wn(T, T.xyz(ku, kv, kw))
    # flat but slightly tilted faces
    tilt = T.add(T.mul(T.sub(T.sub(u, ku), 0.5), T.madd(bg, 2.0, -1.0)), T.mul(T.sub(T.sub(w, kw), 0.5), T.madd(bb, 2.0, -1.0)))
    d = T.mn(T.mn(_band_dist(T, T.sub(u, ku), sp), _band_dist(T, T.sub(v, kv), T.mul(sp, 1.4))),
             _band_dist(T, T.sub(w, kw), T.mul(sp, 2.3)))
    jt = T.inv(T.ss(d, 0.0, T.mx(T.mul(voxel, 1.3), 0.3)))
    big = T.sub(T.add(T.mul(T.sub(b_r, 0.65), 0.95), T.mul(tilt, 0.35)), T.mul(jt, 0.3))
    return dict(r, rock=T.mul(r["rock"], 0.45), big=big, joint=T.mul(jt, 0.7), block=b_r, carve=T.mul(T.inv(b_r), 0.5))


STYLES = [granite, basalt, chalk, sandstone, karst, sheet, bedded, folded, lava, blocky]
