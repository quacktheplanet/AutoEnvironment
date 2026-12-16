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
    rock = T.add(T.mul(runnel, 0.35), T.mul(flint, 0.12))
    rock = T.add(rock, T.mul(T.snoise(P, 0.3, 4.0, 0.55), 0.12))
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


STYLES = [granite, basalt, chalk, sandstone, karst]
