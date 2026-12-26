# SPDX-License-Identifier: GPL-3.0-or-later
"""Landform operators that work on the height grid, before the solid is rebuilt (stage 1b of ae_geonodes).

Each one takes fields on the grid and returns a new height (metres above sea). A preset turns an operator on
with its constants in GEO.GN_DEFAULTS; at the defaults every operator is off.
  gullies   valleys that run down the slope and branch (Na Pali, badlands, canyons, fjords, arctic mountains)
  strata    a cliff-and-slope staircase of layers with different thickness (Grand Canyon, Svalbard)
  spires    towers, cones or pinnacles, one per cell (Torres del Paine, Cappadocia, Bryce)
  fins      parallel walls with gaps between them (Arches)
  reef      a ring reef with a lagoon and sand islets around the land (Bora Bora)
Solids added to or cut from the volume: cap_stones (union) and fin_arches (difference).
"""
from ae_nodes import subgroup


def _hash2(T, a, b, salt):
    n = T.new("ShaderNodeTexWhiteNoise", {"Vector": T.xyz(a, b, salt)}, noise_dimensions='3D')
    r, g, bl = T.sep(T.out(n, "Color"))
    return r, g, bl


def _stripes_nodes(T, px, py, dx, dy):
    """Stripes that run perpendicular to the unit vector (dx, dy), blended from one jittered pivot per cell, so
    they follow a changing direction without shearing. Returns average cosine and sine of the phase."""
    ix, iy = T.m('FLOOR', px), T.m('FLOOR', py)
    fx, fy = T.sub(px, ix), T.sub(py, iy)
    cs, sn, wt = None, None, None
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            r, g, _ = _hash2(T, T.add(ix, float(i)), T.add(iy, float(j)), 4.7)
            qx = T.sub(T.sub(fx, float(i)), T.mul(r, 0.5))
            qy = T.sub(T.sub(fy, float(j)), T.mul(g, 0.5))
            d = T.madd(qx, qx, T.mul(qy, qy))
            w = T.mx(T.sub(1.0, d), 0.0)
            w = T.mul(w, w)
            ph = T.mul(T.madd(qx, dx, T.mul(qy, dy)), 6.28318)
            c, s = T.mul(T.m('COSINE', ph), w), T.mul(T.m('SINE', ph), w)
            cs = c if cs is None else T.add(cs, c)
            sn = s if sn is None else T.add(sn, s)
            wt = w if wt is None else T.add(wt, w)
    wt = T.mx(wt, 0.001)
    return dict(Cos=T.m('DIVIDE', cs, wt), Sin=T.m('DIVIDE', sn, wt))


def _stripes(T, px, py, dx, dy):
    r = subgroup(T, "AE_Stripes", [("X", 'FLOAT', px), ("Y", 'FLOAT', py), ("DX", 'FLOAT', dx), ("DY", 'FLOAT', dy)],
                 [("Cos", 'FLOAT'), ("Sin", 'FLOAT')], _stripes_nodes)
    return r["Cos"], r["Sin"]


def gullies(T, gx, gy, nx, ny, size, ushape, fine):
    """0 on the ridge, 1 in the valley floor. (nx, ny) is the downslope direction, any length."""
    ln = T.mx(T.m('SQRT', T.madd(nx, nx, T.mul(ny, ny))), 1e-5)
    ax, ay = T.m('DIVIDE', nx, ln), T.m('DIVIDE', ny, ln)
    wx = T.mul(T.snoise(T.xyz(gx, gy, 2.2), 1.0 / 45.0, 2.0, 0.5), 0.35)
    wy = T.mul(T.snoise(T.xyz(gx, gy, 8.8), 1.0 / 45.0, 2.0, 0.5), 0.35)
    total, amp_sum = None, 1.0
    for k, (f, amp) in enumerate(((1.0, 1.0), (2.3, 0.42), (5.1, 0.17))):
        px = T.add(T.m('DIVIDE', T.mul(gx, f), size), T.add(wx, 13.1 * k))
        py = T.add(T.m('DIVIDE', T.mul(gy, f), size), T.add(wy, 7.7 * k))
        # stripes vary across the slope: the phase axis is the contour direction (-ay, ax)
        c, s = _stripes(T, px, py, T.mul(ay, -1.0), ax)
        t = T.m('DIVIDE', T.m('ARCCOSINE', T.mx(T.mn(c, 1.0), -1.0)), 3.14159)
        if total is None:
            total = first = t
        else:
            a = T.mul(fine, amp)
            total, amp_sum = T.madd(t, a, total), T.add(amp_sum, a)
        # the next octave runs down the flanks of this one: side gullies branch into the main valley
        bx = T.add(ax, T.mul(T.mul(ay, -1.0), T.mul(s, 1.3)))
        by = T.add(ay, T.mul(ax, T.mul(s, 1.3)))
        bl = T.mx(T.m('SQRT', T.madd(bx, bx, T.mul(by, by))), 1e-5)
        ax, ay = T.m('DIVIDE', bx, bl), T.m('DIVIDE', by, bl)
    v = T.m('DIVIDE', total, amp_sum)
    u = T.ss(v, 0.12, 0.62)                  # glacial: broad flat floor, steep sides, sharp crest
    return T.mixf(ushape, v, u), first       # `first` = the main valleys alone, 1 on their centre line


def strata(T, rel, gx, gy, unit, cliff):
    """Cliff-and-slope staircase. `cliff` = share of each layer's height that stands as a cliff."""
    q = T.add(T.m('DIVIDE', rel, unit), T.mul(T.snoise(T.xyz(gx, gy, 1.9), 1.0 / 60.0, 2.0, 0.5), 0.12))
    q = T.add(q, T.mul(T.snoise(T.xyz(0.0, 0.0, T.mul(q, 0.55)), 1.0, 1.0, 0.5), 0.55))       # uneven thickness
    k = T.m('FLOOR', q)
    f = T.sub(q, k)
    r, g, _ = _hash2(T, k, 5.5, 1.1)
    c = T.clamp01(T.mul(cliff, T.mixf(r, 0.6, 1.25)))
    c = T.mn(c, 0.92)
    s = T.mixf(g, 0.1, 0.24)
    lo = T.mul(T.mr(f, 0.0, s, 0.0, 1.0), c)
    hi = T.mul(T.mr(f, s, 1.0, 0.0, 1.0), T.sub(1.0, c))
    return T.mul(T.add(k, T.add(lo, hi)), unit)


def spire_cells(T, gx, gy, size):
    wx = T.mul(T.snoise(T.xyz(gx, gy, 6.1), 1.0 / 24.0, 2.0, 0.5), 0.22)
    wy = T.mul(T.snoise(T.xyz(gx, gy, 3.3), 1.0 / 24.0, 2.0, 0.5), 0.22)
    p = T.xyz(T.add(T.m('DIVIDE', gx, size), wx), T.add(T.m('DIVIDE', gy, size), wy), 0.0)

    def vor(feature, out):
        n = T.new("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 1.0, "Randomness": 0.85},
                  voronoi_dimensions='2D', feature=feature)
        return T.out(n, out)
    de = vor('DISTANCE_TO_EDGE', "Distance")
    r, g, _ = T.sep(vor('F1', "Color"))
    return de, vor('F1', "Distance"), r, g


def spires(T, rel, de, rnd, base, gap, edge, power, vary, flat):
    """One tower per cell: `edge` = width over which it rises (cells), `power` < 1 bulges, > 1 makes needles."""
    prof = T.m('POWER', T.clamp01(T.m('DIVIDE', T.sub(de, gap), T.mx(edge, 0.01))), power)
    prof = T.mn(T.mul(prof, T.add(1.0, flat)), 1.0)         # blunt tops: a seat for a cap stone
    top = T.mixf(rnd, T.sub(1.0, vary), T.add(1.0, T.mul(vary, 0.4)))
    return T.mul(rel, T.add(base, T.mul(T.mul(T.sub(1.0, base), prof), top)))


def fin_coords(T, gx, gy, jdir, size):
    """(fin number, position across the fin 0..1, metres along the fin)."""
    c, s = T.m('COSINE', jdir), T.m('SINE', jdir)
    u = T.add(T.mul(gx, c), T.mul(gy, s))
    w = T.sub(T.mul(gy, c), T.mul(gx, s))
    q = T.add(T.m('DIVIDE', u, size), T.mul(T.snoise(T.xyz(gx, gy, 4.4), 1.0 / 60.0, 2.0, 0.5), 0.3))
    k = T.m('FLOOR', q)
    return k, T.sub(q, k), w


def fins(T, rel, k, f, w, size, gap, base):
    d = T.mul(T.mn(f, T.sub(1.0, f)), size)
    prof = T.ss(d, T.mul(gap, 0.5), T.add(T.mul(gap, 0.5), 1.6))
    r, _, _ = _hash2(T, k, 2.0, 9.0)
    n = T.noise(T.xyz(T.mul(k, 7.31), T.m('DIVIDE', w, 26.0), 0.5), 1.0, 2.0, 0.5)
    brk = T.ss(n, 0.36, 0.42)                               # walls break into separate lengths
    crest = T.add(0.82, T.mul(T.noise(T.xyz(T.mul(k, 3.7), T.m('DIVIDE', w, 14.0), 2.5), 1.0, 2.0, 0.5), 0.3))
    h = T.mul(T.mul(prof, brk), T.mul(T.mixf(r, 0.72, 1.12), crest))
    return T.mul(rel, T.add(base, T.mul(T.sub(1.0, base), h)))


def reef(T, h, dist, gx, gy, width):
    """Ring reef: sandy lagoon next to the land, a crest at the surface at `width`, sand islets on parts of it,
    then a steep drop to the original seabed."""
    d = T.add(dist, T.mul(T.snoise(T.xyz(gx, gy, 0.7), 1.0 / 50.0, 2.0, 0.5), T.mul(width, 0.22)))
    lagoon = T.mul(T.ss(d, 1.0, 12.0), -2.6)
    heads = T.mul(T.ss(T.noise(T.xyz(gx, gy, 5.0), 1.0 / 7.0, 2.0, 0.5), 0.62, 0.72), 1.7)       # coral heads
    lagoon = T.add(lagoon, T.mul(heads, T.ss(d, 9.0, 16.0)))
    islet = T.ss(T.noise(T.xyz(gx, gy, 11.0), 1.0 / 34.0, 2.0, 0.5), 0.5, 0.6)
    crest = T.mixf(islet, -0.35, 2.4)
    rim = T.mul(T.ss(d, T.mul(width, 0.72), T.mul(width, 0.92)), T.inv(T.ss(d, T.mul(width, 1.04), T.mul(width, 1.22))))
    inside = T.mixf(rim, lagoon, crest)
    out = T.ss(d, T.mul(width, 1.1), T.mul(width, 1.4))
    return T.mixf(out, inside, T.mn(h, -9.0))
