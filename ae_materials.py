# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural materials for AutoEnvironment (Cycles/EEVEE), with close-up detail from textures/."""
import json
import os

import bpy
from ae_nodes import NT, lay_out

V = bpy.app.version


def _new_mat(name):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    if V < (5, 0):
        m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, NT(nt)


def _new_group(name, inputs, outputs):
    old = bpy.data.node_groups.get(name)
    if old:
        bpy.data.node_groups.remove(old)
    g = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    for n, t, d in inputs:
        s = g.interface.new_socket(n, in_out='INPUT', socket_type=t)
        if d is not None:
            s.default_value = d
    for n, t in outputs:
        g.interface.new_socket(n, in_out='OUTPUT', socket_type=t)
    T = NT(g)
    return g, T, T.new("NodeGroupInput"), T.new("NodeGroupOutput")


def _rgb(T, c):
    n = T.new("ShaderNodeRGB")
    n.outputs[0].default_value = (c[0], c[1], c[2], 1.0)
    return n.outputs[0]


def _layout(nt):
    lay_out(nt)


# ------------------------------------------------------------------------------------------
# shared groups
# ------------------------------------------------------------------------------------------
HAZE_COLOR = (0.62, 0.72, 0.86)
HAZE_DIST = 3200.0


def scale_group():
    """One shared number: world size / landscape size. AutoEnvironment works in real metres in the object's
    own space; when the object is scaled (a 250 m island shown 2 m wide) everything measured in world units
    (haze distance, water depth, view distance) is divided by it."""
    g, T, gi, go = _new_group("AE_Scale", [], [("Inverse", 'NodeSocketFloat')])
    v = T.new("ShaderNodeValue", label="World size / landscape size")
    v.name = "AE_ObjectScale"
    v.outputs[0].default_value = 1.0
    T.L.new(T.m('DIVIDE', 1.0, T.mx(T.out(v), 1e-6)), go.inputs[0])
    _layout(g)
    return g


def _inv_scale(T):
    n = T.new("ShaderNodeGroup")
    n.node_tree = bpy.data.node_groups["AE_Scale"]
    return n.outputs[0]


def haze_group():
    """Aerial perspective: blends camera/reflection rays toward a sky colour with distance."""
    g, T, gi, go = _new_group("AE_Haze", [("Shader", 'NodeSocketShader', None)], [("Shader", 'NodeSocketShader')])
    lp = T.new("ShaderNodeLightPath")
    # haze takes the colour of the sky behind the object (near the horizon in the view direction)
    geo = T.new("ShaderNodeNewGeometry")
    vd = T.v('SCALE', T.out(geo, "Incoming"), scale=-1.0)
    vx, vy, vz = T.sep(vd)
    vdir = T.v('NORMALIZE', T.xyz(vx, vy, T.mx(vz, 0.035)))
    sky = T.new("ShaderNodeTexSky", label="AE_HazeSky")
    sky.name = "AE_HazeSky"
    sky.sky_type = 'NISHITA' if bpy.app.version < (5, 0) else 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    T.inp(sky, "Vector", vdir)
    skys = T.new("ShaderNodeValue", label="Sky Strength")
    skys.name = "AE_HazeSkyStrength"
    skys.outputs[0].default_value = 0.035
    col = T.v('SCALE', T.out(sky, "Color"), scale=T.mul(T.out(skys), 0.75))
    dist = T.new("ShaderNodeValue", label="Haze Distance (m)")
    dist.outputs[0].default_value = HAZE_DIST
    strength = T.new("ShaderNodeValue", label="Haze Brightness")
    strength.outputs[0].default_value = 1.0
    k = T.m('DIVIDE', T.mul(T.out(lp, "Ray Length"), _inv_scale(T)), T.out(dist))
    fog = T.inv(T.m('EXPONENT', T.m('MULTIPLY', k, -1.0)))
    gate = T.m('ADD', T.out(lp, "Is Camera Ray"), T.out(lp, "Is Glossy Ray"), clamp=True)
    fac = T.m('MULTIPLY', fog, gate)
    em = T.new("ShaderNodeEmission", {"Color": col, "Strength": T.out(strength)})
    mix = T.new("ShaderNodeMixShader", {0: fac, 1: T.out(gi, "Shader"), 2: T.out(em)})
    T.L.new(mix.outputs[0], go.inputs[0])
    _layout(g)
    return g


def _hazed(T, shader_socket, out_node_kwargs=None):
    hz = T.new("ShaderNodeGroup")
    hz.node_tree = bpy.data.node_groups["AE_Haze"]
    T.L.new(shader_socket, hz.inputs[0])
    out = T.new("ShaderNodeOutputMaterial")
    T.L.new(hz.outputs[0], out.inputs["Surface"])
    return out


def rock_group():
    """Granite / sandstone rock surface. In: Vector, Convex, Up. Out: Color, Roughness, Height."""
    g, T, gi, go = _new_group("AE_RockSurface",
                              [("Vector", 'NodeSocketVector', None), ("Convex", 'NodeSocketFloat', 0.0),
                               ("Up", 'NodeSocketFloat', 0.0), ("Darken", 'NodeSocketFloat', 0.0),
                               ("Joint", 'NodeSocketFloat', 0.0), ("Block", 'NodeSocketFloat', 0.5)],
                              [("Color", 'NodeSocketColor'), ("Roughness", 'NodeSocketFloat'),
                               ("Height", 'NodeSocketFloat')])
    p = T.out(gi, "Vector")
    cvx = T.out(gi, "Convex")
    up = T.out(gi, "Up")
    light, mid, dark = (0.23, 0.215, 0.195), (0.13, 0.122, 0.112), (0.055, 0.051, 0.047)
    warm = (0.36, 0.27, 0.19)
    n_big = T.noise(p, 0.045, 3.0, 0.5)
    n_mid = T.noise(p, 0.35, 5.0, 0.6)
    c = T.mixc(T.ss(n_big, 0.35, 0.68), _rgb(T, mid), _rgb(T, light))
    c = T.mixc(T.mul(T.ss(n_mid, 0.55, 0.8), 0.6), c, _rgb(T, dark))
    # strata colour banding (warped horizontal layers)
    wave = T.new("ShaderNodeTexWave", {"Vector": p, "Scale": 0.12, "Distortion": 6.0, "Detail": 3.0,
                                       "Detail Scale": 1.5}, wave_type='BANDS', bands_direction='Z',
                 wave_profile='SIN')
    bands = T.ss(T.out(wave, "Fac"), 0.45, 0.9)
    c = T.mixc(T.mul(bands, 0.06), c, _rgb(T, warm))
    # per-block tint (block id from the geometry) and dark, soil-stained joints between blocks
    blk = T.out(gi, "Block")
    c = T.mixc(T.mul(T.ss(blk, 0.0, 0.5), 0.3), T.mixc(0.4, c, _rgb(T, (0.36, 0.29, 0.21))), c)
    c = T.mixc(T.mul(T.ss(blk, 0.6, 1.0), 0.4), c, T.mixc(0.45, c, _rgb(T, (0.02, 0.02, 0.022))))
    jnt = T.out(gi, "Joint")
    c = T.mixc(T.mul(T.ss(jnt, 0.25, 0.85), 0.75), c, _rgb(T, (0.03, 0.027, 0.022)))
    # sparse hairline fractures, warped and masked so they never form a regular net
    wv = T.v('ADD', p, T.v('SCALE', T.noise(p, 0.6, 2.0, 0.5, out="Color"), scale=0.8))
    crack_e = T.voronoi(wv, 0.9, feature='DISTANCE_TO_EDGE')
    crack = T.mul(T.inv(T.ss(crack_e, 0.0, 0.02)), T.ss(T.noise(p, 0.25, 2.0), 0.55, 0.7))
    fine_crack = crack
    c = T.mixc(T.mul(crack, 0.5), c, _rgb(T, (0.03, 0.028, 0.026)))
    # grain speckle
    grain = T.noise(p, 9.0, 2.0, 0.6)
    c = T.mixc(T.mul(T.ss(grain, 0.55, 0.75), 0.35), c, _rgb(T, (0.5, 0.49, 0.47)))
    # lichen on upward faces, worn bright edges on convex lips
    lich = T.noise(p, 0.9, 4.0, 0.65)
    lich_m = T.mul(T.ss(lich, 0.56, 0.66), T.ss(up, 0.2, 0.8))
    c = T.mixc(T.mul(lich_m, 0.5), c, _rgb(T, (0.34, 0.36, 0.28)))
    och = T.mul(T.ss(T.noise(p, 2.5, 3.0, 0.6), 0.66, 0.72), T.ss(up, 0.0, 0.6))
    c = T.mixc(T.mul(och, 0.55), c, _rgb(T, (0.32, 0.17, 0.05)))
    c = T.mixc(T.mul(T.ss(cvx, 0.15, 0.7), 0.25), c, _rgb(T, (0.42, 0.41, 0.39)))
    c = T.mixc(T.mul(T.ss(cvx, -0.1, -0.6), 0.5), c, _rgb(T, (0.05, 0.045, 0.04)))
    streak = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.06)), 0.7, 3.0, 0.6)
    c = T.mixc(T.mul(T.ss(streak, 0.52, 0.72), 0.55), c, T.mixc(0.55, c, _rgb(T, (0.02, 0.018, 0.015))))
    c = T.mixc(T.out(gi, "Darken"), c, T.mixc(0.65, c, _rgb(T, (0.0, 0.0, 0.0))))
    rough = T.add(0.68, T.mul(T.noise(p, 0.8, 2.0), 0.18))
    rough = T.sub(rough, T.mul(lich_m, -0.08))
    # height: blocky facets + grain - cracks
    cells = T.voronoi(p, 0.55, feature='F1', out="Distance")
    hgt = T.add(T.mul(T.inv(cells), 0.35), T.mul(n_mid, 0.35))
    hgt = T.add(hgt, T.mul(grain, 0.12))
    hgt = T.sub(hgt, T.add(T.mul(crack, 0.35), T.mul(fine_crack, 0.12)))
    T.L.new(c, go.inputs["Color"])
    T.L.new(rough, go.inputs["Roughness"])
    T.L.new(hgt, go.inputs["Height"])
    _layout(g)
    return g


def _rock_node(T, vec, convex=0.0, up=0.0, darken=0.0, joint=0.0, block=0.5):
    n = T.new("ShaderNodeGroup")
    n.node_tree = bpy.data.node_groups["AE_RockSurface"]
    T.inp(n, "Joint", joint)
    T.inp(n, "Block", block)
    T.inp(n, "Vector", vec)
    T.inp(n, "Convex", convex)
    T.inp(n, "Up", up)
    T.inp(n, "Darken", darken)
    return T.out(n, "Color"), T.out(n, "Roughness"), T.out(n, "Height")


# ------------------------------------------------------------------------------------------
# terrain
# ------------------------------------------------------------------------------------------
def terrain_material():
    m, T = _new_mat("AE_Terrain")
    tc = T.new("ShaderNodeTexCoord")
    p = T.out(tc, "Object")
    geo = T.new("ShaderNodeNewGeometry")
    _, _, nz = T.sep(T.out(geo, "Normal"))

    def A(name):
        return T.out(T.new("ShaderNodeAttribute", attribute_name=name, attribute_type='GEOMETRY'), "Fac")

    cliff, scree, talus = A("ae_cliff"), A("ae_scree"), A("ae_talus")
    beach, wet, under = A("ae_beach"), A("ae_wet"), A("ae_under")
    snow, snow_alt, alpine = A("ae_snow"), A("ae_snow_alt"), A("ae_alpine")
    forest, cave, convex, hgt = A("ae_forest"), A("ae_cave"), A("ae_convex"), A("ae_height")
    splash, lichen, shingle, slab, carve = A("ae_splash"), A("ae_lichen"), A("ae_shingle"), A("ae_slab"), A("ae_carve")

    def hb(mask, height, contrast=0.5, soft=0.12):
        """Height-blend: layers interlock along their texture instead of cross-fading."""
        x = T.add(mask, T.mul(T.sub(height, 0.5), contrast))
        return T.ss(x, 0.5 - soft, 0.5 + soft)

    # --- grass meadow
    g1 = T.noise(p, 0.07, 3.0, 0.55)
    g2 = T.noise(p, 0.025, 2.0, 0.5)
    g3 = T.noise(p, 1.8, 3.0, 0.6)
    grass = T.mixc(T.ss(g1, 0.35, 0.7), _rgb(T, (0.05, 0.092, 0.025)), _rgb(T, (0.11, 0.13, 0.045)))
    grass = T.mixc(T.mul(T.ss(T.noise(p, 0.04, 2.0), 0.5, 0.7), 0.6), grass, _rgb(T, (0.16, 0.15, 0.07)))
    grass = T.mixc(T.mul(T.ss(g2, 0.55, 0.72), 0.75), grass, _rgb(T, (0.17, 0.145, 0.065)))
    grass = T.mixc(T.mul(T.ss(convex, -0.1, -0.6), 0.5), grass, _rgb(T, (0.022, 0.05, 0.012)))
    grass = T.mixc(T.mul(g3, 0.35), grass, _rgb(T, (0.02, 0.03, 0.01)))
    grass_h = T.mul(g3, 0.6)
    # --- forest floor (needles, moss)
    ff = T.mixc(T.ss(T.noise(p, 0.3, 3.0), 0.45, 0.65), _rgb(T, (0.05, 0.036, 0.02)),
                _rgb(T, (0.03, 0.05, 0.014)))
    # --- alpine meadow (dry grass and rock speckle)
    al = T.mixc(T.ss(T.noise(p, 0.12, 3.0), 0.4, 0.7), _rgb(T, (0.16, 0.135, 0.07)), _rgb(T, (0.10, 0.10, 0.05)))
    al = T.mixc(T.mul(T.ss(T.noise(p, 1.2, 3.0), 0.62, 0.7), 0.8), al, _rgb(T, (0.2, 0.19, 0.175)))
    # --- scree / gravel
    vor = T.new("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 3.2, "Randomness": 1.0},
                voronoi_dimensions='3D', feature='F1')
    pebble_h = T.inv(T.m('POWER', T.out(vor, "Distance"), 0.7))
    vcol = T.out(vor, "Color")
    _, _, vr = T.sep(vcol)
    scr = T.mixc(vr, _rgb(T, (0.10, 0.092, 0.08)), _rgb(T, (0.24, 0.225, 0.2)))
    scr = T.mixc(T.mul(T.ss(pebble_h, 0.0, 0.35), 0.8), _rgb(T, (0.06, 0.05, 0.04)), scr)
    # --- rock
    rock_c, rock_r, rock_h = _rock_node(T, p, convex, nz, T.mul(cave, 0.7), A("ae_joint"), A("ae_block"))
    # --- sand + seabed
    s_n = T.noise(p, 0.15, 3.0, 0.5)
    sand = T.mixc(T.ss(s_n, 0.3, 0.7), _rgb(T, (0.30, 0.255, 0.18)), _rgb(T, (0.40, 0.35, 0.26)))
    ripple = T.new("ShaderNodeTexWave", {"Vector": p, "Scale": 1.1, "Distortion": 4.0, "Detail": 2.0},
                   wave_type='BANDS', bands_direction='X', wave_profile='SAW')
    sand_h = T.add(T.mul(T.out(ripple, "Fac"), 0.25), T.mul(T.noise(p, 6.0, 2.0), 0.3))
    sea_c = T.mixc(T.ss(T.noise(p, 0.08, 3.0), 0.4, 0.7), T.mixc(0.6, sand, _rgb(T, (0.12, 0.11, 0.09))),
                   _rgb(T, (0.09, 0.09, 0.07)))
    # --- snow
    snow_c = T.mixc(T.noise(p, 0.3, 2.0), _rgb(T, (0.8, 0.81, 0.82)), _rgb(T, (0.87, 0.875, 0.88)))
    snow_h = T.noise(p, 0.5, 3.0, 0.5)

    # --- layer stack
    c = T.mixc(T.mul(forest, 0.9), grass, ff)
    c = T.mixc(alpine, c, al)
    rough = T.mixf(alpine, 0.88, 0.85)
    h = grass_h
    w_scree = hb(T.clamp01(T.add(T.add(scree, T.mul(talus, 0.9)), shingle)), pebble_h)
    c = T.mixc(w_scree, c, scr)
    rough = T.mixf(w_scree, rough, 0.8)
    h = T.mixf(w_scree, h, pebble_h)
    w_rock = hb(T.mx(cliff, slab), rock_h, 0.6, 0.1)
    rock_c = T.mixc(T.mul(T.ss(carve, 0.55, 0.9), 0.5), rock_c, T.mixc(0.25, rock_c, _rgb(T, (1, 1, 1))))
    bl = T.mul(splash, T.ss(T.noise(p, 0.5, 3.0), 0.25, 0.4))
    rock_c = T.mixc(T.mul(bl, 0.88), rock_c, _rgb(T, (0.032, 0.032, 0.03)))
    orange = T.mul(lichen, T.ss(T.noise(p, 0.7, 4.0, 0.65), 0.58, 0.66))
    rock_c = T.mixc(T.mul(orange, 0.75), rock_c, _rgb(T, (0.42, 0.19, 0.04)))
    c = T.mixc(w_rock, c, rock_c)
    rough = T.mixf(w_rock, rough, rock_r)
    h = T.mixf(w_rock, h, rock_h)
    w_sand = hb(beach, sand_h, 0.4, 0.15)
    c = T.mixc(w_sand, c, sand)
    rough = T.mixf(w_sand, rough, 0.92)
    h = T.mixf(w_sand, h, sand_h)
    c = T.mixc(under, c, sea_c)
    # snow: on gentle ground above the snow line, and caught on rock ledges
    ledge_snow = T.mul(T.mul(snow_alt, T.ss(nz, 0.62, 0.85)), cliff)
    w_snow = hb(T.clamp01(T.add(snow, ledge_snow)), snow_h, 0.5, 0.1)
    c = T.mixc(w_snow, c, snow_c)
    rough = T.mixf(w_snow, rough, 0.8)
    h = T.mixf(w_snow, h, snow_h)
    # caves: dark, damp, a little moss near the mouth
    moss = T.mul(T.mul(cave, T.inv(cave)), 3.0)
    c = T.mixc(T.mul(cave, 0.65), c, T.mixc(0.5, c, _rgb(T, (0.012, 0.012, 0.011))))
    c = T.mixc(T.clamp01(T.mul(moss, T.ss(T.noise(p, 0.6, 3.0), 0.45, 0.6))), c, _rgb(T, (0.02, 0.04, 0.01)))
    rough = T.mixf(T.mul(cave, 0.6), rough, 0.35)
    # wet band at the water line
    wet_k = T.mul(wet, T.inv(w_snow))
    c = T.mixc(wet_k, c, T.mixc(0.55, c, _rgb(T, (0.0, 0.0, 0.0))))
    rough = T.mixf(wet_k, rough, 0.28)
    # macro albedo variation so nothing tiles
    macro = T.noise(p, 0.012, 2.0, 0.5)
    c = T.mixc(T.mul(T.m('ABSOLUTE', T.sub(macro, 0.5)), 0.5), c,
               T.mixc(T.ss(macro, 0.4, 0.6), T.mixc(0.5, c, _rgb(T, (0, 0, 0))), T.mixc(0.25, c, _rgb(T, (1, 1, 1)))))

    bump = T.new("ShaderNodeBump", {"Strength": 0.55, "Distance": 0.12, "Height": h})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "Normal": T.out(bump),
                                              "Subsurface Weight": T.mul(w_snow, 0.25),
                                              "Subsurface Radius": (0.3, 0.45, 0.6), "Subsurface Scale": 0.05})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


# ------------------------------------------------------------------------------------------
# water + foam
# ------------------------------------------------------------------------------------------
def water_material():
    m, T = _new_mat("AE_Water")
    tc = T.new("ShaderNodeTexCoord")
    p = T.out(tc, "Object")
    w1 = T.noise(T.v('MULTIPLY', p, (1.0, 3.0, 1.0)), 0.16, 4.0, 0.55)
    w2 = T.noise(T.v('MULTIPLY', p, (1.0, 2.0, 1.0)), 1.0, 3.0, 0.5)
    w3 = T.noise(p, 0.035, 2.0, 0.5)
    hgt = T.add(T.add(T.mul(w1, 0.6), T.mul(w2, 0.1)), T.mul(w3, 0.9))
    hgt = T.add(hgt, T.mul(T.noise(p, 3.5, 2.0, 0.5), 0.08))
    bump = T.new("ShaderNodeBump", {"Strength": 0.9, "Distance": 1.0, "Height": hgt})
    inv = _inv_scale(T)
    vdist = T.mul(T.out(T.new("ShaderNodeCameraData"), "View Distance"), inv)
    wrough = T.mr(vdist, 60.0, 900.0, 0.02, 0.1)
    glass = T.new("ShaderNodeBsdfPrincipled", {"Base Color": (1.0, 1.0, 1.0, 1.0), "Roughness": wrough,
                                               "IOR": 1.333, "Transmission Weight": 1.0, "Normal": T.out(bump)})
    lp = T.new("ShaderNodeLightPath")
    transp = T.new("ShaderNodeBsdfTransparent")
    surf = T.new("ShaderNodeMixShader", {0: T.out(lp, "Is Shadow Ray"), 1: glass.outputs[0], 2: transp.outputs[0]})
    out = _hazed(T, surf.outputs[0])
    # one volume node carrying both absorption and scattering. Two separate volume nodes made Cycles
    # reserve 77 closures for this shader, over its limit of 64 ("Maximum number of closures exceeded")
    ca = T.new("ShaderNodeCombineXYZ", label="Absorption per metre")
    ca.name = "AE_WaterAbsorb"
    cs = T.new("ShaderNodeCombineXYZ", label="Scattering per metre")
    cs.name = "AE_WaterScatter"
    vol = T.new("ShaderNodeVolumeCoefficients", {"Anisotropy": 0.4,
                                                 "Absorption Coefficients": T.v('SCALE', T.out(ca), scale=inv),
                                                 "Scatter Coefficients": T.v('SCALE', T.out(cs), scale=inv)})
    _set_water_volume(m.node_tree, (0.12, 0.55, 0.65), 0.5, (0.15, 0.42, 0.42), 0.016)
    T.L.new(vol.outputs[0], out.inputs["Volume"])
    _layout(m.node_tree)
    return m


def foam_material():
    m, T = _new_mat("AE_Foam")
    tc = T.new("ShaderNodeTexCoord")
    p = T.out(tc, "Object")
    k = T.out(T.new("ShaderNodeAttribute", attribute_name="ae_foam", attribute_type='GEOMETRY'), "Fac")
    n1 = T.noise(p, 0.9, 6.0, 0.7, distortion=0.6)
    # torn lace: stretched, bent cells at two sizes whose strands thin out and break, with bubbles in between
    pw = T.v('ADD', p, T.v('SCALE', T.v('SUBTRACT', T.noise(p, 1.1, 4.0, 0.65, out="Color"), (0.5, 0.5, 0.5)), scale=1.7))
    thin = T.noise(p, 1.7, 3.0, 0.6)
    lace = T.inv(T.ss(T.voronoi(pw, 1.3, feature='DISTANCE_TO_EDGE'), 0.0, T.mul(T.ss(thin, 0.35, 0.75), 0.22)))
    lace2 = T.inv(T.ss(T.voronoi(pw, 4.3, feature='DISTANCE_TO_EDGE'), 0.0, T.mul(T.ss(thin, 0.42, 0.8), 0.24)))
    bub = T.inv(T.ss(T.voronoi(p, 16.0, feature='F1'), 0.12, 0.4))
    lace = T.mx(T.mul(lace, 0.9), T.mx(T.mul(lace2, 0.75), T.mul(bub, T.ss(n1, 0.5, 0.65))))
    a = T.add(T.mul(n1, 0.85), T.mul(lace, 0.22))
    kc = T.out(T.new("ShaderNodeAttribute", attribute_name="ae_foam_cliff", attribute_type='GEOMETRY'), "Fac")
    patch = T.ss(T.noise(p, 0.03, 2.0, 0.5), 0.35, 0.6)
    a = T.ss(T.add(a, T.mul(T.m('POWER', k, 1.6), T.add(T.mul(patch, 0.4), T.mul(kc, 0.2)))), 0.88, 1.02)
    a = T.mul(a, T.ss(k, 0.1, 0.5))
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": (0.68, 0.7, 0.72, 1.0), "Roughness": 0.6})
    tr = T.new("ShaderNodeBsdfTransparent")
    # haze only the foam itself: hazing the transparent part too drew a pale sheet with a stepped edge on the sea
    out = _hazed(T, bsdf.outputs[0])
    hazed = out.inputs["Surface"].links[0].from_socket
    mix = T.new("ShaderNodeMixShader", {0: a, 1: tr.outputs[0], 2: hazed})
    T.L.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = 'DITHERED'
    _layout(m.node_tree)
    return m


# ------------------------------------------------------------------------------------------
# asset materials
# ------------------------------------------------------------------------------------------
def _obj_random(T):
    return T.out(T.new("ShaderNodeObjectInfo"), "Random")


def bark_material():
    m, T = _new_mat("AE_Bark")
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    st = T.noise(T.v('MULTIPLY', p, (8.0, 8.0, 0.6)), 4.0, 4.0, 0.6)
    c = T.mixc(st, _rgb(T, (0.035, 0.025, 0.018)), _rgb(T, (0.11, 0.085, 0.065)))
    bump = T.new("ShaderNodeBump", {"Strength": 0.8, "Distance": 0.02, "Height": st})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.9, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def foliage_material(name, greens, trans_col, inner_dark=0.6, bump_scale=14.0):
    """Needles / leaves: per-instance colour variation, translucency, darker toward the core."""
    m, T = _new_mat(name)
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    rnd = _obj_random(T)
    c = T.mixc(T.ss(rnd, 0.0, 0.5), _rgb(T, greens[0]), _rgb(T, greens[1]))
    c = T.mixc(T.ss(rnd, 0.5, 1.0), c, _rgb(T, greens[2]))
    n = T.noise(p, bump_scale, 3.0, 0.7)
    blot = T.noise(p, 1.3, 2.0, 0.5)
    c = T.mixc(T.mul(T.ss(blot, 0.5, 0.75), 0.4), c, T.mixc(0.5, c, _rgb(T, (0.2, 0.18, 0.05))))
    # radial depth: object-space distance from the trunk axis vs height gives a cheap AO
    px, py, pz = T.sep(p)
    rad = T.v('LENGTH', T.xyz(px, py, 0.0))
    core = T.inv(T.ss(rad, 0.0, 1.3))
    c = T.mixc(T.mul(core, inner_dark), c, T.mixc(0.8, c, _rgb(T, (0, 0, 0))))
    c = T.mixc(T.mul(T.ss(n, 0.55, 0.8), 0.5), c, T.mixc(0.6, c, _rgb(T, (0, 0, 0))))
    bump = T.new("ShaderNodeBump", {"Strength": 0.7, "Distance": 0.05, "Height": n})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.62, "Normal": T.out(bump),
                                              "Specular IOR Level": 0.4})
    tl = T.new("ShaderNodeBsdfTranslucent", {"Color": T.mixc(0.5, c, _rgb(T, trans_col)), "Normal": T.out(bump)})
    mix = T.new("ShaderNodeMixShader", {0: 0.28, 1: bsdf.outputs[0], 2: tl.outputs[0]})
    _hazed(T, mix.outputs[0])
    _layout(m.node_tree)
    return m


def grass_material():
    m, T = _new_mat("AE_Grass")
    gen = T.out(T.new("ShaderNodeTexCoord"), "Object")
    _, _, z = T.sep(gen)
    rnd = _obj_random(T)
    alp = T.out(T.new("ShaderNodeAttribute", attribute_name="ae_alpine", attribute_type='INSTANCER'), "Fac")
    forest = T.out(T.new("ShaderNodeAttribute", attribute_name="ae_forest", attribute_type='INSTANCER'), "Fac")
    tip = T.mixc(T.ss(rnd, 0.2, 0.9), _rgb(T, (0.06, 0.1, 0.022)), _rgb(T, (0.13, 0.15, 0.045)))
    tip = T.mixc(T.mul(T.ss(rnd, 0.82, 1.0), 0.8), tip, _rgb(T, (0.24, 0.2, 0.09)))
    tip = T.mixc(T.mul(alp, 0.85), tip, _rgb(T, (0.24, 0.2, 0.1)))
    tip = T.mixc(T.mul(forest, 0.5), tip, _rgb(T, (0.03, 0.06, 0.015)))
    root = _rgb(T, (0.015, 0.025, 0.008))
    c = T.mixc(T.ss(z, 0.0, 0.4), root, tip)
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.55, "Specular IOR Level": 0.35})
    tl = T.new("ShaderNodeBsdfTranslucent", {"Color": T.mixc(0.4, c, _rgb(T, (0.2, 0.3, 0.05)))})
    mix = T.new("ShaderNodeMixShader", {0: 0.3, 1: bsdf.outputs[0], 2: tl.outputs[0]})
    _hazed(T, mix.outputs[0])
    _layout(m.node_tree)
    return m


def rock_asset_material(name="AE_Rock", darken=0.0, wet=False):
    m, T = _new_mat(name)
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    geo = T.new("ShaderNodeNewGeometry")
    _, _, nz = T.sep(T.out(geo, "Normal"))
    # per-instance offset so copies do not share a pattern
    rnd = _obj_random(T)
    p2 = T.v('ADD', T.v('SCALE', p, scale=1.0), T.xyz(T.mul(rnd, 137.0), T.mul(rnd, 59.0), T.mul(rnd, 23.0)))
    pt = T.out(T.new("ShaderNodeTexCoord"), "Generated")
    _, _, gz = T.sep(pt)
    c, r, h = _rock_node(T, p2, 0.0, nz, darken)
    # moss/soil on top, damp dark at the base where it sits in the ground
    top = T.mul(T.ss(nz, 0.55, 0.9), T.ss(T.noise(p2, 1.5, 3.0), 0.5, 0.62))
    c = T.mixc(T.mul(top, 0.7), c, _rgb(T, (0.035, 0.05, 0.015)))
    c = T.mixc(T.mul(T.inv(T.ss(gz, 0.05, 0.3)), 0.55), c, T.mixc(0.6, c, _rgb(T, (0.02, 0.016, 0.01))))
    if wet:
        c = T.mixc(0.45, c, _rgb(T, (0, 0, 0)))
        r = 0.32
    bump = T.new("ShaderNodeBump", {"Strength": 0.6, "Distance": 0.04, "Height": h})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def pebble_material():
    m, T = _new_mat("AE_Pebble")
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    rnd = _obj_random(T)
    c = T.mixc(T.ss(rnd, 0.0, 0.5), _rgb(T, (0.045, 0.042, 0.04)), _rgb(T, (0.16, 0.15, 0.13)))
    c = T.mixc(T.ss(rnd, 0.55, 1.0), c, _rgb(T, (0.14, 0.1, 0.07)))
    sp = T.noise(p, 25.0, 2.0, 0.6)
    c = T.mixc(T.mul(T.ss(sp, 0.6, 0.75), 0.4), c, _rgb(T, (0.4, 0.39, 0.37)))
    bump = T.new("ShaderNodeBump", {"Strength": 0.25, "Distance": 0.01, "Height": sp})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.42, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def build_all():
    haze_group()
    rock_group()
    mats = {
        "terrain": terrain_material(),
        "water": water_material(),
        "foam": foam_material(),
        "bark": bark_material(),
        "needles": foliage_material("AE_Needles", [(0.012, 0.024, 0.011), (0.02, 0.034, 0.016), (0.03, 0.04, 0.022)],
                                    (0.1, 0.22, 0.04)),
        "needles_hi": foliage_material("AE_Needles_Highland",
                                       [(0.016, 0.03, 0.018), (0.026, 0.04, 0.024), (0.04, 0.045, 0.026)],
                                       (0.1, 0.2, 0.05)),
        "leaves": foliage_material("AE_ShrubLeaves", [(0.035, 0.06, 0.018), (0.06, 0.08, 0.025), (0.09, 0.085, 0.03)],
                                   (0.2, 0.3, 0.05), inner_dark=0.5, bump_scale=20.0),
        "grass": grass_material(),
        "rock": rock_asset_material("AE_Rock"),
        "rock_wet": rock_asset_material("AE_Rock_Wet", darken=0.4, wet=True),
        "pebble": pebble_material(),
    }
    return mats


# ==========================================================================================
# Geology presets: rock-surface shaders (colour + bump + micro-displacement) per style
# ==========================================================================================
ROCK_IN = [("Vector", 'NodeSocketVector', None), ("Convex", 'NodeSocketFloat', 0.0), ("Up", 'NodeSocketFloat', 0.0),
           ("Darken", 'NodeSocketFloat', 0.0), ("Joint", 'NodeSocketFloat', 0.0), ("Block", 'NodeSocketFloat', 0.5),
           ("Feature", 'NodeSocketFloat', 1.0), ("Height", 'NodeSocketFloat', 10.0), ("Carve", 'NodeSocketFloat', 0.0),
           ("Extra", 'NodeSocketFloat', 0.0), ("Light", 'NodeSocketColor', (0.3, 0.3, 0.3, 1)),
           ("Mid", 'NodeSocketColor', (0.15, 0.15, 0.15, 1)), ("Dark", 'NodeSocketColor', (0.05, 0.05, 0.05, 1)),
           ("Accent", 'NodeSocketColor', (0.3, 0.2, 0.1, 1)), ("Bleach", 'NodeSocketFloat', 0.65),
           ("Calcite", 'NodeSocketFloat', 0.45), ("Streak", 'NodeSocketFloat', 0.5),
           ("Bands", 'NodeSocketFloat', 1.0), ("Blocks", 'NodeSocketFloat', 1.0)]
ROCK_OUT = [("Color", 'NodeSocketColor'), ("Roughness", 'NodeSocketFloat'), ("Height", 'NodeSocketFloat'),
            ("Disp", 'NodeSocketFloat')]


def _finish_rock(T, go, c, rough, bump_h, disp, darken):
    c = T.mixc(darken, c, T.mixc(0.65, c, _rgb(T, (0, 0, 0))))
    T.L.new(c, go.inputs["Color"])
    T.L.new(rough, go.inputs["Roughness"])
    T.L.new(bump_h, go.inputs["Height"])
    T.L.new(disp, go.inputs["Disp"])


def rock_group_granite():
    """Wrap the original granite surface and add a displacement output."""
    base = rock_group()
    g, T, gi, go = _new_group("AE_Rock_granite", ROCK_IN, ROCK_OUT)
    n = T.new("ShaderNodeGroup")
    n.node_tree = base
    for k in ("Vector", "Convex", "Up", "Darken", "Joint", "Block"):
        T.L.new(T.out(gi, k), T.inp(n, k, None) or n.inputs[k])
    h = T.out(n, "Height")
    c = T.out(n, "Color")
    # tint the original palette toward this preset's colours
    c = T.mixc(0.5, c, T.mixc(T.noise(T.out(gi, "Vector"), 0.05, 2.0), T.out(gi, "Mid"), T.out(gi, "Light")))
    p = T.out(gi, "Vector")
    facets = T.voronoi(p, 1.6, feature='F1')
    disp = T.add(T.mul(T.sub(h, 0.5), 0.7), T.mul(T.inv(facets), 0.4))
    disp = T.sub(disp, T.mul(T.out(gi, "Joint"), 0.6))
    _finish_rock(T, go, c, T.out(n, "Roughness"), h, disp, 0.0)
    _layout(g)
    return g


def rock_group_basalt():
    g, T, gi, go = _new_group("AE_Rock_basalt", ROCK_IN, ROCK_OUT)
    p = T.out(gi, "Vector")
    d = T.out(gi, "Feature")
    px, py, pz = T.sep(p)
    cvec = T.xyz(T.m('DIVIDE', px, d), T.m('DIVIDE', py, d), 0.0)
    v = T.new("ShaderNodeTexVoronoi", {"Vector": cvec, "Scale": 1.0, "Randomness": 0.35},
              voronoi_dimensions='3D', feature='F1')
    cr, cg, cb = T.sep(T.out(v, "Color"))
    e2 = T.voronoi(cvec, 1.0, feature='DISTANCE_TO_EDGE', rand=0.35)
    entab = T.out(gi, "Extra")
    e3 = T.voronoi(T.v('SCALE', p, scale=T.m('DIVIDE', 1.0, T.mul(d, 0.7))), 1.0, feature='DISTANCE_TO_EDGE')
    edge = T.mixf(entab, e2, e3)
    sec = T.m('FRACT', T.add(T.m('DIVIDE', pz, T.mul(d, 1.15)), T.mul(cr, 3.7)))
    cross = T.mul(T.inv(T.ss(T.mn(sec, T.sub(1.0, sec)), 0.0, 0.035)), T.inv(entab))
    line = T.inv(T.ss(edge, 0.0, 0.03))
    dome = T.ss(edge, 0.0, 0.22)
    n = T.noise(p, 3.0, 4.0, 0.6)
    c = T.mixc(T.ss(n, 0.35, 0.7), T.out(gi, "Dark"), T.out(gi, "Mid"))
    c = T.mixc(T.mul(T.ss(cg, 0.5, 1.0), 0.6), c, T.out(gi, "Light"))
    c = T.mixc(T.mul(T.inv(dome), 0.35), c, T.out(gi, "Accent"))           # weathered rims
    lich = T.mul(T.ss(T.noise(p, 1.4, 3.0, 0.6), 0.62, 0.7), T.ss(T.out(gi, "Up"), 0.2, 0.8))
    c = T.mixc(T.mul(lich, 0.6), c, _rgb(T, (0.3, 0.3, 0.16)))
    # Column outlines are a plan-view pattern: they read as columns on walls and as polygon tops on flat
    # benches, but smear into a quilted mosaic on oblique faces. Fade them there, and keep the cross
    # joints to the walls.
    aup = T.m('ABSOLUTE', T.out(gi, "Up"))
    oblique = T.mul(T.ss(aup, 0.3, 0.5), T.inv(T.ss(aup, 0.72, 0.88)))
    face_w = T.sub(1.0, T.mul(oblique, 0.8))
    cross = T.mul(cross, T.inv(T.ss(aup, 0.3, 0.5)))
    c = T.mixc(T.mul(T.mul(T.mx(line, cross), face_w), 0.75), c, _rgb(T, (0.008, 0.008, 0.008)))
    rough = T.add(0.55, T.mul(n, 0.25))
    hgt = T.add(T.add(T.mul(T.mul(dome, face_w), 0.7), T.mul(T.mul(cr, face_w), 0.35)), T.mul(n, 0.1))
    hgt = T.sub(hgt, T.mul(cross, 0.5))
    disp = T.sub(hgt, 0.6)
    _finish_rock(T, go, c, rough, hgt, disp, T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_chalk():
    g, T, gi, go = _new_group("AE_Rock_chalk", ROCK_IN, ROCK_OUT)
    p = T.out(gi, "Vector")
    band = T.out(gi, "Feature")
    _, _, pz = T.sep(p)
    wz = T.add(pz, T.mul(T.snoise(p, 0.05, 2.0, 0.5), T.mul(band, 0.6)))
    wz = T.add(wz, T.mul(T.snoise(p, 0.012, 2.0, 0.5), T.mul(band, 2.0)))
    # flint seams: uneven spacing, some beds without any, and each seam a row of separate nodules
    bq = T.m('DIVIDE', wz, band)
    bq = T.add(bq, T.mul(T.snoise(T.xyz(0.0, 0.0, T.mul(bq, 0.6)), 1.0, 2.0, 0.6), 0.9))
    bk = T.m('FLOOR', bq)
    fz = T.sub(bq, bk)
    has = T.out(T.new("ShaderNodeTexWhiteNoise", {"Vector": T.xyz(bk, 4.0, 2.0)}, noise_dimensions='3D'), "Value")
    dist = T.mul(T.mn(fz, T.sub(1.0, fz)), band)
    nod = T.mul(T.ss(T.noise(p, 1.9, 4.0, 0.65), 0.46, 0.54), T.ss(T.noise(p, 0.12, 3.0, 0.6), 0.36, 0.52))
    flint = T.mul(T.mul(T.inv(T.ss(dist, 0.02, 0.13)), nod), T.ss(has, 0.35, 0.45))
    fine_b = T.m('FRACT', T.mul(bq, 3.0))
    bed = T.mul(T.inv(T.ss(T.mn(fine_b, T.sub(1.0, fine_b)), 0.0, 0.05)), T.ss(T.noise(p, 0.2, 3.0), 0.45, 0.6))
    n = T.noise(p, 0.2, 3.0, 0.5)
    streak = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.05)), 0.8, 3.0, 0.6)
    c = T.mixc(T.ss(n, 0.35, 0.7), T.out(gi, "Mid"), T.out(gi, "Light"))
    c = T.mixc(T.mul(T.mul(T.ss(streak, 0.52, 0.7), T.inv(T.out(gi, "Up"))), 0.45), c, T.out(gi, "Dark"))
    c = T.mixc(T.mul(bed, 0.04), c, T.out(gi, "Dark"))
    stain = T.ss(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.12)), 0.12, 3.0, 0.6), 0.55, 0.75)
    c = T.mixc(T.mul(stain, 0.45), c, _rgb(T, (0.42, 0.33, 0.22)))
    grey = T.ss(T.noise(p, 0.03, 3.0, 0.55), 0.45, 0.7)
    # grey patches and freshly eroded faces follow the geology's own colours (white chalk stays white,
    # golden limestone stays golden): Mid x 0.7 and Light x 1.12 match the old fixed chalk values
    c = T.mixc(T.mul(grey, 0.35), c, T.v('SCALE', T.out(gi, "Mid"), scale=0.7))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Carve"), 0.3, 0.8), 0.5), c, T.v('SCALE', T.out(gi, "Light"), scale=1.12))
    c = T.mixc(T.mul(flint, 0.45), c, T.out(gi, "Accent"))         # the close-up surface brings the real nodules
    rough = T.sub(0.88, T.mul(flint, 0.35))
    pits = T.inv(T.ss(T.voronoi(p, 5.0, feature='F1'), 0.0, 0.25))
    hgt = T.add(T.add(T.mul(flint, 0.6), T.mul(streak, 0.25)), T.mul(T.noise(p, 2.0, 3.0), 0.15))
    hgt = T.sub(hgt, T.mul(pits, 0.15))
    disp = T.sub(hgt, 0.3)
    _finish_rock(T, go, c, rough, hgt, disp, T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_sandstone():
    g, T, gi, go = _new_group("AE_Rock_sandstone", ROCK_IN, ROCK_OUT)
    p = T.out(gi, "Vector")
    setH = T.out(gi, "Feature")
    _, _, pz = T.sep(p)
    wz = T.add(pz, T.mul(T.snoise(p, 0.02, 2.0, 0.5), T.mul(setH, 0.35)))
    k = T.m('FLOOR', T.m('DIVIDE', wz, setH))
    fz = T.m('FRACT', T.m('DIVIDE', wz, setH))
    wn = T.new("ShaderNodeTexWhiteNoise", {"Vector": T.xyz(k, 1.3, 7.1)}, noise_dimensions='3D')
    hard = T.out(wn, "Value")
    _, az_r, _ = T.sep(T.out(wn, "Color"))
    az = T.mul(az_r, 6.2832)
    sd, cd = 0.44, 0.9
    nl = T.xyz(T.mul(T.m('SINE', az), sd), T.mul(T.m('COSINE', az), sd), cd)
    lam = T.m('FRACT', T.add(T.m('DIVIDE', T.v('DOT_PRODUCT', p, nl), 0.9), T.mul(T.noise(p, 0.08, 3.0, 0.6), 1.6)))
    stripe = T.ss(lam, 0.35, 0.65)
    bound = T.inv(T.ss(T.mul(T.mn(fz, T.sub(1.0, fz)), setH), 0.0, 0.12))
    c = T.mixc(T.add(T.mul(stripe, 0.22), T.mul(hard, 0.16)), T.out(gi, "Mid"), T.out(gi, "Light"))
    c = T.mixc(T.mul(T.ss(T.noise(p, 0.05, 2.0), 0.55, 0.75), 0.45), c, T.out(gi, "Dark"))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Height"), 0.68, 0.85), T.out(gi, "Bleach")), c, _rgb(T, (0.74, 0.62, 0.48)))   # bleached top
    c = T.mixc(T.mul(bound, 0.22), c, T.out(gi, "Dark"))
    varn = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.045)), 0.9, 3.0, 0.6)
    varn = T.mul(T.ss(varn, 0.55, 0.7), T.inv(T.ss(T.out(gi, "Up"), 0.3, 0.7)))
    c = T.mixc(T.mul(varn, 0.75), c, T.out(gi, "Accent"))
    taf = T.mul(T.inv(T.ss(T.voronoi(p, 3.5, feature='F1'), 0.0, 0.3)), T.ss(T.noise(p, 0.15, 2.0), 0.55, 0.65))
    c = T.mixc(T.mul(taf, 0.4), c, T.out(gi, "Dark"))
    rough = T.add(0.78, T.mul(stripe, 0.08))
    hgt = T.sub(T.add(T.mul(stripe, 0.28), T.mul(T.noise(p, 4.0, 3.0), 0.12)), T.add(T.mul(taf, 0.6), T.mul(bound, 0.4)))
    disp = T.sub(hgt, 0.1)
    _finish_rock(T, go, c, rough, hgt, disp, T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_karst():
    g, T, gi, go = _new_group("AE_Rock_karst", ROCK_IN, ROCK_OUT)
    p = T.out(gi, "Vector")
    up = T.out(gi, "Up")
    rn = T.noise(T.v('MULTIPLY', p, (1.0 / 0.18, 1.0 / 0.18, 1.0 / 2.0)), 1.0, 2.0, 0.5)
    rillen = T.inv(T.m('ABSOLUTE', T.madd(rn, 2.0, -1.0)))
    ph = T.voronoi(p, 2.6, feature='F1')
    phyto = T.m('POWER', T.inv(ph), 3.0)
    n = T.noise(p, 0.3, 3.0, 0.55)
    c = T.mixc(T.ss(n, 0.35, 0.7), T.out(gi, "Mid"), T.out(gi, "Light"))
    streak = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.04)), 0.9, 3.0, 0.6)
    st = T.mul(T.ss(streak, 0.52, 0.66), T.inv(T.ss(up, 0.4, 0.8)))
    c = T.mixc(T.mul(st, 0.85), c, T.out(gi, "Accent"))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Carve"), 0.3, 0.7), 0.6), c, _rgb(T, (0.42, 0.25, 0.12)))
    calc = T.ss(T.noise(p, 0.12, 2.0), 0.62, 0.7)
    c = T.mixc(T.mul(calc, T.out(gi, "Calcite")), c, _rgb(T, (0.6, 0.58, 0.55)))
    moss = T.mul(T.ss(up, 0.35, 0.8), T.ss(T.noise(p, 0.7, 3.0), 0.45, 0.6))
    c = T.mixc(T.mul(moss, 0.75), c, _rgb(T, (0.04, 0.075, 0.018)))
    c = T.mixc(T.mul(T.inv(T.ss(rillen, 0.3, 0.6)), 0.3), c, T.out(gi, "Dark"))
    rough = T.add(0.7, T.mul(n, 0.15))
    hgt = T.add(T.add(T.mul(rillen, 0.35), T.mul(phyto, 0.5)), T.mul(T.noise(p, 3.0, 3.0), 0.1))
    disp = T.sub(hgt, 0.45)
    _finish_rock(T, go, c, rough, hgt, disp, T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_sheet():
    """Massive granite and gneiss: clean pale faces, long dark water streaks, pale fresh shell scars."""
    g, T, gi, go = _new_group("AE_Rock_sheet", ROCK_IN, ROCK_OUT)
    p, up = T.out(gi, "Vector"), T.out(gi, "Up")
    steep = T.inv(T.ss(up, 0.45, 0.85))
    c = T.mixc(T.ss(T.noise(p, 0.06, 4.0, 0.55), 0.35, 0.68), T.out(gi, "Mid"), T.out(gi, "Light"))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Carve"), 0.2, 0.5), 0.35), c, T.out(gi, "Accent"))
    s1 = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.03)), 0.55, 4.0, 0.62)
    s2 = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.05)), 2.2, 2.0, 0.55)
    st = T.mul(T.mul(T.ss(s1, 0.5, 0.66), T.ss(s2, 0.3, 0.6)), steep)
    c = T.mixc(T.mul(st, T.out(gi, "Streak")), c, T.out(gi, "Dark"))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Joint"), 0.2, 0.7), 0.6), c, T.mixc(0.5, T.out(gi, "Dark"), _rgb(T, (0, 0, 0))))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Convex"), -0.1, -0.6), 0.35), c, T.out(gi, "Dark"))
    lich = T.mul(T.ss(T.noise(p, 0.8, 4.0, 0.65), 0.55, 0.68), T.ss(up, 0.1, 0.7))
    c = T.mixc(T.mul(lich, 0.35), c, T.mixc(0.5, T.out(gi, "Dark"), T.out(gi, "Mid")))
    # tall fracture plates: long steep cracks and a few cross breaks, wobbled so they never form a net
    wv = T.v('ADD', p, T.v('SCALE', T.noise(p, 0.25, 3.0, 0.55, out="Color"), scale=3.0))
    pl = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('MULTIPLY', wv, (0.17, 0.17, 0.02)), "Scale": 1.0, "Randomness": 1.0},
               voronoi_dimensions='3D', feature='F1')
    plate, _, _ = T.sep(T.out(pl, "Color"))
    pe = T.voronoi(T.v('MULTIPLY', wv, (0.17, 0.17, 0.02)), 1.0, feature='DISTANCE_TO_EDGE')
    crk = T.mul(T.mul(T.inv(T.ss(pe, 0.0, 0.018)), T.ss(T.noise(p, 0.09, 2.0), 0.48, 0.62)), steep)
    fe = T.voronoi(T.v('MULTIPLY', wv, (0.75, 0.75, 0.3)), 1.0, feature='DISTANCE_TO_EDGE')
    crk2 = T.mul(T.inv(T.ss(fe, 0.0, 0.03)), T.ss(T.noise(p, 0.16, 2.0), 0.5, 0.62))
    c = T.mixc(T.mul(plate, 0.3), c, T.v('SCALE', c, scale=0.55))
    c = T.mixc(T.mul(T.mx(crk, T.mul(crk2, 0.45)), 0.32), c, T.v('SCALE', T.out(gi, "Dark"), scale=0.4))
    grain = T.noise(p, 9.0, 2.0, 0.6)
    c = T.mixc(T.mul(T.ss(grain, 0.5, 0.75), 0.25), c, T.v('SCALE', c, scale=1.6))
    hgt = T.add(T.mul(T.noise(p, 0.5, 5.0, 0.6), 0.7), T.mul(grain, 0.15))
    hgt = T.sub(T.add(hgt, T.mul(plate, 0.5)), T.add(T.mul(crk, 0.8), T.mul(crk2, 0.35)))
    _finish_rock(T, go, c, T.add(0.62, T.mul(grain, 0.2)), hgt, T.mul(T.sub(hgt, 0.42), 0.5), T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_strata():
    """Layered rock, level or folded. Extra carries the bed coordinate in metres, so colour bands follow the beds."""
    g, T, gi, go = _new_group("AE_Rock_strata", ROCK_IN, ROCK_OUT)
    p, up, w = T.out(gi, "Vector"), T.out(gi, "Up"), T.out(gi, "Extra")
    unit = T.mx(T.out(gi, "Feature"), 0.1)
    px, py, _ = T.sep(p)
    wq = T.add(T.m('DIVIDE', w, unit), T.mul(T.snoise(p, 0.5, 3.0, 0.55), 0.07))
    along = lambda f, seed, det=2.0: T.noise(T.xyz(T.mul(px, 0.006), T.mul(py, 0.006), T.add(T.mul(wq, f), seed)), 1.0, det, 0.6)
    b1, b2, b3 = along(0.45, 3.1), along(1.4, 17.7), along(5.0, 41.3, 3.0)
    bands = T.out(gi, "Bands")
    c = T.mixc(T.ss(T.mixf(bands, 0.5, b1), 0.36, 0.62), T.out(gi, "Mid"), T.out(gi, "Light"))
    c = T.mixc(T.mul(T.mul(T.ss(b2, 0.54, 0.64), 0.75), bands), c, T.out(gi, "Dark"))
    c = T.mixc(T.mul(T.mul(T.ss(T.sub(1.0, b2), 0.58, 0.68), 0.85), bands), c, T.out(gi, "Accent"))
    c = T.mixc(T.mul(T.ss(b3, 0.52, 0.66), 0.35), c, T.mixc(0.6, c, _rgb(T, (0, 0, 0))))
    st = T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.05)), 0.8, 3.0, 0.6)
    st = T.mul(T.ss(st, 0.52, 0.7), T.inv(T.ss(up, 0.3, 0.7)))
    c = T.mixc(T.mul(st, T.mul(T.out(gi, "Streak"), 0.7)), c, T.v('SCALE', c, scale=0.4))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Joint"), 0.2, 0.6), 0.35), c, T.v('SCALE', c, scale=0.35))
    n = T.noise(p, 1.6, 4.0, 0.62)
    c = T.mixc(T.mul(T.ss(n, 0.45, 0.75), 0.25), c, T.v('SCALE', c, scale=1.35))
    # blocks: each bed is broken by its own vertical joints, so cracks stop at the bedding planes
    bk = T.m('FLOOR', T.mul(wq, 1.6))
    jv = T.xyz(T.add(T.mul(px, 0.42), T.mul(bk, 5.3)), T.add(T.mul(py, 0.42), T.mul(bk, 2.9)), 0.35)
    je = T.voronoi(jv, 1.0, feature='DISTANCE_TO_EDGE')
    jb = T.new("ShaderNodeTexVoronoi", {"Vector": jv, "Scale": 1.0, "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    blk, _, _ = T.sep(T.out(jb, "Color"))
    bf = T.m('FRACT', T.mul(wq, 1.6))
    bp = T.inv(T.ss(T.mn(bf, T.sub(1.0, bf)), 0.0, 0.06))
    jm = T.mul(T.mul(T.mx(T.inv(T.ss(je, 0.0, 0.035)), bp), T.ss(T.noise(p, 0.1, 2.0), 0.35, 0.6)), T.out(gi, "Blocks"))
    c = T.mixc(T.mul(T.mul(blk, T.out(gi, "Blocks")), 0.28), c, T.v('SCALE', c, scale=0.55))
    c = T.mixc(T.mul(jm, 0.65), c, T.v('SCALE', c, scale=0.22))
    hgt = T.add(T.mul(b3, 0.6), T.mul(n, 0.4))
    hgt = T.sub(T.add(hgt, T.mul(T.mul(blk, T.out(gi, "Blocks")), 0.35)), T.mul(jm, 0.6))
    _finish_rock(T, go, c, T.add(0.78, T.mul(n, 0.12)), hgt, T.mul(T.sub(hgt, 0.5), 0.8), T.out(gi, "Darken"))
    _layout(g)
    return g


def rock_group_lava():
    """Fresh pahoehoe and aa: near-black, silvery glassy skin, ropy folds, rusty clinker, open cracks."""
    g, T, gi, go = _new_group("AE_Rock_lava", ROCK_IN, ROCK_OUT)
    p, up = T.out(gi, "Vector"), T.out(gi, "Up")
    wp = T.v('ADD', p, T.v('SCALE', T.noise(p, 0.35, 2.0, 0.5, out="Color"), scale=4.0))
    rope = T.new("ShaderNodeTexWave", {"Vector": wp, "Scale": 0.9, "Distortion": 5.0, "Detail": 2.0, "Detail Scale": 0.8},
                 wave_type='BANDS', bands_direction='DIAGONAL', wave_profile='SIN')
    clink = T.ss(T.out(gi, "Extra"), 0.02, 0.2)
    smooth = T.mul(T.inv(clink), T.ss(up, 0.2, 0.7))
    # pahoehoe ropes: folds across the flow that sag down its middle. Extra 2 (Bands input) is off on loose rocks.
    _, _, lz = T.sep(p)
    fold = T.add(T.add(T.mul(lz, 1.9), T.mul(T.out(gi, "Height"), 5.0)), T.mul(T.snoise(p, 0.35, 3.0, 0.55), 0.9))
    fold = T.m('POWER', T.m('ABSOLUTE', T.m('SINE', T.mul(fold, 3.14159))), 0.7)
    rp = T.mul(T.mixf(T.ss(T.noise(p, 0.06, 2.0), 0.4, 0.6), T.out(rope, "Fac"), fold), smooth)
    n = T.noise(p, 0.4, 4.0, 0.6)
    c = T.mixc(T.ss(n, 0.35, 0.7), T.out(gi, "Dark"), T.out(gi, "Mid"))
    c = T.mixc(T.mul(T.ss(T.out(gi, "Block"), 0.55, 0.9), 0.6), c, T.out(gi, "Light"))
    flow = T.ss(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 1.6)), 0.035, 3.0, 0.6, distortion=1.2), 0.46, 0.53)     # younger flow over older
    c = T.mixc(T.mul(flow, 0.6), T.v('SCALE', c, scale=0.55), T.mixc(0.5, c, T.out(gi, "Light")))
    toe = T.voronoi(T.v('MULTIPLY', wp, (0.22, 0.22, 0.45)), 1.0, feature='DISTANCE_TO_EDGE')
    seam = T.inv(T.ss(toe, 0.0, 0.09))
    c = T.mixc(T.mul(seam, 0.75), c, _rgb(T, (0.006, 0.006, 0.006)))
    c = T.mixc(T.mul(clink, T.mul(T.ss(T.noise(p, 0.18, 3.0), 0.48, 0.62), 0.7)), c, T.out(gi, "Accent"))
    c = T.mixc(T.mul(T.out(gi, "Joint"), 0.7), c, _rgb(T, (0.004, 0.004, 0.004)))
    rough = T.mixf(smooth, 0.85, 0.42)
    ves = T.voronoi(p, 7.0, feature='F1')
    c = T.mixc(T.mul(T.mul(T.inv(rp), smooth), 0.55), c, _rgb(T, (0.008, 0.008, 0.009)))
    hgt = T.add(T.add(T.mul(rp, 0.8), T.mul(T.noise(p, 2.4, 5.0, 0.7), T.mixf(clink, 0.25, 0.8))), T.mul(ves, 0.12))
    hgt = T.sub(hgt, T.mul(seam, 0.2))           # deeper, and pale ground fills the seams like a net
    _finish_rock(T, go, c, rough, hgt, T.mul(T.sub(hgt, 0.4), 0.6), T.out(gi, "Darken"))
    _layout(g)
    return g


ROCK_GROUPS = {0: "AE_Rock_granite", 1: "AE_Rock_basalt", 2: "AE_Rock_chalk", 3: "AE_Rock_sandstone",
               4: "AE_Rock_karst", 5: "AE_Rock_sheet", 6: "AE_Rock_strata", 7: "AE_Rock_strata", 8: "AE_Rock_lava",
               9: "AE_Rock_sheet"}


# ------------------------------------------------------------------------------------------
# close-up surfaces from texture-lab
# ------------------------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB = json.load(open(os.path.join(_HERE, "textures", "surfaces.json")))["surfaces"]

# surfaces with beds and joints of their own: the shader's drawn blocks step back, and loose rocks use plain stone
_LAYERED = {"rock_beds", "rock_flag", "rock_dolomite", "rock_golden", "rock_shale", "rock_hoodoo", "rock_gneiss", "rock_oldlava"}

def _lab_group(name):
    """One surface as a node group: Vector (metres) -> Color, Height, Wear. Projected from three sides, and mixed
    from two sizes in soft patches so the repeat does not show."""
    gname = "AE_Lab_" + name
    if gname in bpy.data.node_groups:
        return bpy.data.node_groups[gname]
    g, T, gi, go = _new_group(gname, [("Vector", 'NodeSocketVector', None)],
                              [("Color", 'NodeSocketColor'), ("Height", 'NodeSocketFloat'), ("Wear", 'NodeSocketFloat')])
    p = T.out(gi, "Vector")
    tile = _LAB[name]["tile"] * _LAB[name].get("size", 1.0)         # size: laid larger than life where it must read from afar
    pick = T.ss(T.noise(p, 0.9 / tile, 3.0, 0.6), 0.44, 0.56)

    def image(fname, scale, off):
        im = bpy.data.images.load(os.path.join(_HERE, "textures", fname), check_existing=True)
        im.name = "AE_" + fname.rsplit(".", 1)[0]
        im.colorspace_settings.name = 'Non-Color' if "_w." in fname else 'sRGB'
        im.alpha_mode = 'CHANNEL_PACKED'                  # alpha is height, not see-through
        if not im.packed_file:
            im.pack()
        v = T.v('ADD', T.v('SCALE', p, scale=1.0 / (tile * scale)), (off, off * 1.7, off * 0.6))
        n = T.new("ShaderNodeTexImage", {"Vector": v}, projection='BOX', projection_blend=0.25)
        n.image = im
        return n.outputs["Color"], n.outputs["Alpha"]
    (c1, h1), (c2, h2) = image(name + ".webp", 1.0, 0.0), image(name + ".webp", 1.7, 0.37)
    T.L.new(T.mixc(pick, c1, c2), go.inputs["Color"])
    T.L.new(T.mixf(pick, h1, h2), go.inputs["Height"])
    if _LAB[name].get("wear_map"):
        T.L.new(T.sep(T.mixc(pick, image(name + "_w.jpg", 1.0, 0.0)[0], image(name + "_w.jpg", 1.7, 0.37)[0]))[0], go.inputs["Wear"])
    _layout(g)
    return g


def _near(T):
    """1 close to the camera, falling to 0.2 far away: detail nobody could see at that distance is let go."""
    d = T.mul(T.out(T.new("ShaderNodeCameraData"), "View Distance"), _inv_scale(T))
    return T.mixf(T.ss(d, 50.0, 260.0), 1.0, 0.2)


def _lab(T, p, name):
    n = T.new("ShaderNodeGroup")
    n.node_tree = _lab_group(name)
    T.inp(n, "Vector", p)
    return T.out(n, "Color"), T.out(n, "Height"), T.out(n, "Wear")


def _lab_detail(T, p, name, c, amount):
    """Palette colour `c` with the surface's own variation on it. Returns (colour, height)."""
    tc, th, _ = _lab(T, p, name)
    if _LAB[name]["use"] == "detail":
        return T.mixc(amount, c, T.v('MULTIPLY', c, T.v('SCALE', tc, scale=4.0))), th
    return T.mixc(amount, c, tc), th


def _lab_growth(T, p, nz, c, h, preset, near, shade=0.0):
    """Lichen and moss that grow in patches: lichen on open rock, moss on shaded faces and where it is not too steep."""
    sf = preset["surfaces"]
    for name, share, size in (("lichen", sf["lichen"], 0.13), ("moss", sf["moss"], 0.10)):
        if share <= 0:
            continue
        tc, th, wear = _lab(T, p, name)
        n = T.noise(T.v('ADD', p, (31.0, 7.0, 3.0) if name == "moss" else (0.0, 0.0, 0.0)), size, 4.0, 0.62)
        if name == "moss":
            n = T.add(n, T.add(T.mul(T.sub(T.ss(nz, -0.1, 0.7), 0.5), 0.16), T.mul(shade, 0.08)))
        # some of the discs are left out, more in one spot than the next, or the eye finds the repeat
        gaps = T.mul(T.sub(T.noise(p, 1.9, 2.0, 0.5), 0.56), 1.5)
        # noise is centred on 0.5: this threshold covers about `share` of the surface
        t = 0.5 + (0.5 - share) * 0.34
        patch = T.ss(n, t - 0.03, t + 0.07)
        grow = T.mul(patch, T.ss(T.add(wear, gaps), 0.62, 0.70) if name == "lichen" else T.ss(T.add(wear, gaps), 0.12, 0.3))
        k = T.mul(grow, T.mixf(near, 0.45, 0.95))
        c = T.mixc(k, c, tc)
        h = T.mixf(T.mul(grow, 0.8), h, T.add(th, 0.12))
    return c, h


def _rock_preset_node(T, preset, vec, **ins):
    n = T.new("ShaderNodeGroup")
    n.node_tree = bpy.data.node_groups[ROCK_GROUPS[preset["gn"]["style"]]]
    T.inp(n, "Vector", vec)
    for k, v in ins.items():
        T.inp(n, k, v)
    rc = preset["rock"]
    for k in ("light", "mid", "dark", "accent"):
        n.inputs[k.capitalize()].default_value = (*rc[k], 1.0)
    n.inputs["Bleach"].default_value = rc.get("bleach", 0.65)
    n.inputs["Calcite"].default_value = rc.get("calcite", 0.45)
    n.inputs["Streak"].default_value = rc.get("streak", 0.5)
    n.inputs["Bands"].default_value = rc.get("bands", 1.0)
    n.inputs["Blocks"].default_value = rc.get("blocks", 1.0) * (0.25 if preset["surfaces"]["rock"][0] in _LAYERED else 1.0)
    return T.out(n, "Color"), T.out(n, "Roughness"), T.out(n, "Height"), T.out(n, "Disp")


# ------------------------------------------------------------------------------------------
# per-preset terrain material
# ------------------------------------------------------------------------------------------
def terrain_material_preset(preset):
    pal = preset["palette"]
    m, T = _new_mat("AE_Terrain_" + preset["key"])
    tc = T.new("ShaderNodeTexCoord")
    p = T.out(tc, "Object")
    geo = T.new("ShaderNodeNewGeometry")
    _, _, nz = T.sep(T.out(geo, "Normal"))

    def A(name):
        return T.out(T.new("ShaderNodeAttribute", attribute_name=name, attribute_type='GEOMETRY'), "Fac")

    cliff, scree, talus = A("ae_cliff"), A("ae_scree"), A("ae_talus")
    beach, wet, under = A("ae_beach"), A("ae_wet"), A("ae_under")
    snow, snow_alt, alpine = A("ae_snow"), A("ae_snow_alt"), A("ae_alpine")
    forest, cave, convex, hgt = A("ae_forest"), A("ae_cave"), A("ae_convex"), A("ae_height")
    splash, lichen, shingle, slab, carve = A("ae_splash"), A("ae_lichen"), A("ae_shingle"), A("ae_slab"), A("ae_carve")
    shade, sunny, drain, micro = A("ae_shade"), A("ae_sunny"), A("ae_drain"), A("ae_micro")

    def hb(mask, height, contrast=0.5, soft=0.12):
        x = T.add(mask, T.mul(T.sub(height, 0.5), contrast))
        return T.ss(x, 0.5 - soft, 0.5 + soft)

    g1, g2, g3 = T.noise(p, 0.07, 3.0, 0.55), T.noise(p, 0.025, 2.0, 0.5), T.noise(p, 1.8, 3.0, 0.6)
    gl, gm, gd = pal["grass"]
    grass = T.mixc(T.ss(g1, 0.35, 0.7), _rgb(T, gl), _rgb(T, gm))
    grass = T.mixc(T.mul(T.ss(g2, 0.55, 0.72), 0.75), grass, _rgb(T, gd))
    grass = T.mixc(T.mul(sunny, 0.5), grass, _rgb(T, gd))                    # sun-dried slopes
    grass = T.mixc(T.mul(T.add(drain, T.mul(shade, 0.5)), 0.6), grass, T.mixc(0.5, _rgb(T, gl), _rgb(T, (0, 0, 0))))
    grass = T.mixc(T.mul(g3, 0.35), grass, T.mixc(0.7, grass, _rgb(T, (0, 0, 0))))
    grass_h = T.mul(g3, 0.6)
    ff = T.mixc(T.ss(T.noise(p, 0.3, 3.0), 0.45, 0.65), _rgb(T, pal["floor"][0]), _rgb(T, pal["floor"][1]))
    al = T.mixc(T.ss(T.noise(p, 0.12, 3.0), 0.4, 0.7), _rgb(T, pal["alpine"][0]), _rgb(T, pal["alpine"][1]))
    vor = T.new("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 3.2, "Randomness": 1.0},
                voronoi_dimensions='3D', feature='F1')
    pebble_h = T.inv(T.m('POWER', T.out(vor, "Distance"), 0.7))
    _, _, vr = T.sep(T.out(vor, "Color"))
    scr = T.mixc(vr, _rgb(T, pal["gravel"][0]), _rgb(T, pal["gravel"][1]))
    scr = T.mixc(T.mul(T.ss(pebble_h, 0.0, 0.35), 0.7), T.mixc(0.6, scr, _rgb(T, (0, 0, 0))), scr)
    rock_c, rock_r, rock_h, rock_d = _rock_preset_node(
        T, preset, p, Convex=convex, Up=nz, Darken=T.mul(cave, 0.7), Joint=A("ae_joint"), Block=A("ae_block"),
        Feature=A("ae_feat"), Height=A("ae_relh"), Carve=carve, Extra=A("ae_extra"))
    if "cap" in preset["rock"]:              # dark slate roof on granite needles (Torres del Paine)
        cz = T.add(T.mul(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.3)), 0.09, 4.0, 0.65), 50.0), 40.0)
        rock_c = T.mixc(T.mul(T.ss(hgt, cz, T.add(cz, 1.5)), preset["rock"]["cap"]), rock_c,
                        T.mixc(T.noise(p, 0.6, 3.0), _rgb(T, (0.03, 0.03, 0.032)), _rgb(T, (0.1, 0.095, 0.09))))
    if "cap_color" in preset["rock"]:        # hard cap stones on the chimneys (mask from the geometry)
        rock_c = T.mixc(T.mul(A("ae_capm"), 0.9), rock_c, T.mixc(T.noise(p, 1.2, 4.0, 0.6),
                        _rgb(T, preset["rock"]["cap_color"]), _rgb(T, tuple(1.4 * v for v in preset["rock"]["cap_color"]))))
    if pal.get("wall_green", 0.0) > 0:       # wet tropics: ferns and grass hold on all but the sheerest rock
        wg = T.add(T.mul(T.ss(nz, -0.05, 0.45), 0.75), T.mul(T.sub(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.35)), 0.16, 5.0, 0.65), 0.5), 1.5))
        wg = T.mul(T.ss(wg, 0.42 - 0.3 * pal["wall_green"], 0.62 - 0.3 * pal["wall_green"]), T.ss(hgt, 3.0, 7.0))
        gc = T.mixc(T.ss(T.noise(p, 0.5, 4.0, 0.6), 0.35, 0.65), T.v('SCALE', _rgb(T, gl), scale=0.6), _rgb(T, gm))
        rock_c = T.mixc(wg, rock_c, gc)
    if preset["gn"]["style"] == 8:           # rope folds bend with the flow: Height carries the position across it
        ln = next(n for n in T.N if n.bl_idname == "ShaderNodeGroup" and n.node_tree and n.node_tree.name == "AE_Rock_lava")
        T.L.new(A("ae_valley"), ln.inputs["Height"])
    # close-up surfaces: stone grain, then what grows on it, then loose stones, sand and floor
    near = _near(T)
    rk, rk_s = preset["surfaces"]["rock"]
    sf = preset["surfaces"]
    rp = p
    if sf.get("follow"):                     # lay the picture along the folded beds instead of level
        px, py, _ = T.sep(p)
        rp = T.xyz(px, py, A("ae_extra"))
    rock_c, rock_fine = _lab_detail(T, rp, rk, rock_c, T.mul(near, rk_s))
    rock_fine = T.mixf(rk_s, 0.5, rock_fine)
    rock_c, rock_fine = _lab_growth(T, p, nz, rock_c, rock_fine, preset, near, shade)
    sc_c, sc_h = _lab_detail(T, p, sf.get("scree", "scree"), scr, near)
    sh_c, sh_h = _lab_detail(T, p, sf.get("shingle", "shingle"), scr, near)
    scr = T.mixc(T.ss(shingle, 0.2, 0.6), sc_c, sh_c)
    scr_fine = T.mixf(T.ss(shingle, 0.2, 0.6), sc_h, sh_h)
    fl = preset["surfaces"]["floor"]
    ff, ff_fine = _lab_detail(T, p, fl, ff, T.mul(near, 0.9 if _LAB[fl]["use"] == "detail" else 0.7))
    # shaded rock gathers moss / algae; splash zone and lichen band from the palette
    rock_c = T.mixc(T.mul(T.mul(shade, T.ss(nz, -0.2, 0.6)), pal.get("moss", 0.35)), rock_c, _rgb(T, (0.05, 0.075, 0.02)))
    bl = T.mul(splash, T.ss(T.noise(p, 0.5, 3.0), 0.25, 0.4))
    rock_c = T.mixc(T.mul(bl, pal.get("splash_strength", 0.85)), rock_c, _rgb(T, pal["splash"]))
    lo_t = 0.56 + (0.5 - pal.get("lichen_cover", 0.5)) * 0.3        # more cover = lower noise threshold
    # discs and crumbs with bare gaps, not flat paint: a fine cell pattern breaks every patch up
    lv = T.new("ShaderNodeTexVoronoi", {"Vector": T.v('ADD', p, T.v('SCALE', T.noise(p, 9.0, 2.0, 0.6, out="Color"), scale=0.09)),
                                        "Scale": 7.0, "Randomness": 1.0}, voronoi_dimensions='3D', feature='F1')
    disc = T.ss(T.sub(T.mul(T.sep(T.out(lv, "Color"))[0], 0.62), T.out(lv, "Distance")), -0.22, -0.12)
    lich = _rgb(T, pal["lichen"])
    if sf.get("orange"):
        lo_c, _, lo_w = _lab(T, p, "lichen_orange")
        disc, lich = T.ss(lo_w, 0.3, 0.5), T.mixc(0.3, lo_c, lich)
    disc = T.mixf(near, 0.8, disc)
    orange = T.mul(T.mul(lichen, T.ss(T.noise(p, 0.7, 4.0, 0.65), T.sub(lo_t, 0.03), lo_t + 0.10)), disc)
    rock_c = T.mixc(T.mul(orange, pal.get("lichen_strength", 0.7)), rock_c, lich)
    if sf.get("tidal"):                      # barnacles, mussels and weed on rock the tide covers
        lvl = T.add(hgt, T.mul(T.snoise(p, 0.35, 3.0, 0.6), 0.9))      # weed and mussels, then barnacles, then black lichen
        td_c, td_h, _ = _lab(T, p, "tidal_low")
        for nm, lo in (("tidal", 0.6), ("tidal_high", 1.7)):
            c2_, h2_, _ = _lab(T, p, nm)
            up_ = T.ss(lvl, lo, lo + 0.45)
            td_c, td_h = T.mixc(up_, td_c, c2_), T.mixf(up_, td_h, h2_)
        td = T.inv(T.ss(lvl, 2.8, 3.8))
        td = T.mul(T.mul(td, T.ss(T.noise(p, 0.7, 3.0, 0.6), 0.3, 0.42)), T.mixf(near, 0.6, 0.95))
        rock_c, rock_fine = T.mixc(td, rock_c, td_c), T.mixf(td, rock_fine, td_h)
    s_n = T.noise(p, 0.15, 3.0, 0.5)
    sand = T.mixc(T.ss(s_n, 0.3, 0.7), _rgb(T, pal["sand"][0]), _rgb(T, pal["sand"][1]))
    ripple = T.new("ShaderNodeTexWave", {"Vector": p, "Scale": 1.1, "Distortion": 4.0, "Detail": 2.0},
                   wave_type='BANDS', bands_direction='X', wave_profile='SAW')
    sand_h = T.add(T.mul(T.out(ripple, "Fac"), 0.25), T.mul(T.noise(p, 6.0, 2.0), 0.3))
    sea_c = T.mixc(T.ss(T.noise(p, 0.08, 3.0), 0.4, 0.7), T.mixc(0.6, sand, _rgb(T, pal["seabed"])),
                   _rgb(T, pal["seabed"]))
    sand, sand_fine = _lab_detail(T, p, sf.get("sand", "sand_ripple" if preset["gn"]["sea_show"] < 0.5 else "sand"), sand, near)
    if sf.get("reef"):                       # coral heads in patches on the sea floor
        rf_c, _, _ = _lab(T, p, "reef")
        sea_c = T.mixc(T.mul(T.ss(T.noise(p, 0.05, 4.0, 0.62), 0.5, 0.58), 0.8), sea_c, rf_c)
    snow_c = T.mixc(T.noise(p, 0.3, 2.0), _rgb(T, (0.8, 0.81, 0.82)), _rgb(T, (0.87, 0.875, 0.88)))
    snow_h = T.noise(p, 0.5, 3.0, 0.5)
    snow_fine = 0.5
    if preset["surfaces"].get("snow"):
        snow_c, snow_fine = _lab_detail(T, p, preset["surfaces"]["snow"], snow_c, T.mul(near, 0.8))

    gr_fine = 0.5
    if sf.get("grass"):
        grass, gr_fine = _lab_detail(T, p, sf["grass"], grass, T.mul(near, 0.9))
    if sf.get("alpine"):
        al, _ = _lab_detail(T, p, sf["alpine"], al, near)
    c = T.mixc(T.mul(forest, 0.9), grass, ff)
    c = T.mixc(alpine, c, al)
    rough = T.mixf(alpine, 0.88, 0.85)
    h = grass_h
    fine = T.mixf(T.mul(forest, 0.9), gr_fine, ff_fine)
    w_scree = hb(T.clamp01(T.add(T.add(scree, T.mul(talus, 0.9)), shingle)), pebble_h)
    c = T.mixc(w_scree, c, scr)
    rough = T.mixf(w_scree, rough, 0.8)
    h = T.mixf(w_scree, h, T.mul(pebble_h, 0.35))
    fine = T.mixf(w_scree, fine, T.add(0.5, T.mul(T.sub(scr_fine, 0.5), 2.4)))
    w_rock = hb(T.mx(cliff, slab), rock_h, 0.6, 0.1)
    c = T.mixc(w_rock, c, rock_c)
    rough = T.mixf(w_rock, rough, rock_r)
    h = T.mixf(w_rock, h, rock_h)
    fine = T.mixf(w_rock, fine, rock_fine)
    w_sand = hb(beach, sand_h, 0.4, 0.15)
    c = T.mixc(w_sand, c, sand)
    rough = T.mixf(w_sand, rough, 0.92)
    h = T.mixf(w_sand, h, sand_h)
    fine = T.mixf(w_sand, fine, sand_fine)
    c = T.mixc(under, c, sea_c)
    ledge_snow = T.mul(T.mul(snow_alt, T.ss(nz, 0.62, 0.85)), cliff)
    w_snow = hb(T.clamp01(T.add(snow, ledge_snow)), snow_h, 0.5, 0.1)
    c = T.mixc(w_snow, c, snow_c)
    rough = T.mixf(w_snow, rough, 0.8)
    h = T.mixf(w_snow, h, snow_h)
    fine = T.mixf(w_snow, fine, snow_fine)
    if preset["gn"].get("glacier", 0.0) > 0:        # snow on the flats, blue ice on steep faces and in crevasses, moraine stripes
        gl_m, cr = A("ae_glacier"), A("ae_crev")
        ice = T.mx(T.mul(T.inv(T.ss(nz, 0.62, 0.88)), 0.9), T.mul(T.ss(T.noise(p, 0.09, 4.0, 0.62), 0.5, 0.64), 0.55))
        ice_c = T.mixc(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 3.0)), 0.5, 4.0, 0.6), _rgb(T, (0.2, 0.44, 0.56)), _rgb(T, (0.55, 0.74, 0.82)))
        ice_c, ice_fine = _lab_detail(T, p, "ice", ice_c, near)
        gc_ = T.mixc(ice, _rgb(T, (0.8, 0.83, 0.86)), ice_c)
        fine = T.mixf(T.mul(ice, gl_m), fine, ice_fine)
        gc_ = T.mixc(T.ss(cr, 0.15, 0.8), gc_, _rgb(T, (0.045, 0.2, 0.33)))
        mor = T.ss(T.add(A("ae_vline"), T.mul(T.snoise(p, 0.15, 3.0, 0.6), 0.025)), 0.80, 0.86)                    # rock carried down the middle
        mor = T.mx(mor, T.mul(T.ss(gl_m, 0.25, 0.5), T.inv(T.ss(gl_m, 0.75, 0.98))))                            # and along the edges
        gc_ = T.mixc(T.mul(mor, T.ss(T.noise(p, 1.3, 4.0, 0.7), 0.38, 0.6)), gc_, scr)
        c = T.mixc(T.ss(gl_m, 0.3, 0.7), c, gc_)
        rough = T.mixf(T.mul(ice, gl_m), rough, 0.3)
    if preset["gn"].get("flow", 0.0) > 0 and preset["gn"].get("steam", 0.0) == 0:    # spray keeps the rock beside a fall dark
        damp = T.mul(T.ss(A("ae_vline"), 0.6, 0.8), T.ss(T.noise(T.v('MULTIPLY', p, (1.0, 1.0, 0.1)), 0.5, 3.0), 0.35, 0.6))
        damp = T.mul(damp, w_rock)
        c = T.mixc(T.mul(damp, 0.55), c, T.v('SCALE', c, scale=0.35))
        rough = T.mixf(damp, rough, 0.3)
    moss = T.mul(T.mul(cave, T.inv(cave)), 3.0 * min(1.0, pal.get("moss", 0.35) / 0.2))      # none in deserts
    c = T.mixc(T.mul(cave, 0.65), c, T.mixc(0.5, c, _rgb(T, (0.012, 0.012, 0.011))))
    c = T.mixc(T.clamp01(T.mul(moss, T.ss(T.noise(p, 0.6, 3.0), 0.45, 0.6))), c, _rgb(T, (0.02, 0.04, 0.01)))
    rough = T.mixf(T.mul(cave, 0.6), rough, 0.35)
    wet_k = T.mul(wet, T.inv(w_snow))
    c = T.mixc(wet_k, c, T.mixc(0.55, c, _rgb(T, (0.0, 0.0, 0.0))))
    rough = T.mixf(wet_k, rough, 0.28)
    macro = T.noise(p, 0.012, 2.0, 0.5)
    c = T.mixc(T.mul(T.m('ABSOLUTE', T.sub(macro, 0.5)), 0.5), c,
               T.mixc(T.ss(macro, 0.4, 0.6), T.mixc(0.5, c, _rgb(T, (0, 0, 0))), T.mixc(0.25, c, _rgb(T, (1, 1, 1)))))

    bump0 = T.new("ShaderNodeBump", {"Strength": 0.5, "Distance": 0.08, "Height": h})
    bump = T.new("ShaderNodeBump", {"Strength": T.mul(near, 0.85), "Distance": 0.06, "Height": fine, "Normal": T.out(bump0)})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "Normal": T.out(bump),
                                              "Subsurface Weight": T.mul(w_snow, 0.25),
                                              "Subsurface Radius": (0.3, 0.45, 0.6), "Subsurface Scale": 0.05})
    out = _hazed(T, bsdf.outputs[0])
    # micro-displacement (Cycles adaptive subdivision): rock pattern on rock, pebbles on gravel
    dsp = T.add(T.mul(rock_d, w_rock), T.mul(T.mul(T.sub(pebble_h, 0.4), 0.35), T.mul(w_scree, T.inv(w_rock))))
    dsp = T.mul(dsp, T.mul(micro, T.inv(w_snow)))
    dn = T.new("ShaderNodeDisplacement", {"Height": dsp, "Midlevel": 0.0, "Scale": 1.0})
    T.L.new(dn.outputs[0], out.inputs["Displacement"])
    m.displacement_method = 'BUMP'       # 'BOTH' + the MicroDisplacement modifier for true close-up displacement
    _layout(m.node_tree)
    return m


def _set_water_volume(nt, absorb, density, scatter, sdensity):
    """Same optics as Volume Absorption (colour, density) + Volume Scatter (colour, density)."""
    for i, c in enumerate(absorb[:3]):
        nt.nodes["AE_WaterAbsorb"].inputs[i].default_value = (1.0 - c) * density
    for i, c in enumerate(scatter[:3]):
        nt.nodes["AE_WaterScatter"].inputs[i].default_value = c * sdensity


def water_material_preset(preset):
    w = preset["water"]
    m = water_material()
    m.name = "AE_Water_" + preset["key"]
    _set_water_volume(m.node_tree, w["absorb"], w["density"], w["scatter"], w["sdensity"])
    return m


def ground_material_preset(preset):
    """Desert floor for dry geologies: the preset's sand and floor colours with wind ripples, out to the horizon."""
    pal = preset["palette"]
    m, T = _new_mat("AE_Ground_" + preset["key"])
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    s1, s2 = pal["sand"]
    c = T.mixc(T.ss(T.noise(p, 0.02, 3.0, 0.55), 0.35, 0.7), _rgb(T, s1), _rgb(T, pal["seabed"]))
    c = T.mixc(T.mul(T.ss(T.noise(p, 0.006, 2.0, 0.5), 0.5, 0.75), 0.5), c, _rgb(T, s2))
    c = T.mixc(T.mul(T.ss(T.noise(p, 0.15, 3.0, 0.6), 0.6, 0.72), 0.35), c, _rgb(T, pal["floor"][0]))
    c, fine = _lab_detail(T, p, "sand_ripple", c, _near(T))
    rip = T.new("ShaderNodeTexWave", {"Vector": p, "Scale": 0.9, "Distortion": 5.0, "Detail": 2.0},
                wave_type='BANDS', bands_direction='X', wave_profile='SIN')
    bump = T.new("ShaderNodeBump", {"Strength": 0.25, "Distance": 0.05, "Height": T.out(rip, "Fac")})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.92, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def rock_asset_material_preset(preset, wet=False):
    name = "AE_Rock_" + preset["key"] + ("_wet" if wet else "")
    m, T = _new_mat(name)
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    geo = T.new("ShaderNodeNewGeometry")
    _, _, nz = T.sep(T.out(geo, "Normal"))
    rnd = _obj_random(T)
    p2 = T.v('ADD', p, T.xyz(T.mul(rnd, 137.0), T.mul(rnd, 59.0), T.mul(rnd, 23.0)))
    _, _, gz = T.sep(T.out(T.new("ShaderNodeTexCoord"), "Generated"))
    feat = preset["gn"]["feature"]
    c, r, h, _ = _rock_preset_node(T, preset, p2, Up=nz, Darken=0.4 if wet else 0.0, Feature=feat, Height=10.0,
                                   Block=rnd, **({"Extra": T.sep(p2)[2]} if preset["gn"]["style"] in (6, 7) else {}))
    near = _near(T)
    rk, rk_s = preset["surfaces"]["rock"]
    c, fine = _lab_detail(T, p2, "rock_bare" if rk in _LAYERED | {"rock_sea", "rock_basalt", "rock_slate", "clay"} else rk, c, T.mul(near, rk_s))
    c, fine = _lab_growth(T, p2, nz, c, fine, preset, near)
    pal = preset["palette"]
    bl = pal.get("boulder_lichen", 0.0)
    if bl > 0:
        # lichen-crusted boulders (Bay of Fires): patches on every face that is not underneath
        lp = T.mul(T.ss(nz, -0.35, 0.2), T.ss(T.noise(p2, 0.9, 4.0, 0.62), 0.5, 0.58))
        lo_c, _, lo_w = _lab(T, p2, "lichen_orange")
        c = T.mixc(T.mul(T.mul(lp, T.ss(lo_w, 0.3, 0.5)), bl), c, T.mixc(0.3, lo_c, _rgb(T, pal["lichen"])))
    else:
        top = T.mul(T.ss(nz, 0.55, 0.9), T.ss(T.noise(p2, 1.5, 3.0), 0.5, 0.62))
        c = T.mixc(T.mul(top, 0.6), c, _rgb(T, pal["grass"][0]))
    c = T.mixc(T.mul(T.inv(T.ss(gz, 0.05, 0.3)), 0.5), c, T.mixc(0.6, c, _rgb(T, (0.02, 0.016, 0.01))))
    if wet:
        c = T.mixc(0.45, c, _rgb(T, (0, 0, 0)))
        r = 0.32
    bump0 = T.new("ShaderNodeBump", {"Strength": 0.6, "Distance": 0.04, "Height": h})
    bump = T.new("ShaderNodeBump", {"Strength": T.mul(near, 0.85), "Distance": 0.05, "Height": fine, "Normal": T.out(bump0)})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def pebble_material_preset(name, dark, light, warm):
    m, T = _new_mat(name)
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    rnd = _obj_random(T)
    c = T.mixc(T.ss(rnd, 0.0, 0.5), _rgb(T, dark), _rgb(T, light))
    c = T.mixc(T.ss(rnd, 0.55, 1.0), c, _rgb(T, warm))
    sp = T.noise(p, 25.0, 2.0, 0.6)
    c = T.mixc(T.mul(T.ss(sp, 0.6, 0.75), 0.3), c, T.mixc(0.5, c, _rgb(T, (1, 1, 1))))
    bump = T.new("ShaderNodeBump", {"Strength": 0.25, "Distance": 0.01, "Height": sp})
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.42, "Normal": T.out(bump)})
    _hazed(T, bsdf.outputs[0])
    _layout(m.node_tree)
    return m


def grass_material_preset(name, lush, mid, dry, root=(0.015, 0.025, 0.008)):
    m = grass_material()
    m.name = name
    rgbs = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeRGB"]
    # order in grass_material: lush tip, mid tip, dry, alpine dry, forest dark, root, translucency tint
    for n, col in zip(rgbs[:3], (lush, mid, dry)):
        n.outputs[0].default_value = (*col, 1.0)
    return m


def flow_materials():
    """Threads of falling water, lava, and the mist and steam they raise. Attributes fs (step) and fid (strand)."""
    out = {}
    for k in ("fall", "drops", "lava", "mist", "steam"):
        old = bpy.data.materials.get("AE_Flow_" + k)
        if old:
            bpy.data.materials.remove(old)
    at = lambda T, n: T.out(T.new("ShaderNodeAttribute", attribute_name=n, attribute_type='GEOMETRY'), "Fac")

    def clock(T):
        """Seconds on the timeline. Water moves by its shader alone, so the landscape is not worked out again."""
        n = T.new("ShaderNodeValue", label="Water Time")
        d = n.outputs[0].driver_add("default_value").driver
        d.type, d.expression = 'SCRIPTED', "frame / 24"
        return n.outputs[0]

    m, T = _new_mat("AE_Flow_fall")
    born = T.sub(clock(T), at(T, "ft"))                      # when this water left its spring: patterns belong to that moment
    fid, wh, veil = at(T, "fid"), at(T, "fwht"), at(T, "fveil")
    # the wide veils would tear in straight cuts: fray them, and let them fade in and out softly
    wp = T.v('SCALE', T.out(T.new("ShaderNodeNewGeometry"), "Position"), scale=_inv_scale(T))
    wx, wy, _ = T.sep(wp)                                    # by birth, not by height: a pattern fixed in space stands still
    fray = T.sub(T.noise(T.xyz(T.mul(wx, 3.0), T.mul(wy, 3.0), T.mul(born, 7.0)), 1.0, 1.0, 0.6), 0.5)
    born = T.add(born, T.mul(fray, T.mixf(veil, 0.06, 0.75)))
    piece = T.noise(T.xyz(T.mul(fid, 3.7), T.mul(born, 5.5), 0.0), 1.0, 1.0, 0.6)         # torn ropes
    bead = T.noise(T.xyz(T.mul(fid, 9.1), T.mul(born, 17.0), 5.0), 1.0, 0.0, 0.5)         # beads inside them
    surge = T.noise(T.xyz(T.mul(at(T, "fgrp"), 5.3), T.mul(born, 2.2), T.mul(at(T, "fside"), 1.6)), 1.0, 1.0, 0.6)   # shared by neighbours: clumps
    body = T.add(T.add(T.mul(piece, 0.55), T.mul(bead, 0.2)), T.mul(T.ss(surge, 0.33, 0.67), 0.42))     # about .58 in the middle
    body = T.add(body, T.mul(T.sub(at(T, "fw"), 0.4), 0.16))                              # fine spray tears first
    lo = T.mixf(wh, 0.22, 0.56)                              # whole at the lip, torn further down
    a = T.ss(body, lo, T.add(lo, T.mixf(veil, T.mixf(wh, 0.2, 0.17), 0.42)))
    g = T.new("ShaderNodeNewGeometry")
    edge = T.m('ABSOLUTE', T.v('DOT_PRODUCT', T.out(g, "Normal"), T.out(g, "Incoming")))
    a = T.mul(T.mul(a, T.ss(edge, 0.05, 0.8)), T.ss(at(T, "fs"), 1.0, 9.0))
    a = T.mul(a, T.mixf(veil, 0.95, T.mixf(wh, 0.22, 0.28)))
    # white water is a cloud of drops: light passes through and comes back from all sides
    d = T.new("ShaderNodeBsdfDiffuse", {"Color": (0.93, 0.95, 0.96, 1.0)})
    t2 = T.new("ShaderNodeBsdfTranslucent", {"Color": (0.93, 0.95, 0.96, 1.0)})
    cloud = T.new("ShaderNodeMixShader", {0: 0.5, 1: d.outputs[0], 2: t2.outputs[0]})
    glass = T.new("ShaderNodeBsdfPrincipled", {"Base Color": (0.42, 0.50, 0.50, 1.0), "Roughness": 0.12, "IOR": 1.33,
                                               "Transmission Weight": 0.6})
    body_sh = T.new("ShaderNodeMixShader", {0: T.ss(wh, 0.02, 0.45), 1: glass.outputs[0], 2: cloud.outputs[0]})
    tr = T.new("ShaderNodeBsdfTransparent")
    mx = T.new("ShaderNodeMixShader", {0: a, 1: tr.outputs[0]})
    o = _hazed(T, body_sh.outputs[0])
    T.L.new(o.inputs["Surface"].links[0].from_socket, mx.inputs[2])
    T.L.new(mx.outputs[0], o.inputs["Surface"])
    out["fall"] = m

    m, T = _new_mat("AE_Flow_drops")
    d = T.new("ShaderNodeBsdfDiffuse", {"Color": (0.93, 0.95, 0.96, 1.0)})
    t2 = T.new("ShaderNodeBsdfTranslucent", {"Color": (0.93, 0.95, 0.96, 1.0)})
    drop = T.new("ShaderNodeMixShader", {0: 0.5, 1: d.outputs[0], 2: t2.outputs[0]})
    beat = T.m('FRACT', T.add(T.mul(clock(T), 1.6), T.out(T.new("ShaderNodeObjectInfo"), "Random")))   # each drop comes and goes
    mx = T.new("ShaderNodeMixShader", {0: T.m('LESS_THAN', beat, 0.45), 1: T.new("ShaderNodeBsdfTransparent").outputs[0]})
    o = _hazed(T, drop.outputs[0])
    T.L.new(o.inputs["Surface"].links[0].from_socket, mx.inputs[2])
    T.L.new(mx.outputs[0], o.inputs["Surface"])
    out["drops"] = m

    m, T = _new_mat("AE_Flow_lava")
    p = T.out(T.new("ShaderNodeTexCoord"), "Object")
    hot = T.noise(T.v('ADD', p, T.xyz(0.0, 0.0, T.mul(at(T, "fid"), 0.7))), 0.7, 5.0, 0.68)
    age = T.ss(at(T, "fs"), 0.0, 130.0)                                  # crust thickens on the way down
    crust = T.ss(T.sub(hot, T.mul(age, 0.10)), 0.40, 0.55)
    e = T.mixc(T.ss(hot, 0.5, 0.72), _rgb(T, (1.0, 0.05, 0.002)), _rgb(T, (1.0, 0.24, 0.015)))
    b = T.new("ShaderNodeBsdfPrincipled", {"Base Color": (0.012, 0.011, 0.011, 1.0), "Roughness": 0.45,
              "Emission Color": e, "Emission Strength": T.mul(crust, 2.6)})
    _hazed(T, b.outputs[0])
    out["lava"] = m

    for k, col, dens in (("mist", (0.97, 0.98, 1.0, 1.0), 0.38), ("steam", (0.95, 0.93, 0.92, 1.0), 0.10)):
        m, T = _new_mat("AE_Flow_" + k)
        inv = _inv_scale(T)
        drift = T.xyz(T.mul(clock(T), -0.5), 0.0, T.mul(clock(T), -0.7))
        g = T.new("ShaderNodeNewGeometry")
        n = T.noise(T.v('ADD', T.v('SCALE', T.out(g, "Position"), scale=inv), drift), 0.4, 2.0, 0.62)
        grid = T.out(T.new("ShaderNodeAttribute", attribute_name="density", attribute_type='GEOMETRY'), "Fac")
        d = T.mul(T.mul(T.ss(grid, 0.0, 1.0), T.ss(n, 0.36, 0.66)), T.mul(inv, dens))
        v = T.new("ShaderNodeVolumeScatter", {"Color": col, "Density": d, "Anisotropy": 0.35})
        o = T.new("ShaderNodeOutputMaterial")
        T.L.new(v.outputs[0], o.inputs["Volume"])
        out[k] = m
    for k, col, al in (("fall", (0.85, 0.9, 0.93), 1.0), ("drops", (0.9, 0.93, 0.95), 1.0), ("lava", (1.0, 0.25, 0.03), 1.0), ("mist", (0.9, 0.9, 0.9), 0.1),
                       ("steam", (0.9, 0.9, 0.9), 0.1)):
        _layout(out[k].node_tree)
        _preview(out[k], col, 0.6, alpha=al)
    return out


def debug_material():
    """View dropdown: 1 Zones, 2 Slope, 3 Height (reads ae_view written by the modifier)."""
    m, T = _new_mat("AE_Debug")

    def A(name):
        return T.out(T.new("ShaderNodeAttribute", attribute_name=name, attribute_type='GEOMETRY'), "Fac")
    view = A("ae_view")
    zones = [("ae_veg", (0.25, 0.6, 0.15)), ("ae_forest", (0.04, 0.28, 0.07)), ("ae_alpine", (0.62, 0.6, 0.3)),
             ("ae_drain", (0.1, 0.45, 0.55)), ("ae_scree", (0.62, 0.45, 0.25)), ("ae_talus", (0.5, 0.36, 0.2)),
             ("ae_slab", (0.95, 0.55, 0.1)), ("ae_cliff", (0.62, 0.16, 0.12)), ("ae_shingle", (0.55, 0.55, 0.55)),
             ("ae_beach", (0.95, 0.85, 0.4)), ("ae_splash", (0.06, 0.06, 0.06)), ("ae_under", (0.1, 0.3, 0.85)),
             ("ae_snow", (0.95, 0.95, 0.97)), ("ae_cave", (0.5, 0.1, 0.7)), ("ae_ledge", (0.1, 0.85, 0.85))]
    c = _rgb(T, (0.3, 0.3, 0.3))
    for nm, col in zones:
        c = T.mixc(T.ss(A(nm), 0.35, 0.65), c, _rgb(T, col))
    # slope ramp
    sl = T.mr(A("ae_slope"), 0.0, 80.0)
    ramp = T.new("ShaderNodeValToRGB")
    T.L.new(sl, ramp.inputs[0])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.1, 0.6, 0.2, 1)
    els[1].position, els[1].color = 1.0, (0.4, 0.05, 0.5, 1)
    for pos, col in ((0.375, (0.95, 0.85, 0.2, 1)), (0.59, (0.85, 0.15, 0.1, 1))):
        e = els.new(pos)
        e.color = col
    # height ramp + 5 m contours + sea-level line
    hh = A("ae_height")
    hr = T.new("ShaderNodeValToRGB")
    T.L.new(T.mr(hh, -15.0, 90.0), hr.inputs[0])
    he = hr.color_ramp.elements
    he[0].position, he[0].color = 0.0, (0.05, 0.15, 0.6, 1)
    he[1].position, he[1].color = 1.0, (0.97, 0.97, 1.0, 1)
    for pos, col in ((0.143, (0.2, 0.75, 0.85, 1)), (0.17, (0.95, 0.85, 0.45, 1)), (0.4, (0.15, 0.55, 0.15, 1)),
                     (0.7, (0.55, 0.45, 0.3, 1))):
        e = he.new(pos)
        e.color = col
    contour = T.inv(T.ss(T.m('ABSOLUTE', T.sub(T.m('FRACT', T.m('DIVIDE', hh, 5.0)), 0.5)), 0.44, 0.5))
    hcol = T.mixc(T.mul(T.inv(contour), 0.6), hr.outputs[0], _rgb(T, (0.05, 0.05, 0.05)))
    out = T.mixc(T.ss(view, 1.5, 1.6), c, ramp.outputs[0])
    out = T.mixc(T.ss(view, 2.5, 2.6), out, hcol)
    bsdf = T.new("ShaderNodeBsdfPrincipled", {"Base Color": out, "Roughness": 0.9,
                                              "Emission Color": out, "Emission Strength": 0.15})
    o = T.new("ShaderNodeOutputMaterial")
    T.L.new(bsdf.outputs[0], o.inputs["Surface"])
    _layout(m.node_tree)
    return m


FOLIAGE = {
    "needles": ([(0.012, 0.024, 0.011), (0.02, 0.034, 0.016), (0.03, 0.04, 0.022)], (0.1, 0.22, 0.04), 0.6, 14.0),
    "needles_hi": ([(0.016, 0.03, 0.018), (0.026, 0.04, 0.024), (0.04, 0.045, 0.026)], (0.1, 0.2, 0.05), 0.6, 14.0),
    "heath": ([(0.035, 0.06, 0.018), (0.06, 0.08, 0.025), (0.09, 0.085, 0.03)], (0.2, 0.3, 0.05), 0.5, 20.0),
    "moss": ([(0.07, 0.11, 0.02), (0.1, 0.13, 0.03), (0.13, 0.13, 0.05)], (0.3, 0.4, 0.05), 0.3, 30.0),
    "broadleaf": ([(0.025, 0.05, 0.015), (0.04, 0.07, 0.02), (0.06, 0.08, 0.025)], (0.2, 0.35, 0.05), 0.55, 9.0),
    "gorse": ([(0.02, 0.04, 0.012), (0.03, 0.05, 0.015), (0.35, 0.28, 0.02)], (0.2, 0.3, 0.05), 0.5, 22.0),
    "tropical": ([(0.03, 0.08, 0.02), (0.06, 0.12, 0.03), (0.09, 0.14, 0.035)], (0.25, 0.45, 0.06), 0.55, 8.0),
    "juniper": ([(0.04, 0.055, 0.04), (0.06, 0.075, 0.05), (0.08, 0.09, 0.06)], (0.15, 0.2, 0.1), 0.5, 16.0),
    "pinyon": ([(0.02, 0.04, 0.02), (0.035, 0.055, 0.03), (0.05, 0.06, 0.035)], (0.12, 0.2, 0.06), 0.55, 14.0),
    "sage": ([(0.11, 0.12, 0.09), (0.15, 0.16, 0.12), (0.19, 0.19, 0.15)], (0.3, 0.32, 0.2), 0.35, 24.0),
}


def _preview(m, color, rough=0.7, alpha=1.0, terrain=None, alpha_attr=None):
    """A light second shader for Blender's realtime engine, and a colour for Solid view.

    The full shaders are hundreds of nodes and use the multiple-scattering sky, which the realtime engine
    either cannot compile (it shows magenta) or takes minutes over. They now feed a Cycles-only output; the
    realtime engine gets a plain Principled shader. For terrain it is coloured from the zone masks."""
    nt = m.node_tree
    T = NT(nt)
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeOutputMaterial":
            n.target = 'CYCLES'
    col = _rgb(T, color)
    if terrain is not None:
        A = lambda name: T.out(T.new("ShaderNodeAttribute", attribute_name=name, attribute_type='GEOMETRY'), "Fac")
        col = _rgb(T, terrain["grass"])
        col = T.mixc(T.ss(A("ae_height"), 0.5, -0.5), col, _rgb(T, terrain["seabed"]))
        col = T.mixc(A("ae_beach"), col, _rgb(T, terrain["sand"]))
        col = T.mixc(T.clamp01(T.add(A("ae_cliff"), T.mul(A("ae_scree"), 0.6))), col, _rgb(T, terrain["rock"]))
        col = T.mixc(A("ae_snow"), col, _rgb(T, (0.85, 0.87, 0.9)))
    b = T.new("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Alpha": alpha})
    if alpha_attr:
        T.L.new(T.mul(T.ss(T.out(T.new("ShaderNodeAttribute", attribute_name=alpha_attr, attribute_type='GEOMETRY'), "Fac"),
                           0.3, 0.9), alpha), b.inputs["Alpha"])
    o = T.new("ShaderNodeOutputMaterial")
    o.target = 'EEVEE'
    T.L.new(b.outputs[0], o.inputs["Surface"])
    m.diffuse_color = (color[0], color[1], color[2], alpha)
    m.roughness = rough
    if alpha < 1.0 and hasattr(m, "surface_render_method"):
        m.surface_render_method = 'BLENDED'


def _bright(c, k=2.2):
    return tuple(min(1.0, v * k) for v in c[:3])


def build_presets():
    """All shared groups + per-preset terrain/water/rock/pebble/grass + foliage + debug materials."""
    scale_group()
    haze_group()
    rock_group_granite()
    rock_group_basalt()
    rock_group_chalk()
    rock_group_sandstone()
    rock_group_karst()
    rock_group_sheet()
    rock_group_strata()
    rock_group_lava()
    from ae_geology import PRESETS
    out = {"terrain": [], "water": [], "ground": [], "rock": {}, "rock_wet": {}, "pebble": {}, "grass": {}, "fol": {}}
    for pr in PRESETS:
        out["terrain"].append(terrain_material_preset(pr))
        out["water"].append(water_material_preset(pr))
        out["ground"].append(ground_material_preset(pr))
        out["rock"][pr["key"]] = rock_asset_material_preset(pr)
        out["rock_wet"][pr["key"]] = rock_asset_material_preset(pr, wet=True)
    out["pebble"] = {
        "granite": pebble_material_preset("AE_Pebble_granite", (0.045, 0.042, 0.04), (0.16, 0.15, 0.13), (0.14, 0.1, 0.07)),
        "basalt": pebble_material_preset("AE_Pebble_basalt", (0.012, 0.012, 0.012), (0.04, 0.04, 0.038), (0.05, 0.045, 0.04)),
        "chalk": pebble_material_preset("AE_Pebble_flint", (0.03, 0.03, 0.035), (0.12, 0.1, 0.08), (0.45, 0.44, 0.4)),
        "sandstone": pebble_material_preset("AE_Pebble_sand", (0.2, 0.09, 0.04), (0.4, 0.22, 0.11), (0.5, 0.4, 0.3)),
        "karst": pebble_material_preset("AE_Pebble_karst", (0.12, 0.12, 0.11), (0.3, 0.29, 0.27), (0.35, 0.28, 0.2)),
    }
    for pr in PRESETS:          # geologies without a hand-made pebble colour take theirs from the rock
        if pr["key"] not in out["pebble"]:
            rk = pr["rock"]
            out["pebble"][pr["key"]] = pebble_material_preset("AE_Pebble_" + pr["key"], rk["dark"], rk["light"], rk["accent"])
    g = {}
    g["iceland"] = grass_material_preset("AE_Grass_iceland", (0.11, 0.14, 0.03), (0.17, 0.17, 0.05), (0.26, 0.21, 0.1))
    g["lush"] = grass_material_preset("AE_Grass_lush", (0.05, 0.11, 0.025), (0.09, 0.15, 0.035), (0.18, 0.17, 0.07))
    g["dry"] = grass_material_preset("AE_Grass_dry", (0.16, 0.14, 0.07), (0.24, 0.2, 0.1), (0.3, 0.25, 0.14))
    g["tropical"] = grass_material_preset("AE_Grass_tropical", (0.05, 0.12, 0.025), (0.08, 0.16, 0.035),
                                          (0.13, 0.16, 0.05))
    g["temperate"] = grass_material()          # created last: grass_material() recycles the name "AE_Grass"
    out["grass"] = g
    for k, (greens, trans, inner, bs) in FOLIAGE.items():
        out["fol"][k] = foliage_material("AE_Fol_" + k, greens, trans, inner_dark=inner, bump_scale=bs)
    out["bark"] = bark_material()
    out["foam"] = foam_material()
    out["debug"] = debug_material()
    # viewport previews and Solid-view colours
    for i, pr in enumerate(PRESETS):
        pal, rk, key = pr["palette"], pr["rock"], pr["key"]
        one = lambda c: c[len(c) // 2] if isinstance(c[0], (tuple, list)) else c      # some palette entries are ramps
        gcol = _bright(one(pal["grass"]), 1.6)
        solid = tuple(0.5 * a + 0.5 * min(1.0, b * 1.4) for a, b in zip(gcol, one(rk["mid"])))   # earthy, for Solid view
        _preview(out["terrain"][i], solid, 0.85, terrain={"grass": gcol, "seabed": one(pal["seabed"]),
                                                          "sand": one(pal["sand"]), "rock": one(rk["mid"])})
        wc = tuple(0.08 + 0.35 * c for c in pr["water"]["absorb"][:3])
        _preview(out["water"][i], wc, 0.08, alpha=0.55)
        _preview(out["ground"][i], one(pal["sand"]), 0.9)
        _preview(out["rock"][key], one(rk["mid"]), 0.8)
        _preview(out["rock_wet"][key], tuple(c * 0.6 for c in one(rk["mid"])[:3]), 0.4)
    for k, col in (("granite", (0.16, 0.15, 0.13)), ("basalt", (0.04, 0.04, 0.038)), ("chalk", (0.12, 0.1, 0.08)),
                   ("sandstone", (0.4, 0.22, 0.11)), ("karst", (0.3, 0.29, 0.27))):
        _preview(out["pebble"][k], col, 0.6)
    for k, col in (("iceland", (0.17, 0.17, 0.05)), ("lush", (0.09, 0.15, 0.035)), ("dry", (0.24, 0.2, 0.1)),
                   ("tropical", (0.08, 0.16, 0.035)), ("temperate", (0.1, 0.16, 0.04))):
        _preview(out["grass"][k], col, 0.8)
    for k, (greens, _t, _i, _b) in FOLIAGE.items():
        _preview(out["fol"][k], _bright(greens[1]), 0.7)
    _preview(out["bark"], (0.1, 0.07, 0.05), 0.9)
    _preview(out["foam"], (0.8, 0.82, 0.84), 0.6, alpha=0.85, alpha_attr="ae_foam")
    return out
