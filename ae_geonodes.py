# SPDX-License-Identifier: GPL-3.0-or-later
"""AutoEnvironment geometry-nodes group.

Pull geometry out of a mesh; the modifier fuses it into one solid (SDF), weathers it, re-meshes it
evenly, classifies every point by height above sea level, slope, convexity and sky cover, writes
those masks as attributes (read by the terrain shader), displaces rock faces, scatters biome
assets and adds a sea with shoreline foam.
"""
import math
import os
import bpy
from ae_nodes import NT, lay_out, subgroup
import ae_geology as GEO
import ae_rockstyles as RS
import ae_landform as LF
import ae_flows as FL
import ae_materials as AM

GROUP_NAME = "AutoEnvironment"
OFFSET_SHRINK = -1.0   # sign of SDF Grid Offset that shrinks a solid


# ------------------------------------------------------------------------------------------
# interface
# ------------------------------------------------------------------------------------------
SPEC = [
    # (panel, name, socket type, default, min, max, description)
    (None, "Geometry", 'NodeSocketGeometry', None, None, None, "The mesh you pull geometry out of"),
    (None, "Geology", 'NodeSocketMenu', None, None, None,
     "Real-world rock and coast type: rock forms, materials, ecology, shoreline and water all follow it"),
    (None, "View", 'NodeSocketMenu', None, None, None,
     "Final look, or colour-coded Zones / Slope / Height to see what the system decided"),
    ("Shape", "Render Voxel Size", 'NodeSocketFloat', 0.4, 0.05, 20.0,
     "Re-mesh resolution in metres for final renders (smaller = more detail, slower)"),
    ("Shape", "Viewport Voxel Size", 'NodeSocketFloat', 1.5, 0.05, 20.0,
     "Re-mesh resolution in metres while editing"),
    ("Shape", "Weathering", 'NodeSocketInt', 4, 0, 30,
     "Rounds every edge (SDF mean filter iterations): blocky extrusions become weathered landforms"),
    ("Shape", "Talus Fill", 'NodeSocketInt', 14, 0, 60,
     "Fills concave corners like debris collecting at cliff bases (SDF fillet iterations)"),
    ("Shape", "Rock Relief", 'NodeSocketFloat', 1.0, 0.0, 5.0,
     "Multiplier on the preset's block / column / flute relief"),
    ("Shape", "Big Forms", 'NodeSocketFloat', 1.0, 0.0, 5.0,
     "Multiplier on bays, spurs, alcoves and gullies on rock faces"),
    ("Shape", "Feature Size", 'NodeSocketFloat', 1.0, 0.1, 10.0,
     "Multiplier on the preset's characteristic size (joint spacing, column width, flint band spacing...)"),
    ("Shape", "Micro Detail", 'NodeSocketFloat', 1.0, 0.0, 5.0,
     "Multiplier on render-time micro-displacement (cracks, column edges, laminae) for close-ups"),
    ("Shape", "Joint Direction", 'NodeSocketFloat', 28.0, -360.0, 360.0,
     "Compass strike of the main joint set (degrees)"),
    ("Shape", "Plan Warp", 'NodeSocketFloat', 4.0, 0.0, 100.0,
     "Bends straight extrusion edges in plan (m) so cliff lines and coasts are never ruler-straight"),
    ("Shape", "Ground Undulation", 'NodeSocketFloat', 0.35, 0.0, 5.0,
     "Gentle relief on flat land so nothing is perfectly flat (m)"),

    ("Landform", "Landform", 'NodeSocketFloat', 1.0, 0.0, 1.0,
     "How far the geology reshapes your blockout into its natural landform: 0 keeps your shape exactly, "
     "1 gives whalebacks, benches, downland, domes or towers. Caves and overhangs you modelled are kept"),
    ("Landform", "Landform Scale", 'NodeSocketFloat', 1.0, 0.2, 5.0,
     "Multiplier on the size of the landform features (hill radius, tower spacing)"),
    ("Landform", "Cave Style", 'NodeSocketFloat', 1.0, 0.0, 1.0,
     "0 keeps your caves and overhangs exactly as modelled; 1 re-cuts them the way this rock forms caves: "
     "granite joint slots, basalt and chalk arches, sandstone alcoves, a karst tidal notch"),
    ("Shape", "Clean Re-mesh", 'NodeSocketBool', True, None, None,
     "Re-mesh the surface after all displacement so faces never overlap, fold or flip. Leave on for renders"),
    ("Silhouette", "Softness", 'NodeSocketFloat', 1.0, 0.0, 3.0,
     "Multiplier on the preset's silhouette softening: tiers become slopes, plateaus downland, crests domes"),
    ("Silhouette", "Soft Radius", 'NodeSocketFloat', 1.0, 0.1, 5.0,
     "Multiplier on the preset's softening radius (bigger = broader slopes and domes)"),
    ("Silhouette", "Thin Feature Protection", 'NodeSocketFloat', 1.0, 0.0, 1.0,
     "Caps carving and silhouette pull at 10% of local thickness per side, so stacks, fins and arches keep their width"),
    ("Sea & Shore", "Sea Level", 'NodeSocketFloat', 0.0, -10000.0, 10000.0,
     "World height of the water line; every zone is measured from here"),
    ("Sea & Shore", "Beach Height", 'NodeSocketFloat', 3.0, 0.0, 100.0,
     "Sand reaches this far above sea level on gentle shores (m)"),
    ("Sea & Shore", "Beach Max Slope", 'NodeSocketFloat', 11.0, 0.0, 60.0,
     "Steeper shores stay rock or grass instead of sand (degrees)"),
    ("Sea & Shore", "Wet Band", 'NodeSocketFloat', 1.5, 0.0, 10.0,
     "Height of the dark wet band above the water (m)"),
    ("Sea & Shore", "Splash Height", 'NodeSocketFloat', 3.0, 0.0, 100.0,
     "Salt-spray zone: bare rock, black lichen and shingle up to this height; plants start above it (m)"),
    ("Sea & Shore", "Wave Notch", 'NodeSocketFloat', 2.0, 0.0, 30.0,
     "Depth of the wave-cut notch where cliffs meet the sea (m)"),
    ("Sea & Shore", "Show Water", 'NodeSocketBool', True, None, None, "Generate the sea"),
    ("Sea & Shore", "Ocean Extent", 'NodeSocketFloat', 14.0, 1.0, 200.0,
     "Sea size as a multiple of the terrain size"),
    ("Sea & Shore", "Foam Width", 'NodeSocketFloat', 2.5, 0.0, 100.0,
     "Width of surf foam along the shore, doubled against cliffs (m)"),

    ("Sea & Shore", "Flows", 'NodeSocketFloat', 1.0, 0.0, 5.0,
     "Waterfalls and streams (Glacial Fjord, Fluted Volcanic Cliffs) or glowing lava (Lava Coast) that run down the "
     "finished terrain: multiplier on the number of springs, 0 = none"),

    ("Slopes", "Scree Angle", 'NodeSocketFloat', 33.0, 0.0, 90.0,
     "Above this slope soil gives way to scree and gravel (degrees)"),
    ("Slopes", "Cliff Angle", 'NodeSocketFloat', 47.0, 0.0, 90.0,
     "Above this slope the surface becomes a rock face (degrees)"),
    ("Slopes", "Macro Smoothing", 'NodeSocketInt', 6, 0, 60,
     "Blurs normals before measuring slope so zones follow landforms, not bumps"),
    ("Slopes", "Transition Noise (deg)", 'NodeSocketFloat', 6.0, 0.0, 30.0,
     "Organic break-up of slope thresholds"),
    ("Slopes", "Transition Noise (m)", 'NodeSocketFloat', 2.5, 0.0, 100.0,
     "Organic break-up of height thresholds"),
    ("Slopes", "Noise Scale", 'NodeSocketFloat', 40.0, 1.0, 5000.0,
     "Size of the break-up pattern (m)"),

    ("Altitude Zones", "Tree Line", 'NodeSocketFloat', 42.0, -1000.0, 10000.0,
     "Height above sea level where forest gives way to alpine meadow (m)"),
    ("Altitude Zones", "Tree Line Fade", 'NodeSocketFloat', 12.0, 0.1, 1000.0,
     "Height over which forest thins out below the tree line (m)"),
    ("Altitude Zones", "Snow Line", 'NodeSocketFloat', 64.0, -1000.0, 10000.0,
     "Height above sea level where snow settles (m)"),
    ("Altitude Zones", "Snow Max Slope", 'NodeSocketFloat', 42.0, 0.0, 90.0,
     "Snow slides off anything steeper (degrees)"),
    ("Altitude Zones", "Forest Coverage", 'NodeSocketFloat', 0.58, 0.0, 1.0,
     "Share of the habitable land covered by forest"),
    ("Altitude Zones", "Forest Patch Size", 'NodeSocketFloat', 45.0, 1.0, 5000.0,
     "Size of forest stands and meadow clearings (m)"),
    ("Altitude Zones", "Cliff Setback", 'NodeSocketFloat', 6.0, 0.0, 100.0,
     "Trees keep this far from rock faces; the strip goes to wind-swept shrubs and grass (m)"),
    ("Altitude Zones", "Cave Depth", 'NodeSocketFloat', 14.0, 1.0, 1000.0,
     "Rock closer than this above a point makes it a cave / overhang (m)"),

    ("Natural Variety", "Sun Side", 'NodeSocketFloat', 180.0, -360.0, 360.0,
     "Compass direction slopes face to get the most sun (180 = south, northern hemisphere)"),
    ("Natural Variety", "Aspect Strength", 'NodeSocketFloat', 0.6, 0.0, 1.0,
     "Sunny slopes: higher snow line, drier ground. Shaded slopes: lower snow, moss, denser forest"),
    ("Natural Variety", "Wind From", 'NodeSocketFloat', 235.0, -360.0, 360.0,
     "Prevailing wind direction (degrees): exposed windward rims lose trees, trees lean downwind"),
    ("Natural Variety", "Wind Strength", 'NodeSocketFloat', 0.6, 0.0, 1.0, ""),
    ("Natural Variety", "Drainage", 'NodeSocketFloat', 0.6, 0.0, 1.0,
     "Water collects in hollows on slopes: damp gullies, lusher plants"),
    ("Scatter", "Show Scatter", 'NodeSocketBool', True, None, None, "Instance trees, rocks, grass"),
    ("Scatter", "Viewport Scatter", 'NodeSocketFloat', 0.15, 0.0, 1.0,
     "Fraction of scatter shown while editing (renders always use 100%)"),
    ("Scatter", "Viewport Ground Cover", 'NodeSocketFloat', 0.0, 0.0, 1.0,
     "Share of grass, pebbles and scree shown in the viewport. On a 250 m island they are several million "
     "triangles, which makes the viewport crawl. Renders always show all of them"),
    ("Scatter", "Seed", 'NodeSocketInt', 0, 0, 100000, "Random seed for every scatter layer"),
    ("Scatter", "Tree Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Shrub Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Grass Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Rock Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Pebble Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Stalactite Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Cliff Rock Density", 'NodeSocketFloat', 1.0, 0.0, 10.0, ""),
    ("Scatter", "Cliff Rock Size", 'NodeSocketFloat', 1.0, 0.1, 10.0, "Scale multiplier for cliff rock meshes"),
    ("Scatter", "Real Plants", 'NodeSocketBool', True, None, None,
     "Render with the detailed plants from plant-lab. Off: simple stand-ins, quicker"),
    ("Scatter", "Real Plants in Viewport", 'NodeSocketBool', False, None, None,
     "Show the detailed plants while editing too. Slow on a laptop: leave it off and trust the render"),

    ("Assets", "Trees Lowland", 'NodeSocketCollection', None, None, None, "Leave empty to use the preset; fill to override"),
    ("Assets", "Trees Highland", 'NodeSocketCollection', None, None, None, "Stunted trees near the tree line"),
    ("Assets", "Shrubs", 'NodeSocketCollection', None, None, None, "Forest edges, alpine, cliff ledges"),
    ("Assets", "Grass", 'NodeSocketCollection', None, None, None, "Meadow, alpine and forest-floor tufts"),
    ("Assets", "Boulders", 'NodeSocketCollection', None, None, None, "Talus at cliff bases, erratics"),
    ("Assets", "Scree", 'NodeSocketCollection', None, None, None, "Small broken rock on steep slopes"),
    ("Assets", "Pebbles", 'NodeSocketCollection', None, None, None, "Beach and shallow seabed"),
    ("Assets", "Stalactites", 'NodeSocketCollection', None, None, None, "Hanging from cave ceilings and overhangs"),
    ("Assets", "Cliff Rocks", 'NodeSocketCollection', None, None, None,
     "Large rock meshes set into cliff faces (swap in photoscanned cliff pieces for hero quality)"),

]


def _build_interface(ng):
    panels = {}
    for panel, name, typ, default, lo, hi, desc in SPEC:
        parent = None
        if panel:
            if panel not in panels:
                panels[panel] = ng.interface.new_panel(panel)
            parent = panels[panel]
        s = ng.interface.new_socket(name, description=desc, in_out='INPUT', socket_type=typ, parent=parent)
        if default is not None and typ != 'NodeSocketMenu':
            s.default_value = default
        if lo is not None and hasattr(s, "min_value"):
            s.min_value = lo
            s.max_value = hi
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')


def _prod(T, conds):
    acc = conds[0]
    for c in conds[1:]:
        acc = T.mul(acc, c)
    return acc


# ------------------------------------------------------------------------------------------
# builder
# ------------------------------------------------------------------------------------------
def build(pdata):
    """Create (or rebuild) the AutoEnvironment group.
    pdata: {"terrain": [mat per preset], "water": [...], "foam": mat, "debug": mat,
            "colls": {slot: [collection per preset]}, "plants": the same for the detailed plants (may be missing)}"""
    old = bpy.data.node_groups.get(GROUP_NAME)
    if old:
        bpy.data.node_groups.remove(old)
    ng = bpy.data.node_groups.new(GROUP_NAME, 'GeometryNodeTree')
    ng.is_modifier = True
    _build_interface(ng)

    T = NT(ng)
    gi = T.new("NodeGroupInput")
    go = T.new("NodeGroupOutput")
    I = lambda name: T.out(gi, name)

    P = T.out(T.new("GeometryNodeInputPosition"))
    is_vp = T.out(T.new("GeometryNodeIsViewport"))
    NP = len(GEO.PRESETS)

    def menu(sock_name, labels):
        ms = T.new("GeometryNodeMenuSwitch", data_type='INT')
        items = list(ms.enum_items)
        for i, lab in enumerate(labels):
            if i < len(items):
                items[i].name = lab
            else:
                ms.enum_items.new(lab)
        T.L.new(I(sock_name), ms.inputs["Menu"])
        for i in range(len(labels)):
            ms.inputs[i + 1].default_value = i
        return ms.outputs[0]

    gidx = menu("Geology", GEO.names())
    vidx = menu("View", ["Final", "Zones", "Slope", "Height"])
    is_final = T.out(T.new("FunctionNodeCompare", {"A": vidx, "B": 0}, data_type='INT', operation='EQUAL'))

    def pick(values, dtype, index=None):
        n = T.new("GeometryNodeIndexSwitch", data_type=dtype)
        while len(n.inputs) - 2 < len(values):
            n.index_switch_items.new()
        T.L.new(index if index is not None else gidx, n.inputs[0])
        for i, v in enumerate(values):
            if isinstance(v, bpy.types.NodeSocket):
                T.L.new(v, n.inputs[i + 1])
            else:
                n.inputs[i + 1].default_value = v
        return n.outputs[0]

    # every per-geology constant, in one group: geology index in, one output per constant
    old_c = bpy.data.node_groups.get("AE_Constants")
    if old_c:
        bpy.data.node_groups.remove(old_c)
    cg = bpy.data.node_groups.new("AE_Constants", 'GeometryNodeTree')
    cg.interface.new_socket("Geology", in_out='INPUT', socket_type='NodeSocketInt')
    ckeys = sorted(GEO.PRESETS[0]["gn"])
    for ck in ckeys:
        cg.interface.new_socket(ck, in_out='OUTPUT', socket_type='NodeSocketInt' if ck == "style" else 'NodeSocketFloat')
    C = NT(cg)
    c_in, c_out = C.new("NodeGroupInput"), C.new("NodeGroupOutput")
    for ck in ckeys:
        vals = [p["gn"][ck] for p in GEO.PRESETS]
        if len(set(vals)) == 1:
            c_out.inputs[ck].default_value = vals[0]
            continue
        sw_ = C.new("GeometryNodeIndexSwitch", data_type='INT' if ck == "style" else 'FLOAT')
        while len(sw_.inputs) - 2 < NP:
            sw_.index_switch_items.new()
        C.L.new(c_in.outputs[0], sw_.inputs[0])
        for i, v in enumerate(vals):
            sw_.inputs[i + 1].default_value = v
        C.L.new(sw_.outputs[0], c_out.inputs[ck])
    lay_out(cg)
    c_node = T.new("GeometryNodeGroup")
    c_node.node_tree = cg
    T.L.new(gidx, c_node.inputs[0])

    def pval(key, dtype='FLOAT'):
        return c_node.outputs[key]

    def matnode(m):
        return T.out(T.new("GeometryNodeInputMaterial", material=m))

    def switch(cond, a_false, b_true, typ='FLOAT'):
        return T.out(T.new("GeometryNodeSwitch", {"Switch": cond, "False": a_false, "True": b_true}, input_type=typ))

    voxel = switch(is_vp, I("Render Voxel Size"), I("Viewport Voxel Size"))
    sea = I("Sea Level")

    # ---------------------------------------------------------------- 1. close the sheet
    src = I("Geometry")
    pwx = T.snoise(P, 1.0 / 32.0, 2.0, 0.5)
    pwy = T.snoise(T.v('ADD', P, (71.3, 13.7, 0.0)), 1.0 / 32.0, 2.0, 0.5)
    _, _, p0z = T.sep(P)
    src = T.out(T.new("GeometryNodeSetPosition", {"Geometry": src,
                "Offset": T.v('SCALE', T.xyz(pwx, pwy, 0.0), scale=I("Plan Warp"))}))
    bb = T.new("GeometryNodeBoundBox", {"Geometry": src})
    bmin, bmax = T.out(bb, "Min"), T.out(bb, "Max")
    minx, miny, minz = T.sep(bmin)
    maxx, maxy, maxz = T.sep(bmax)
    floor_z = T.sub(T.mn(minz, sea), 12.0)

    face_count = T.out(T.new("GeometryNodeInputMeshEdgeNeighbors"), "Face Count")
    boundary = T.out(T.new("FunctionNodeCompare", {"A": face_count, "B": 1},
                           data_type='INT', operation='EQUAL'))
    # An open sheet (a plane, a grid) is closed with a skirt down to a floor, and that skirt is cropped
    # away again later. A closed mesh (a cube, any solid) needs neither: its sides are part of the shape.
    n_open = T.out(T.new("GeometryNodeAttributeStatistic", {"Geometry": src, "Attribute": boundary},
                         data_type='FLOAT', domain='EDGE'), "Sum")
    has_open = T.m('GREATER_THAN', n_open, 0.5)
    _, _, pz = T.sep(P)
    skirt_off = T.xyz(0.0, 0.0, T.sub(floor_z, pz))
    size = T.v('SUBTRACT', bmax, bmin)
    sx, sy, _ = T.sep(size)
    center = T.v('SCALE', T.v('ADD', bmin, bmax), scale=0.5)
    cx, cy, _ = T.sep(center)
    cap_grid = T.new("GeometryNodeMeshGrid", {"Size X": T.add(sx, 60.0), "Size Y": T.add(sy, 60.0),
                                              "Vertices X": 2, "Vertices Y": 2})
    cap_mesh = T.out(T.new("GeometryNodeTransform", {"Geometry": T.out(cap_grid, "Mesh"),
                                                     "Translation": T.xyz(cx, cy, floor_z)}))

    def close_sheet(geo):
        e = T.new("GeometryNodeExtrudeMesh", {"Mesh": geo, "Selection": boundary, "Offset": skirt_off,
                                              "Offset Scale": 1.0}, mode='EDGES')
        j = T.new("GeometryNodeJoinGeometry")
        T.L.new(T.out(e, "Mesh"), j.inputs[0])
        T.L.new(cap_mesh, j.inputs[0])
        return T.out(j)

    closed = close_sheet(src)

    # ---------------------------------------------------------------- 1b. landform reshape
    # The top surface of the blockout is sampled to a height grid, reshaped the way this geology erodes
    # (whalebacks, lava benches, downland behind one sheer wall, domes, separate towers) and rebuilt as a
    # solid. The air under the creator's overhangs and in their caves is cut back out, so caves survive.
    lf = T.mul(pval("macro"), I("Landform"))
    mcell = T.mx(T.mx(T.m('DIVIDE', T.mx(sx, sy), 320.0), 1.0), switch(is_vp, 0.0, T.mul(voxel, 0.75)))
    hg = T.new("GeometryNodeMeshGrid", {"Size X": sx, "Size Y": sy,
                                        "Vertices X": T.add(T.m('CEIL', T.m('DIVIDE', sx, mcell)), 1.0),
                                        "Vertices Y": T.add(T.m('CEIL', T.m('DIVIDE', sy, mcell)), 1.0)})
    hg = T.out(T.new("GeometryNodeTransform", {"Geometry": T.out(hg, "Mesh"), "Translation": T.xyz(cx, cy, 0.0)}))
    gx, gy, _ = T.sep(P)
    hray = T.new("GeometryNodeRaycast", {"Target Geometry": closed,
                                         "Source Position": T.xyz(gx, gy, T.add(maxz, 10.0)),
                                         "Ray Direction": (0.0, 0.0, -1.0),
                                         "Ray Length": T.add(T.sub(maxz, floor_z), 20.0)})
    h_hit = switch(T.out(hray, "Is Hit"), T.add(floor_z, 0.5), T.sep(T.out(hray, "Hit Position"))[2])
    g1 = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": hg, "Name": "ae_h", "Value": h_hit},
                     data_type='FLOAT', domain='POINT'))
    Hn = T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": "ae_h"}, data_type='FLOAT'), "Attribute")
    hrel = T.sub(Hn, sea)
    land_lo = pval("macro_land")
    land = T.m('GREATER_THAN', hrel, land_lo)
    lrad = T.mul(pval("macro_r"), I("Landform Scale"))
    lits = T.mn(T.mx(T.m('CEIL', T.mul(T.m('POWER', T.m('DIVIDE', lrad, mcell), 2.0), 0.625)), 1.0), 700.0)
    # land-only average: hills merge while sea cliffs stay sheer
    b1 = T.out(T.new("GeometryNodeBlurAttribute", {"Value": T.mul(Hn, land), "Iterations": lits}, data_type='FLOAT'))
    b2 = T.out(T.new("GeometryNodeBlurAttribute", {"Value": land, "Iterations": lits}, data_type='FLOAT'))
    Hb = T.m('DIVIDE', b1, T.mx(b2, 0.001))
    # a stack or islet that is small next to the landform radius keeps its own height
    lone = T.ss(b2, 0.12, 0.3)
    jd0 = T.m('RADIANS', I("Joint Direction"))
    lscale = I("Landform Scale")
    # branching valleys running down the slope of the averaged land (steepest descent of the coast-to-summit
    # average, so they cut through sea cliffs too)
    rel = T.mul(T.sub(Hb, sea), pval("gain"))
    gslope = T.out(T.new("GeometryNodeSetPosition", {"Geometry": g1, "Position": T.xyz(gx, gy, b1)}))
    gn = T.v('NORMALIZE', T.out(T.new("GeometryNodeInputNormal"), "Normal"))
    for nm, val in (("ae_dirx", T.sep(gn)[0]), ("ae_diry", T.sep(gn)[1])):
        gslope = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": gslope, "Name": nm, "Value": val},
                             data_type='FLOAT', domain='POINT'))
    g1 = switch(T.m('GREATER_THAN', pval("use_slope"), 0.5), g1, gslope, 'GEOMETRY')
    G = lambda nm: T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": nm}, data_type='FLOAT'), "Attribute")
    dirx, diry = G("ae_dirx"), G("ae_diry")
    steepness = T.m('SQRT', T.madd(dirx, dirx, T.mul(diry, diry)))
    has_g = T.m('GREATER_THAN', pval("gully"), 0.001)
    gv, gv_line = LF.gullies(T, gx, gy, dirx, diry, T.mul(pval("gully_size"), lscale), pval("gully_u"), pval("gully_fine"))
    # flat ground has no downhill direction: use an average depth there, or summits stay behind as needles
    gv = switch(has_g, 0.0, T.mixf(T.ss(steepness, 0.06, 0.3), 0.4, gv))
    rel0 = rel
    rel = T.mul(rel, T.sub(1.0, T.mul(gv, pval("gully"))))
    # layered country: a staircase of cliffs and slopes
    rel = switch(T.m('GREATER_THAN', pval("strata"), 0.01), rel,
                 LF.strata(T, rel, gx, gy, T.mul(T.mx(pval("strata"), 0.5), lscale), pval("strata_cliff")))
    # glaciers: ice fills the valleys to a fair part of their depth, arched across, smooth over the rock steps
    has_ice = T.m('GREATER_THAN', pval("glacier"), 0.001)
    arch_ice = T.mul(T.ss(gv_line, 0.35, 0.95), 0.10)
    rel_ice = T.mul(rel0, T.sub(1.0, T.mul(pval("gully"), T.sub(pval("ice_level"), arch_ice))))
    rel_ice = T.sub(rel_ice, T.mul(T.ss(rel_ice, T.add(pval("ice_min"), 5.0), pval("ice_min")), 40.0))    # the snout ends
    ice_t = switch(has_ice, 0.0, T.mul(T.mx(T.sub(rel_ice, rel), 0.0), T.ss(steepness, 0.05, 0.2)))
    rel = T.add(rel, ice_t)
    # towers and fins stand where the land is high enough, or only on its slopes (hoodoos below a rim)
    zone = T.mul(T.ss(rel, pval("spire_min"), T.add(pval("spire_min"), 7.0)),
                 T.mixf(pval("spire_slope"), 1.0, T.ss(steepness, 0.1, 0.35)))
    sp_size = T.mul(pval("spire_size"), lscale)
    s_de, s_f1, s_r, s_g = LF.spire_cells(T, gx, gy, sp_size)
    has_sp = T.m('GREATER_THAN', pval("spire"), 0.001)
    rel_sp = LF.spires(T, rel, s_de, s_r, pval("spire_base"), pval("spire_gap"), pval("spire_edge"),
                       pval("spire_pow"), pval("spire_vary"), pval("spire_flat"))
    rel = switch(has_sp, rel, T.mixf(T.mul(zone, pval("spire")), rel, rel_sp))
    f_size = T.mul(pval("fin_size"), lscale)
    f_k, f_f, f_w = LF.fin_coords(T, gx, gy, jd0, f_size)
    has_fin = T.m('GREATER_THAN', pval("fin"), 0.001)
    rel_fin = LF.fins(T, rel, f_k, f_f, f_w, f_size, pval("fin_gap"), pval("spire_base"))
    rel = switch(has_fin, rel, T.mixf(T.mul(zone, pval("fin")), rel, rel_fin))
    Hb = T.add(sea, rel)
    # lava-flow benches: heights snap to flow units with steep risers
    unit = T.mx(pval("macro_terrace"), 0.5)
    tq = T.add(T.m('DIVIDE', T.sub(Hb, sea), unit), T.mul(T.snoise(T.xyz(gx, gy, 0.0), 1.0 / 70.0, 2.0, 0.5), 0.2))
    tfl = T.m('FLOOR', tq)
    Ht = T.add(sea, T.mul(unit, T.add(tfl, T.ss(T.sub(tq, tfl), 0.42, 0.58))))
    H2 = switch(T.m('GREATER_THAN', pval("macro_terrace"), 0.01), Hb, Ht)
    # tower karst: drowned corridors split the mass into separate steep-sided towers with domed tops
    tsize = T.mul(pval("macro_tower_size"), I("Landform Scale"))
    twx = T.snoise(T.xyz(gx, gy, 3.7), 1.0 / 38.0, 2.0, 0.5)
    twy = T.snoise(T.xyz(gx, gy, 9.1), 1.0 / 38.0, 2.0, 0.5)
    wp = T.v('SCALE', T.xyz(T.add(gx, T.mul(twx, 7.0)), T.add(gy, T.mul(twy, 7.0)), 0.0),
             scale=T.m('DIVIDE', 1.0, tsize))
    t_de = T.mul(T.voronoi(wp, 1.0, feature='DISTANCE_TO_EDGE'), tsize)
    t_cr = T.sep(T.voronoi(wp, 1.0, feature='F1', out="Color"))[0]
    gap = pval("macro_gap")
    t_mask = T.ss(t_de, gap, T.add(gap, 2.5))
    t_h = T.mul(T.mul(T.mx(T.sub(Hb, sea), 16.0), T.mixf(t_cr, 0.5, 1.3)),
                T.add(0.8, T.mul(T.ss(t_de, gap, T.add(gap, 16.0)), 0.2)))
    Htw = T.add(sea, T.mixf(t_mask, -3.5, t_h))
    H2 = T.mixf(pval("macro_towers"), H2, Htw)
    H2 = T.mixf(lone, Hn, H2)
    Hnew = T.mixf(T.mul(lf, T.ss(hrel, land_lo, T.add(land_lo, 5.0))), Hn, H2)
    # coral: a ring reef and lagoon on the seabed around the land
    has_reef = T.m('GREATER_THAN', pval("reef"), 0.5)
    shore_pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": g1, "Selection": T.m('GREATER_THAN', hrel, 0.0)},
                            domain='POINT'), "Selection")
    land_d = T.out(T.new("GeometryNodeProximity", {"Geometry": shore_pts}, target_element='POINTS'), "Distance")
    h_reef = T.add(sea, T.mixf(T.ss(hrel, -0.6, 0.2), LF.reef(T, hrel, land_d, gx, gy, T.mul(T.mx(pval("reef"), 1.0), lscale)), hrel))
    # the reef sinks to deep water before the edge of the mesh, so its cut side never shows
    rim_d = T.mn(T.sub(T.mul(sx, 0.5), T.m('ABSOLUTE', T.sub(gx, cx))), T.sub(T.mul(sy, 0.5), T.m('ABSOLUTE', T.sub(gy, cy))))
    h_reef = T.mixf(T.mul(T.ss(rim_d, 26.0, 8.0), T.m('LESS_THAN', hrel, 0.0)), h_reef, T.add(sea, T.mn(hrel, -14.0)))
    Hnew = switch(has_reef, Hnew, T.mixf(lf, Hnew, switch(T.m('GREATER_THAN', hrel, 0.0), h_reef, Hnew)))
    g2 = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": g1, "Name": "ae_h2", "Value": Hnew},
                     data_type='FLOAT', domain='POINT'))
    g2 = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": g2, "Name": "ae_gv", "Value": T.mul(gv, lf)},
                     data_type='FLOAT', domain='POINT'))
    g2 = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": g2, "Name": "ae_icet", "Value": T.mul(ice_t, lf)},
                     data_type='FLOAT', domain='POINT'))
    g2 = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": g2, "Name": "ae_gl", "Value":
                     T.mul(T.mul(gv_line, T.ss(steepness, 0.1, 0.25)), lf)}, data_type='FLOAT', domain='POINT'))
    Hn2 = T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": "ae_h2"}, data_type='FLOAT'), "Attribute")
    # ---- caves. Air under the creator's overhangs = (everything below the top surface) - (the blockout).
    # Cave Style re-cuts that air the way this rock forms caves:
    #   slots  : only joint-guided slots of the air stay open (granite zawns, chalk arches)
    #   limit  : air above a height is filled back in (chalk cannot hold a high overhang, karst keeps a tidal notch)
    #   arch   : a morphological opening rounds the roof into an arch (basalt, chalk, sandstone alcoves)
    cstyle = I("Cave Style")
    slot_w = pval("cave_slot")
    slot_sp = T.mx(pval("cave_slot_gap"), 1.0)
    ja = T.m('RADIANS', I("Joint Direction"))
    su = T.add(T.add(T.mul(gx, T.m('COSINE', ja)), T.mul(gy, T.m('SINE', ja))),
               T.mul(T.snoise(T.xyz(gx, gy, 5.3), 1.0 / 30.0, 2.0, 0.5), 3.0))
    sq = T.m('DIVIDE', su, slot_sp)
    sfl = T.m('FLOOR', sq)
    s_rand = T.out(T.new("FunctionNodeRandomValue", {"ID": sfl, "Seed": 11}, data_type='FLOAT'), "Value")
    s_half = T.mul(T.m('DIVIDE', T.add(slot_w, T.mul(T.sub(1.0, cstyle), slot_sp)), slot_sp),
                   T.mixf(s_rand, 0.4, 0.6))
    in_slot = T.m('LESS_THAN', T.m('ABSOLUTE', T.sub(T.sub(sq, sfl), 0.5)), s_half)
    use_slot = T.m('GREATER_THAN', slot_w, 0.01)
    h_top = switch(use_slot, Hn, switch(in_slot, T.add(floor_z, 0.5), Hn))
    top_m = T.out(T.new("GeometryNodeSetPosition", {"Geometry": g2, "Position": T.xyz(gx, gy, h_top)}))
    mac_m = T.out(T.new("GeometryNodeSetPosition", {"Geometry": g2, "Position": T.xyz(gx, gy, Hn2)}))
    s_in = T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": closed, "Voxel Size": voxel, "Band Width": 6}))
    s_top = T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": close_sheet(top_m), "Voxel Size": voxel, "Band Width": 6}))
    s_mac = T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": close_sheet(mac_m), "Voxel Size": voxel, "Band Width": 6}))
    air = T.out(T.new("GeometryNodeSDFGridBoolean", {"Grid 1": s_top, "Grid 2": s_in}, operation='DIFFERENCE'))
    keep = T.add(pval("cave_keep"), T.mul(T.sub(1.0, cstyle), 300.0))
    lim_m = T.out(T.new("GeometryNodeSetPosition", {"Geometry": hg, "Position": T.xyz(gx, gy, T.add(sea, keep))}))
    s_lim = T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": close_sheet(lim_m), "Voxel Size": voxel, "Band Width": 6}))
    isect = T.new("GeometryNodeSDFGridBoolean", operation='INTERSECT')   # intersect reads only the multi-input
    T.L.new(air, isect.inputs["Grid 2"])
    T.L.new(s_lim, isect.inputs["Grid 2"])
    air_lim = T.out(isect)
    air = switch(T.m('LESS_THAN', keep, 250.0), air, air_lim)
    # opening: removes slivers where the height grid and the true walls disagree, and at the preset's
    # arch radius rounds the cave roof
    open_w = T.mx(T.mx(T.mul(mcell, 1.3), T.mul(voxel, 1.6)), T.mul(pval("cave_round"), cstyle))
    air = T.out(T.new("GeometryNodeSDFGridOffset", {"Grid": air, "Distance": T.mul(open_w, OFFSET_SHRINK)}))
    air = T.out(T.new("GeometryNodeSDFGridOffset", {"Grid": air, "Distance": T.mul(open_w, -OFFSET_SHRINK)}))
    s_new = T.out(T.new("GeometryNodeSDFGridBoolean", {"Grid 1": s_mac, "Grid 2": air}, operation='DIFFERENCE'))
    ball = T.out(T.new("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 3}), "Mesh")

    def solids(sel, pos, scale, rot):
        """Ellipsoids at selected grid points, as a volume."""
        pts = T.out(T.new("GeometryNodeMeshToPoints", {"Mesh": g2, "Selection": sel, "Position": pos}), "Points")
        ins = T.out(T.new("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": ball, "Scale": scale,
                                                           "Rotation": rot}))
        ms = T.out(T.new("GeometryNodeRealizeInstances", {"Geometry": ins}))
        return T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": ms, "Voxel Size": voxel, "Band Width": 6})), ms

    AND = lambda *c: T.m('GREATER_THAN', _prod(T, c), 0.5)
    rel2 = T.sub(Hn2, sea)
    # cap stones: a hard slab balanced on each pinnacle (Cappadocia, Bryce)
    cap_r = T.mul(T.mul(pval("cap"), sp_size), T.mixf(s_g, 0.75, 1.25))
    cap_sel = AND(T.m('LESS_THAN', T.mul(s_f1, sp_size), T.mul(mcell, 0.62)), T.m('GREATER_THAN', zone, 0.6),
                  T.m('LESS_THAN', s_r, pval("cap_share")), T.m('GREATER_THAN', s_de, 0.15), T.m('GREATER_THAN', rel2, 7.0))
    s_cap, cap_geo = solids(cap_sel, T.xyz(gx, gy, T.sub(Hn2, T.mul(cap_r, 0.05))),
                   T.xyz(cap_r, T.mul(cap_r, 0.85), T.mul(cap_r, 0.36)), (0.0, 0.0, 0.0))
    uni = T.new("GeometryNodeSDFGridBoolean", operation='UNION')
    T.L.new(s_new, uni.inputs["Grid 2"])
    T.L.new(s_cap, uni.inputs["Grid 2"])
    has_cap = AND(T.m('GREATER_THAN', pval("cap"), 0.001), has_sp)
    s_new = switch(has_cap, s_new, T.out(uni))
    # freestanding arches: windows cut straight through some of the fins
    a_q = T.m('DIVIDE', f_w, 17.0)
    a_k = T.m('FLOOR', a_q)
    a_r, a_g, _ = LF._hash2(T, f_k, a_k, 3.1)

    def leg(sgn):
        """The wall still stands 8 m further along: without two legs the top of an arch would float."""
        off = T.xyz(T.mul(T.m('SINE', jd0), -8.0 * sgn), T.mul(T.m('COSINE', jd0), 8.0 * sgn), 0.0)
        hs = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": g2, "Value": G("ae_h2"),
                         "Sample Position": T.v('ADD', T.xyz(gx, gy, 0.0), off)}, data_type='FLOAT'), "Value")
        return T.m('GREATER_THAN', T.sub(hs, sea), T.mul(rel2, 0.7))

    arch_sel = AND(T.m('LESS_THAN', T.mul(T.m('ABSOLUTE', T.sub(f_f, 0.5)), f_size), T.mul(mcell, 0.55)),
                   T.m('LESS_THAN', T.mul(T.m('ABSOLUTE', T.sub(T.sub(a_q, a_k), 0.5)), 17.0), T.mul(mcell, 0.55)),
                   T.m('LESS_THAN', a_r, pval("arch")), T.m('GREATER_THAN', rel2, 9.0),
                   leg(1.0), leg(-1.0))
    a_h = T.mul(rel2, T.mixf(a_g, 0.42, 0.62))
    s_arch, _ = solids(arch_sel, T.xyz(gx, gy, T.add(sea, T.mul(rel2, 0.22))),
                    T.xyz(T.mul(f_size, 0.75), T.mul(T.mn(a_h, 9.0), 0.62), a_h),
                    T.xyz(0.0, 0.0, jd0))
    s_new = switch(AND(T.m('GREATER_THAN', pval("arch"), 0.001), has_fin), s_new,
                   T.out(T.new("GeometryNodeSDFGridBoolean", {"Grid 1": s_new, "Grid 2": s_arch}, operation='DIFFERENCE')))
    sdf0 = switch(T.m('GREATER_THAN', lf, 0.001), s_in, s_new)

    # ---------------------------------------------------------------- 2. SDF: fuse, weather, re-mesh
    sdf = T.new("GeometryNodeSDFGridFillet", {"Grid": sdf0,
                "Iterations": T.mn(T.add(I("Talus Fill"), pval("talus_add")), 80.0)})    # + debris aprons (mesas)
    sdf = T.new("GeometryNodeSDFGridMean", {"Grid": T.out(sdf), "Width": 2,
                                             "Iterations": T.mx(T.add(I("Weathering"), pval("weather")), 0.0)})
    mesh = T.new("GeometryNodeGridToMesh", {"Grid": T.out(sdf), "Threshold": 0.0, "Adaptivity": 0.0})
    solid_mesh = T.out(mesh)

    # crop away the skirt and the closing slab
    inset = T.add(T.mul(voxel, 3.0), 1.0)

    def crop(geo_in, inset_v):
        inset_v = switch(has_open, -1.0e6, inset_v)       # closed solids keep their sides
        px, py, pz = T.sep(P)
        conds = [
            T.out(T.new("FunctionNodeCompare", {"A": px, "B": T.add(minx, inset_v)}, data_type='FLOAT', operation='LESS_THAN')),
            T.out(T.new("FunctionNodeCompare", {"A": px, "B": T.sub(maxx, inset_v)}, data_type='FLOAT', operation='GREATER_THAN')),
            T.out(T.new("FunctionNodeCompare", {"A": py, "B": T.add(miny, inset_v)}, data_type='FLOAT', operation='LESS_THAN')),
            T.out(T.new("FunctionNodeCompare", {"A": py, "B": T.sub(maxy, inset_v)}, data_type='FLOAT', operation='GREATER_THAN')),
            T.out(T.new("FunctionNodeCompare", {"A": pz, "B": T.sub(T.mn(minz, sea), 4.0)}, data_type='FLOAT', operation='LESS_THAN')),
        ]
        # Where the sheet's edge stands above the sea its closing wall stays, down to 3 m under water: the land ends
        # in a cliff. Without it the rim would hang in the air with a ragged edge.
        deep = switch(has_open, 1.0, T.m('LESS_THAN', pz, T.sub(sea, 3.0)))
        deep = T.out(T.new("FunctionNodeCompare", {"A": deep, "B": 0.5}, data_type='FLOAT', operation='GREATER_THAN'))
        conds[:4] = [T.out(T.new("FunctionNodeBooleanMath", {0: c, 1: deep}, operation='AND')) for c in conds[:4]]
        acc = conds[0]
        for c in conds[1:]:
            acc = T.out(T.new("FunctionNodeBooleanMath", {0: acc, 1: c}, operation='OR'))
        return T.out(T.new("GeometryNodeDeleteGeometry", {"Geometry": geo_in, "Selection": acc}, domain='POINT', mode='ALL'))

    def drop_small_shells(geo_in, min_verts=400):
        """Loose points left by the crop and stray shells are never part of the landscape."""
        isl = T.out(T.new("GeometryNodeInputMeshIsland"), "Island Index")
        acc = T.new("GeometryNodeAccumulateField", {"Value": 1, "Group ID": isl}, data_type='INT', domain='POINT')
        small = T.out(T.new("FunctionNodeCompare", {"A": T.out(acc, "Total"), "B": min_verts}, data_type='INT',
                            operation='LESS_THAN'))
        no_face = T.out(T.new("FunctionNodeCompare", {"A": T.out(T.new("GeometryNodeInputMeshVertexNeighbors"), "Face Count"),
                                                      "B": 0}, data_type='INT', operation='EQUAL'))
        small = T.out(T.new("FunctionNodeBooleanMath", {0: small, 1: no_face}, operation='OR'))
        return T.out(T.new("GeometryNodeDeleteGeometry", {"Geometry": geo_in, "Selection": small}, domain='POINT', mode='ALL'))

    mesh_c = drop_small_shells(crop(solid_mesh, inset))
    mesh = T.new("GeometryNodeSetShadeSmooth", {"Mesh": mesh_c, "Shade Smooth": True})
    terrain0 = T.out(mesh)

    # ---------------------------------------------------------------- 2b. silhouette shaping
    # A heavily smoothed copy of the solid (coarse SDF + mean filter). Each point is pulled toward it by a
    # per-point weight: tiers become slopes, plateaus downland, crests domes - only where the preset (and
    # later a biome mask) asks for it. Sea cliffs and covered rock (caves) can stay sharp.
    soft_vox = T.mx(T.mul(voxel, 4.0), 1.0)
    srad = T.mul(pval("soft_radius"), I("Soft Radius"))
    sit = T.m('MINIMUM', T.m('MAXIMUM', T.m('CEIL', T.m('POWER', T.m('DIVIDE', srad, T.mul(soft_vox, 2.0)), 2.0)), 1.0), 40.0)
    sdf_c = T.new("GeometryNodeMeshToSDFGrid", {"Mesh": solid_mesh, "Voxel Size": soft_vox, "Band Width": 8})
    sdf_c = T.out(T.new("GeometryNodeSDFGridMean", {"Grid": T.out(sdf_c), "Width": 2, "Iterations": sit}))
    soft_mesh = T.out(T.new("GeometryNodeGridToMesh", {"Grid": sdf_c, "Threshold": 0.0, "Adaptivity": 0.0}))
    near_soft = T.out(T.new("GeometryNodeProximity", {"Geometry": soft_mesh}, target_element='FACES'), "Position")
    _, _, pz0 = T.sep(P)
    low_pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": terrain0,
                    "Selection": T.out(T.new("FunctionNodeCompare", {"A": T.sub(pz0, sea), "B": -0.3}, data_type='FLOAT',
                                             operation='LESS_THAN'))}, domain='POINT'), "Selection")
    low_flat = T.out(T.new("GeometryNodeSetPosition", {"Geometry": low_pts,
                       "Position": T.xyz(T.sep(P)[0], T.sep(P)[1], 0.0)}))
    lprox = T.new("GeometryNodeProximity", {"Geometry": low_flat, "Source Position": T.xyz(T.sep(P)[0], T.sep(P)[1], 0.0)},
                  target_element='POINTS')
    sea_d0 = switch(T.out(lprox, "Is Valid"), 1000.0, T.out(lprox, "Distance"))
    coastal = T.inv(T.ss(sea_d0, 12.0, 40.0))
    w_soft = T.mul(T.mixf(coastal, pval("soft_inland"), pval("soft_coast")), I("Softness"))
    _, _, nz0 = T.sep(T.out(T.new("GeometryNodeInputNormal"), "Normal"))
    w_soft = T.mul(w_soft, T.mixf(pval("soft_tops"), 1.0, T.ss(nz0, 0.3, 0.8)))
    N0 = T.out(T.new("GeometryNodeInputNormal"), "Normal")
    cray = T.new("GeometryNodeRaycast", {"Target Geometry": terrain0,
                                         "Source Position": T.v('ADD', P, T.v('SCALE', N0, scale=T.mul(voxel, 2.0))),
                                         "Ray Direction": (0.0, 0.0, 1.0), "Ray Length": I("Cave Depth")})
    w_soft = T.clamp01(T.mul(w_soft, T.inv(T.m('MULTIPLY', T.out(cray, "Is Hit"), 1.0))))
    to_soft = T.v('SUBTRACT', near_soft, P)
    sdist = T.v('LENGTH', to_soft)
    # features much thinner than the radius are only partly softened, and no point moves more than
    # 0.8 x radius: small towers round off instead of collapsing into spikes or surviving untouched
    w_soft = T.mul(w_soft, T.inv(T.mul(T.ss(sdist, T.mul(srad, 0.9), T.mul(srad, 1.8)), 0.7)))
    step = T.mn(T.mul(sdist, w_soft), T.mul(srad, 0.8))
    # thin-feature protection for the pull as well: a point may move inward by at most 10% of the
    # local thickness per side (ray through the solid), so stacks, fins and arches keep their width
    tray0 = T.new("GeometryNodeRaycast", {"Target Geometry": terrain0,
                                          "Source Position": T.v('SUBTRACT', P, T.v('SCALE', N0, scale=0.3)),
                                          "Ray Direction": T.v('SCALE', N0, scale=-1.0), "Ray Length": 80.0})
    thick0 = switch(T.out(tray0, "Is Hit"), 80.0, T.out(tray0, "Hit Distance"))
    inward = T.ss(T.mul(T.v('DOT_PRODUCT', T.v('NORMALIZE', to_soft), N0), -1.0), 0.0, 0.3)
    pull_cap = T.mixf(T.mul(I("Thin Feature Protection"), inward), 1000.0, T.mul(thick0, 0.1))
    step = T.mn(step, pull_cap)
    terrain = T.out(T.new("GeometryNodeSetPosition", {"Geometry": terrain0,
                    "Offset": T.v('SCALE', T.v('NORMALIZE', to_soft), scale=step)}))

    # ---------------------------------------------------------------- 3. measurements
    N_raw = T.out(T.new("GeometryNodeInputNormal"), "Normal")
    nblur = T.new("GeometryNodeBlurAttribute", {"Value": N_raw, "Iterations": I("Macro Smoothing")},
                  data_type='FLOAT_VECTOR')
    N_mac = T.v('NORMALIZE', T.out(nblur))
    _, _, nz = T.sep(N_mac)
    nz_c = T.m('MAXIMUM', T.m('MINIMUM', nz, 1.0), -1.0)
    slope = T.m('DEGREES', T.m('ARCCOSINE', nz_c))
    h = T.sub(pz, sea)
    maxz = T.out(T.new("GeometryNodeAttributeStatistic", {"Geometry": terrain, "Attribute": pz},
                       data_type='FLOAT', domain='POINT'), "Max")
    relh = T.clamp01(T.m('DIVIDE', h, T.mx(T.sub(maxz, sea), 1.0)))

    # natural variety: aspect (sunny vs shaded), wind exposure, drainage hollows
    nx_, ny_, _ = T.sep(N_mac)
    sa = T.m('RADIANS', I("Sun Side"))
    aspect = T.add(T.mul(nx_, T.m('SINE', sa)), T.mul(ny_, T.m('COSINE', sa)))
    sunny = T.mul(T.ss(aspect, 0.05, 0.6), I("Aspect Strength"))
    shaded = T.mul(T.ss(T.mul(aspect, -1.0), 0.05, 0.6), I("Aspect Strength"))
    wa = T.m('RADIANS', I("Wind From"))
    windward = T.add(T.mul(nx_, T.m('SINE', wa)), T.mul(ny_, T.m('COSINE', wa)))
    exposed = T.mul(T.ss(windward, 0.1, 0.6), I("Wind Strength"))

    # convexity: how far a point sits above (+) or below (-) its smoothed neighbourhood
    pblur = T.new("GeometryNodeBlurAttribute", {"Value": P, "Iterations": 10}, data_type='FLOAT_VECTOR')
    convex_m = T.v('DOT_PRODUCT', T.v('SUBTRACT', P, T.out(pblur)), N_mac)
    convex = T.mr(T.m('DIVIDE', convex_m, voxel), -1.2, 1.2, -1.0, 1.0)

    # organic threshold break-up
    nscale = T.m('DIVIDE', 1.0, I("Noise Scale"))
    n_lo = T.snoise(P, nscale, 3.0, 0.55)
    n_hi = T.snoise(P, T.mul(nscale, 4.0), 4.0, 0.6)
    j_deg = T.mul(T.madd(n_hi, 0.35, n_lo), I("Transition Noise (deg)"))
    j_m = T.mul(T.madd(n_hi, 0.3, n_lo), I("Transition Noise (m)"))
    slope_j = T.add(slope, j_deg)

    # cover: is there rock above this point? (caves, overhangs, sea caves)
    ray_src = T.v('ADD', P, T.v('SCALE', N_raw, scale=T.mul(voxel, 2.0)))
    hits = []
    for dvec in ((0.0, 0.0, 1.0), (0.7, 0.0, 0.7), (-0.7, 0.0, 0.7), (0.0, 0.7, 0.7), (0.0, -0.7, 0.7)):
        ray = T.new("GeometryNodeRaycast", {"Target Geometry": terrain, "Source Position": ray_src,
                                            "Ray Direction": dvec, "Ray Length": I("Cave Depth")})
        hits.append(T.m('MULTIPLY', T.out(ray, "Is Hit"), 1.0))
    hit = hits[0]
    enclosed = T.m('DIVIDE', T.add(T.add(T.add(hits[0], hits[1]), T.add(hits[2], hits[3])), hits[4]), 5.0)
    overhang = T.inv(T.ss(nz, -0.45, -0.05))

    # ---------------------------------------------------------------- 4. zone masks
    cliff = T.ss_band(slope_j, T.add(I("Cliff Angle"), pval("cliff_off")), 4.0)
    steep = T.ss_band(slope_j, T.add(I("Scree Angle"), pval("scree_off")), 4.0)
    scree = T.mul(steep, T.inv(cliff))

    under = T.inv(T.ss(h, -0.7, 0.15))
    beach_top = T.add(I("Beach Height"), T.mul(j_m, 0.4))
    beach = T.mul(T.inv(T.ss_band(h, beach_top, 0.6)),
                  T.inv(T.ss_band(slope_j, T.add(I("Beach Max Slope"), pval("beach_off")), 3.0)))
    beach = T.mul(beach, T.ss(h, -1.5, -0.4))
    beach = T.mul(beach, T.inv(T.ss(convex, 0.05, 0.35)))          # sand collects in coves, not on points
    # distance to open water: salt spray (and the splash zone) only reach so far inland
    sea_pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": terrain,
                    "Selection": T.out(T.new("FunctionNodeCompare", {"A": h, "B": -0.3}, data_type='FLOAT',
                                             operation='LESS_THAN'))}, domain='POINT'), "Selection")
    sprox = T.new("GeometryNodeProximity", {"Geometry": sea_pts}, target_element='POINTS')
    sea_dist = switch(T.out(sprox, "Is Valid"), 1000.0, T.out(sprox, "Distance"))
    exposure = T.inv(T.ss(sea_dist, 12.0, 45.0))
    splash_top = T.mul(T.add(T.mul(I("Splash Height"), pval("splash")), T.mul(n_hi, 0.7)), exposure)
    splash = T.mul(T.inv(T.ss(h, T.sub(splash_top, 0.3), T.add(splash_top, 0.3))), T.ss(h, -0.6, 0.3))
    splash = T.mul(splash, pval("sea_show"))                        # no sea: no splash zone or salt lichen
    lband = pval("lichen_band")                                     # height of the lichen band above the splash zone
    lichen = T.mul(T.ss(h, T.add(splash_top, 0.3), T.add(splash_top, 1.2)),
                   T.inv(T.ss(h, T.add(splash_top, lband), T.add(splash_top, T.add(lband, 2.0)))))
    lichen = T.mul(lichen, pval("sea_show"))
    wet_top = T.add(I("Wet Band"), T.mul(n_hi, 0.15))
    wet = T.mul(T.inv(T.ss(h, T.sub(wet_top, 0.2), T.add(wet_top, 0.2))), pval("sea_show"))

    # valley floor mask from the landform stage, read straight down from the height grid
    valley = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": g2, "Value": G("ae_gv"),
                         "Sample Position": T.xyz(T.sep(P)[0], T.sep(P)[1], 0.0)}, data_type='FLOAT'), "Value")
    valley = switch(has_g, 0.0, valley)
    vline = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": g2, "Value": G("ae_gl"),
                        "Sample Position": T.xyz(T.sep(P)[0], T.sep(P)[1], 0.0)}, data_type='FLOAT'), "Value")
    vline = switch(has_g, 0.0, vline)
    snow_line = T.add(T.add(I("Snow Line"), pval("snow_off")), T.mul(j_m, 1.5))
    snow_line = T.add(snow_line, T.mul(T.sub(sunny, shaded), 8.0))
    snow = T.mul(T.ss_band(h, snow_line, 2.0),
                 T.inv(T.ss_band(slope_j, I("Snow Max Slope"), 5.0)))
    icet = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": g2, "Value": G("ae_icet"),
                       "Sample Position": T.xyz(T.sep(P)[0], T.sep(P)[1], 0.0)}, data_type='FLOAT'), "Value")
    glacier = switch(has_ice, 0.0, T.mul(T.ss(icet, 0.25, 0.9), T.ss(h, 0.0, 1.0)))
    snow = T.mx(snow, glacier)
    fall = T.mul(T.mul(T.ss(vline, 0.765, 0.82), T.ss(slope, 40.0, 50.0)), T.mul(T.ss(h, 0.0, 1.0), pval("falls")))
    cap_prox = T.new("GeometryNodeProximity", {"Geometry": cap_geo}, target_element='FACES')
    capm = switch(has_cap, 0.0, T.mul(T.inv(T.ss(T.out(cap_prox, "Distance"), T.mul(voxel, 0.8), T.mul(voxel, 1.8))),
                                      T.m('GREATER_THAN', lf, 0.001)))
    tree_line = T.add(T.add(I("Tree Line"), pval("tree_off")), j_m)
    alpine = T.ss_band(h, tree_line, 3.0)

    # talus / scree aprons at the foot of cliffs (concave, below a cliff)
    cblur = T.new("GeometryNodeBlurAttribute", {"Value": cliff, "Iterations": 24}, data_type='FLOAT')
    talus = T.mul(T.mul(T.clamp01(T.mul(T.out(cblur), 3.0)), T.inv(cliff)),
                  T.inv(T.ss(convex, -0.15, 0.35)))
    talus = T.mul(talus, T.inv(under))

    # caves: covered or overhanging, softened
    cave_raw = T.mx(T.ss(enclosed, 0.5, 0.9), T.mul(overhang, hit))
    cave = T.out(T.new("GeometryNodeBlurAttribute", {"Value": cave_raw, "Iterations": 3}, data_type='FLOAT'))
    cave = T.clamp01(T.mul(cave, 1.3))

    # habitable ground for plants
    veg = T.mul(T.mul(T.inv(cliff), T.inv(T.mul(scree, 0.85))), T.inv(cave))
    veg = T.mul(T.mul(veg, T.inv(snow)), T.inv(beach))
    veg = T.mul(veg, T.ss(h, splash_top, T.add(splash_top, 1.5)))
    veg = T.mul(veg, T.inv(talus))
    # tower karst: plants hold on steep faces too (everything below ~68 degrees that is not cave or snow)
    steep_lim = T.add(60.0, T.mul(pval("steep_veg"), 28.0))
    steep_ok = T.mul(T.mul(T.inv(T.ss_band(slope_j, steep_lim, 3.0)), T.inv(cave)), T.inv(snow))
    patchy = T.ss(T.noise(P, 0.15, 3.0, 0.6), 0.5, 0.62)
    steep_ok = T.mul(steep_ok, T.mixf(T.ss(slope, 65.0, 75.0), 1.0, patchy))
    steep_ok = T.mul(steep_ok, T.ss(h, splash_top, T.add(splash_top, 1.5)))
    veg = T.mx(veg, T.mul(steep_ok, pval("steep_veg")))
    drain = T.mul(T.mul(T.ss(T.mul(convex, -1.0), 0.15, 0.6), T.ss(slope, 6.0, 12.0)), T.inv(T.ss(slope, 40.0, 55.0)))
    drain = T.mul(T.mul(drain, I("Drainage")), T.ss(T.noise(P, 0.05, 2.0), 0.3, 0.5))
    # bare granite slabs on convex gentle ground (exfoliation domes)
    slab = T.mul(T.mul(T.ss(convex, 0.22, 0.5), T.ss(slope, 5.0, 9.0)), T.inv(T.ss(slope, 24.0, 30.0)))
    slab = T.mul(T.mul(slab, T.ss(T.noise(P, 0.05, 3.0, 0.6), 0.45, 0.6)), T.ss(h, splash_top, T.add(splash_top, 1.0)))
    slab = T.clamp01(T.mul(slab, pval("slab")))
    slab = T.mx(slab, capm)                       # cap stones are bare rock on top as well
    # basalt: column-top pavement stepping into the sea instead of a beach (Giant's Causeway)
    pave = T.mul(T.mul(pval("pavement"), T.ss(h, -2.8, -1.8)), T.mul(T.inv(T.ss(h, 3.5, 5.0)),
                                                                   T.inv(T.ss(slope, 22.0, 32.0))))
    slab = T.mx(slab, pave)
    beach = T.mul(beach, T.inv(pave))
    veg = T.mul(veg, T.inv(slab))
    shingle = T.mul(T.mul(splash, T.inv(beach)), T.mul(T.inv(cliff), T.ss(h, -1.2, -0.2)))
    shingle = T.mul(shingle, T.inv(pave))

    # forest stands vs meadow clearings; forests prefer hollows over exposed ridges
    fn = T.noise(P, T.m('DIVIDE', 1.0, I("Forest Patch Size")), 4.0, 0.55)
    fn = T.sub(fn, T.mul(convex, 0.08))
    f_thr = T.sub(1.0, I("Forest Coverage"))
    # threshold the noise at (1 - coverage)
    forest = T.mul(T.ss_band(T.add(fn, T.sub(0.5, f_thr)), 0.5, 0.06), veg)
    clump = T.ss(T.noise(P, 1.0 / 12.0, 2.0, 0.5), 0.28, 0.42)       # gaps inside stands
    forest = T.mul(forest, clump)
    # dry climates: forest retreats from sunny slopes into shade; wind strips exposed convex rims
    dry = pval("dryness")
    forest = T.mul(forest, T.sub(1.0, T.mul(T.mul(dry, sunny), 0.85)))
    forest = T.mul(forest, T.sub(1.0, T.mul(T.mul(exposed, T.ss(convex, -0.1, 0.4)), 0.7)))
    forest = T.clamp01(T.add(forest, T.mul(T.mul(drain, veg), 0.5)))
    tl_fade = I("Tree Line Fade")
    forest_low = T.mul(forest, T.inv(T.ss(h, T.sub(tree_line, tl_fade), T.sub(tree_line, T.mul(tl_fade, 0.25)))))
    forest_low = T.mul(forest_low, T.ss(h, T.add(splash_top, 0.6), T.add(splash_top, 2.0)))
    # exposed coasts: no trees within the preset's distance of the sea
    sea_gap = T.mx(pval("tree_sea_gap"), 0.01)
    forest_low = T.mul(forest_low, T.ss(sea_dist, T.mul(sea_gap, 0.6), sea_gap))
    hi_band = T.mul(T.ss(h, T.sub(tree_line, T.mul(tl_fade, 1.6)), T.sub(tree_line, T.mul(tl_fade, 0.6))),
                    T.inv(T.ss(h, T.sub(tree_line, 0.5), T.add(tree_line, 4.0))))
    forest_wide = T.mul(T.ss_band(T.add(fn, T.sub(0.5, f_thr)), 0.42, 0.08), veg)
    forest_high = T.mul(forest_wide, hi_band)
    forest_high = T.mul(forest_high, T.ss(sea_dist, T.mul(sea_gap, 0.6), sea_gap))
    # distance to the nearest rock face: trees stand back from cliff edges and stay off sea-stack tops
    cliff_pts = T.out(T.new("GeometryNodeSeparateGeometry", {"Geometry": terrain,
                      "Selection": T.out(T.new("FunctionNodeCompare", {"A": cliff, "B": 0.5}, data_type='FLOAT',
                                               operation='GREATER_THAN'))}, domain='POINT'), "Selection")
    prox = T.new("GeometryNodeProximity", {"Geometry": cliff_pts}, target_element='POINTS')
    cliff_dist = switch(T.out(prox, "Is Valid"), 1000.0, T.out(prox, "Distance"))
    setback = T.ss(cliff_dist, T.mul(I("Cliff Setback"), 0.5), T.mul(I("Cliff Setback"), 1.0))
    forest_low = T.mul(forest_low, T.mixf(pval("steep_veg"), setback, 1.0))
    forest_high = T.mul(forest_high, T.ss(cliff_dist, T.mul(I("Cliff Setback"), 0.5), I("Cliff Setback")))
    edge = T.mul(T.inv(T.ss(cliff_dist, 0.5, T.mul(I("Cliff Setback"), 1.5))), veg)
    # wind-clipped krummholz in the rim band
    rim = T.mul(T.ss(cliff_dist, 2.0, 4.0), T.inv(T.ss(cliff_dist, T.mul(I("Cliff Setback"), 0.8),
                                                         T.mul(I("Cliff Setback"), 1.3))))
    forest_high = T.mx(forest_high, T.mul(T.mul(T.mul(rim, veg), T.ss(sea_dist, T.mul(sea_gap, 0.6), sea_gap)),
                                          T.mul(T.ss(T.noise(P, 0.08, 2.0), 0.5, 0.62), 0.7)))
    # trees grow taller away from exposed rims and crests
    tree_scale = T.add(0.55, T.mul(0.45, T.ss(cliff_dist, I("Cliff Setback"), T.mul(I("Cliff Setback"), 3.0))))
    tree_scale = T.mul(tree_scale, T.sub(1.0, T.mul(T.clamp01(convex), 0.35)))
    grass = T.mul(veg, T.inv(T.mul(forest, 0.65)))

    # ---------------------------------------------------------------- 5. store masks
    geo = terrain
    store_list = [
        ("ae_height", h), ("ae_slope", slope), ("ae_convex", convex),
        ("ae_cliff", cliff), ("ae_scree", scree), ("ae_talus", talus),
        ("ae_beach", beach), ("ae_wet", wet), ("ae_under", under),
        ("ae_snow", snow), ("ae_snow_alt", T.ss_band(h, snow_line, 2.0)), ("ae_alpine", alpine), ("ae_cave", cave),
        ("ae_veg", veg), ("ae_forest", forest), ("ae_forest_low", forest_low),
        ("ae_forest_high", forest_high), ("ae_grass", grass), ("ae_ceiling", T.mul(overhang, hit)),
        ("ae_cliff_edge", edge), ("ae_cliff_dist", cliff_dist), ("ae_splash", splash), ("ae_lichen", lichen),
        ("ae_shingle", shingle), ("ae_slab", slab), ("ae_tree_scale", tree_scale), ("ae_sea_dist", sea_dist),
        ("ae_sunny", sunny), ("ae_shade", shaded), ("ae_windward", exposed), ("ae_drain", drain),
        ("ae_pave", pave), ("ae_relh", relh), ("ae_glacier", glacier), ("ae_fall", fall), ("ae_vline", vline), ("ae_valley", valley), ("ae_capm", capm),
    ]
    for name, val in store_list:
        geo = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": name, "Value": val},
                          data_type='FLOAT', domain='POINT'))

    # ---------------------------------------------------------------- 6. displacement (meso detail)
    A = lambda name: T.out(T.new("GeometryNodeInputNamedAttribute", {"Name": name}, data_type='FLOAT'))
    feat = T.mul(pval("feature"), I("Feature Size"))
    jdir = T.m('RADIANS', I("Joint Direction"))
    pstyle = pval("style", 'INT')
    keys = ("rock", "big", "joint", "block", "carve", "extra")

    def style_group(style):
        """Each rock pattern is its own node group."""
        def nodes(S, p_, f_, j_, v_):
            r = style(S, p_, f_, j_, v_)
            return {**r, "n1": r.get("n1", (1.0, 0.0, 0.0))}
        return subgroup(T, "AE_Style_" + style.__name__,
                        [("Position", 'VECTOR', P), ("Feature", 'FLOAT', feat), ("Direction", 'FLOAT', jdir), ("Voxel", 'FLOAT', voxel)],
                        [(k, 'FLOAT') for k in keys] + [("n1", 'VECTOR')], nodes)

    outs = [style_group(style) for style in RS.STYLES]
    sw = lambda key: pick([o[key] for o in outs], 'FLOAT', pstyle)
    rock, big, joint = sw("rock"), sw("big"), sw("joint")
    cell_r, carve, extra = sw("block"), sw("carve"), sw("extra")
    n1 = outs[0]["n1"]
    sp = feat
    rock_w = T.add(A("ae_cliff"), T.add(T.mul(A("ae_scree"), 0.45), T.mul(A("ae_talus"), 0.2)))
    rock_w = T.mx(rock_w, T.mul(A("ae_slab"), 0.35))
    rock_w = T.mul(rock_w, T.inv(T.mul(A("ae_beach"), 1.0)))
    # joints, slots and alcoves belong on steep faces; on whalebacks and domes they fade to smooth slab
    floor_w = pval("slope_rock")          # how much rock pattern stays on gentle slopes (boulder-pile granite: a lot)
    steep_w = T.add(floor_w, T.mul(T.ss(A("ae_slope"), 50.0, 68.0), T.sub(1.0, floor_w)))
    d_rock = T.mul(T.mul(T.mul(rock, rock_w), steep_w), T.mul(pval("relief"), I("Rock Relief")))
    cliff_w = T.ss(A("ae_cliff"), 0.15, 0.85)
    d_rock = T.add(d_rock, T.mul(T.mul(T.mul(big, cliff_w), steep_w), T.mul(pval("big"), I("Big Forms"))))
    # wave-cut notch where rock meets the sea
    notch_band = T.mul(T.ss(h, -1.6, -0.6), T.inv(T.ss(h, 1.8, 3.6)))
    d_rock = T.sub(d_rock, T.mul(T.mul(notch_band, cliff_w), T.mul(I("Wave Notch"), pval("notch"))))
    # protect openings the artist made: near caves, displacement may only carve inward
    cave_near = T.clamp01(T.mul(T.out(T.new("GeometryNodeBlurAttribute", {"Value": A("ae_cave"), "Iterations": 12},
                                            data_type='FLOAT')), 3.0))
    d_rock = T.mixf(cave_near, d_rock, T.mn(d_rock, 0.0))
    d_rock = T.add(d_rock, T.mul(T.mul(A("ae_pave"), T.sub(cell_r, 0.5)), 0.8))
    # thin-feature protection: never carve more than 10% of the local rock thickness per side
    tray = T.new("GeometryNodeRaycast", {"Target Geometry": terrain,
                                         "Source Position": T.v('SUBTRACT', P, T.v('SCALE', N_mac, scale=0.3)),
                                         "Ray Direction": T.v('SCALE', N_mac, scale=-1.0), "Ray Length": 80.0})
    thick = switch(T.out(tray, "Is Hit"), 80.0, T.out(tray, "Hit Distance"))
    cap = T.mixf(I("Thin Feature Protection"), 1000.0, T.mul(thick, 0.1))
    d_rock = T.mx(d_rock, T.mul(cap, -1.0))
    ground = T.mul(T.snoise(P, 0.06, 3.0, 0.5), I("Ground Undulation"))
    ground = T.add(ground, T.mul(T.snoise(P, 0.016, 2.0, 0.5), T.mul(I("Ground Undulation"), 4.0)))
    ground = T.mul(ground, T.inv(rock_w))
    ground = T.mul(ground, T.ss(h, 0.3, 2.0))       # keep beaches and the water line smooth
    ground = T.sub(ground, T.mul(A("ae_drain"), 0.6))  # drainage hollows deepen into shallow gullies
    # crevasses open across the flow, so they follow the height lines; deeper where the ice is steep
    cq = T.add(T.m('DIVIDE', h, 1.7), T.mul(T.snoise(P, 0.07, 3.0, 0.55), 1.5))
    cf = T.m('FRACT', cq)
    crev = T.inv(T.ss(T.mn(cf, T.sub(1.0, cf)), 0.05, 0.22))
    crev = T.mul(crev, T.mx(T.ss(T.noise(P, 0.05, 2.0, 0.5), 0.46, 0.58), T.ss(A("ae_slope"), 26.0, 40.0)))
    crev = T.mul(crev, T.ss(A("ae_glacier"), 0.6, 0.95))
    ground = T.sub(T.mul(ground, T.inv(T.mul(A("ae_glacier"), 0.7))), T.mul(crev, 3.2))
    d_rock = T.mul(d_rock, T.inv(A("ae_glacier")))
    disp = T.add(d_rock, ground)
    jfloor = T.mx(0.15, floor_w)
    for nm, val in (("ae_crev", crev), ("ae_joint", T.mul(joint, T.add(jfloor, T.mul(T.ss(A("ae_slope"), 45.0, 62.0), T.sub(1.0, jfloor))))), ("ae_block", cell_r), ("ae_carve", T.mul(carve, rock_w)),
                    ("ae_cave_near", cave_near), ("ae_extra", extra), ("ae_feat", feat), ("ae_jdir", jdir),
                    ("ae_micro", T.mul(pval("micro"), I("Micro Detail"))), ("ae_view", vidx)):
        geo = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": nm, "Value": val},
                          data_type='FLOAT', domain='POINT'))
    geo = T.out(T.new("GeometryNodeSetPosition", {"Geometry": geo, "Offset": T.v('SCALE', N_mac, scale=disp)}))

    # ---------------------------------------------------------------- 6b. clean re-mesh
    # Moving points (silhouette pull, rock relief, wave notch) can push faces through each other: folds,
    # overlaps and flipped normals that render as black cracks and torn edges. The displaced surface is
    # closed, converted back to a volume and meshed once more. An isosurface cannot cross itself, so the
    # result has no overlapping geometry; every mask is carried over from the old surface.
    moved = geo
    closed_moved = close_sheet(moved)
    sdf_f = T.out(T.new("GeometryNodeMeshToSDFGrid", {"Mesh": closed_moved, "Voxel Size": voxel, "Band Width": 3}))
    # close, then open, by under one voxel: gaps and blades thinner than the mesh can represent (two
    # surfaces meeting inside one voxel) are sealed or removed instead of meshing as knife creases
    pinch = T.mul(voxel, 0.75)
    for sgn in (-1.0, 1.0, 1.0, -1.0):
        sdf_f = T.out(T.new("GeometryNodeSDFGridOffset", {"Grid": sdf_f, "Distance": T.mul(pinch, sgn * OFFSET_SHRINK)}))
    clean_raw = T.out(T.new("GeometryNodeGridToMesh", {"Grid": sdf_f, "Threshold": 0.0, "Adaptivity": 0.0}))
    # zero-area faces from the mesher are welded away
    clean = T.out(T.new("GeometryNodeMergeByDistance", {"Geometry": clean_raw, "Distance": T.mul(voxel, 0.02)}))
    clean = drop_small_shells(crop(clean, T.add(inset, T.add(T.mul(voxel, 3.0), 0.6))))
    carried = [n for n, _ in store_list] + ["ae_crev", "ae_joint", "ae_block", "ae_carve", "ae_cave_near", "ae_extra", "ae_feat",
                                             "ae_jdir", "ae_micro", "ae_view"]
    for nm in carried:
        val = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": moved, "Value": A(nm)}, data_type='FLOAT'), "Value")
        clean = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": clean, "Name": nm, "Value": val},
                            data_type='FLOAT', domain='POINT'))
    clean = T.out(T.new("GeometryNodeSetShadeSmooth", {"Mesh": clean, "Shade Smooth": True}))
    geo = switch(I("Clean Re-mesh"), moved, clean, 'GEOMETRY')

    # ledges on cliffs where plants and snow can hold (measured on the displaced surface)
    N_fin = T.out(T.new("GeometryNodeInputNormal"), "Normal")
    _, _, fz = T.sep(N_fin)
    ledge = T.mul(T.ss(A("ae_cliff"), 0.3, 0.7), T.ss(fz, 0.72, 0.9))
    ledge = T.mul(ledge, T.inv(A("ae_cave")))
    geo = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": "ae_ledge", "Value": ledge},
                      data_type='FLOAT', domain='POINT'))
    tmat = pick(pdata["terrain"], 'MATERIAL')
    tmat = switch(is_final, matnode(pdata["debug"]), tmat, 'MATERIAL')
    geo = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": geo, "Material": tmat}))
    terrain_final = geo

    # ---------------------------------------------------------------- 7. scatter
    vp_scale = switch(is_vp, 1.0, I("Viewport Scatter"))
    seed = I("Seed")
    layers = []
    real = switch(is_vp, I("Real Plants"), I("Real Plants in Viewport"), 'BOOLEAN') if pdata.get("plants") else None

    def scatter(field, coll, density, method, dist_min, scale_lo, scale_hi, align, sink, salt,
                scale_pow=1.0, tilt=0.0, upright_axis=None, sel_thr=0.02, scale_mul=None, x_axis=None,
                pkey=None, lean=0.0, ground_cover=False):
        dens = T.mul(density, vp_scale)
        if ground_cover:
            dens = T.mul(dens, switch(is_vp, 1.0, I("Viewport Ground Cover")))
        if pkey:
            dens = T.mul(dens, pval(pkey))
        sel = T.out(T.new("FunctionNodeCompare", {"A": field, "B": sel_thr}, data_type='FLOAT',
                          operation='GREATER_THAN'))
        if method == 'POISSON':
            d = T.new("GeometryNodeDistributePointsOnFaces",
                      {"Mesh": terrain_final, "Selection": sel, "Distance Min": dist_min,
                       "Density Max": dens, "Density Factor": field, "Seed": T.add(seed, salt)},
                      distribute_method='POISSON')
        else:
            d = T.new("GeometryNodeDistributePointsOnFaces",
                      {"Mesh": terrain_final, "Selection": sel, "Density": T.mul(dens, field),
                       "Seed": T.add(seed, salt)}, distribute_method='RANDOM')
        pts, nrm = T.out(d, "Points"), T.out(d, "Normal")
        yaw = T.out(T.new("FunctionNodeRandomValue", {"Min": 0.0, "Max": 6.2832, "Seed": salt + 11},
                          data_type='FLOAT'))
        tx = T.out(T.new("FunctionNodeRandomValue", {"Min": -tilt, "Max": tilt, "Seed": salt + 12}, data_type='FLOAT'))
        ty = T.out(T.new("FunctionNodeRandomValue", {"Min": -tilt, "Max": tilt, "Seed": salt + 13}, data_type='FLOAT'))
        rot = T.out(T.new("FunctionNodeEulerToRotation", {"Euler": T.xyz(tx, ty, yaw)}))
        if align > 0:
            rot = T.out(T.new("FunctionNodeAlignRotationToVector",
                              {"Rotation": rot, "Factor": align, "Vector": nrm}, axis='Z', pivot_axis='AUTO'))
        if x_axis is not None:
            rot = T.out(T.new("FunctionNodeAlignRotationToVector",
                              {"Rotation": rot, "Factor": 1.0, "Vector": x_axis}, axis='X', pivot_axis='Z'))
        if lean:
            down = T.xyz(T.mul(T.m('SINE', wa), -0.3), T.mul(T.m('COSINE', wa), -0.3), 1.0)
            rot = T.out(T.new("FunctionNodeAlignRotationToVector",
                              {"Rotation": rot, "Factor": T.mul(I("Wind Strength"), lean), "Vector": down},
                              axis='Z', pivot_axis='AUTO'))
        r = T.out(T.new("FunctionNodeRandomValue", {"Min": 0.0, "Max": 1.0, "Seed": salt + 14}, data_type='FLOAT'))
        if scale_pow != 1.0:
            r = T.m('POWER', r, scale_pow)
        sc = T.mr(r, 0.0, 1.0, scale_lo, scale_hi, clamp=False)
        if scale_mul is not None:
            sc = T.mul(sc, scale_mul)
        idx = T.out(T.new("FunctionNodeRandomValue", {"Min": 0, "Max": 9999, "Seed": salt + 15}, data_type='INT'))
        ci_p = T.out(T.new("GeometryNodeCollectionInfo", {"Collection": pick(pdata["colls"][coll], 'COLLECTION'),
                     "Separate Children": True, "Reset Children": True}, transform_space='ORIGINAL'))
        ci_o = T.out(T.new("GeometryNodeCollectionInfo", {"Collection": I(coll), "Separate Children": True,
                                                          "Reset Children": True}, transform_space='ORIGINAL'))
        if real is not None and coll in pdata["plants"]:
            ci_r = T.out(T.new("GeometryNodeCollectionInfo", {"Collection": pick(pdata["plants"][coll], 'COLLECTION'),
                         "Separate Children": True, "Reset Children": True}, transform_space='ORIGINAL'))
            ci_p = switch(real, ci_p, ci_r, 'GEOMETRY')
        cnt = T.out(T.new("GeometryNodeAttributeDomainSize", {"Geometry": ci_o}, component='INSTANCES'),
                    "Instance Count")
        use_o = T.out(T.new("FunctionNodeCompare", {"A": cnt, "B": 0}, data_type='INT', operation='GREATER_THAN'))
        ci = switch(use_o, ci_p, ci_o, 'GEOMETRY')
        inst = T.new("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": ci, "Pick Instance": True,
                                                       "Instance Index": idx, "Rotation": rot, "Scale": sc})
        out = T.out(inst)
        if real is not None and coll in pdata["plants"]:       # no two plants quite the same colour (their shaders read "tone")
            tn = T.out(T.new("FunctionNodeRandomValue", {"Min": 0.72, "Max": 1.12, "Seed": salt + 16}, data_type='FLOAT'))
            ty_ = T.out(T.new("FunctionNodeRandomValue", {"Min": 0.92, "Max": 1.12, "Seed": salt + 17}, data_type='FLOAT'))
            out = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": out, "Name": "tone",
                              "Value": T.xyz(T.mul(tn, ty_), tn, T.mul(tn, 0.92))}, data_type='FLOAT_VECTOR', domain='INSTANCE'))
        if sink:
            out = T.out(T.new("GeometryNodeTranslateInstances", {"Instances": out, "Translation": (0.0, 0.0, -sink),
                                                                 "Local Space": True}))
        layers.append(out)

    Af = A
    scatter(Af("ae_forest_low"), "Trees Lowland", T.mul(I("Tree Density"), 0.12), 'POISSON', 2.6,
            0.6, 1.2, 0.0, 0.35, 101, tilt=0.05, scale_mul=Af("ae_tree_scale"), pkey="trees", lean=0.35)
    scatter(Af("ae_forest_high"), "Trees Highland", T.mul(I("Tree Density"), 0.06), 'POISSON', 2.2,
            0.45, 1.0, 0.0, 0.3, 202, tilt=0.08, scale_mul=T.add(0.5, T.mul(Af("ae_tree_scale"), 0.5)),
            pkey="trees_high", lean=0.5)
    fringe = T.mul(T.mul(T.ss(Af("ae_forest"), 0.02, 0.3), T.inv(T.ss(Af("ae_forest"), 0.5, 0.95))), Af("ae_veg"))
    shrub_f = T.add(T.add(T.mul(fringe, 0.9), T.mul(T.mul(Af("ae_alpine"), Af("ae_veg")), 0.25)),
                    T.add(T.mul(Af("ae_ledge"), 0.5), T.mul(Af("ae_forest"), 0.12)))
    shrub_f = T.add(shrub_f, T.add(T.mul(Af("ae_cliff_edge"), 0.6), T.mul(Af("ae_drain"), 0.6)))
    scatter(T.clamp01(shrub_f), "Shrubs", T.mul(I("Shrub Density"), 0.12), 'POISSON', 1.4,
            0.5, 1.25, 0.35, 0.15, 303, pkey="shrubs", lean=0.2,
            scale_mul=pval("shrub_scale") if real is None else switch(real, pval("shrub_scale"), 1.0, 'FLOAT'))
    grass_f = T.add(T.mul(Af("ae_grass"), T.inv(T.mul(Af("ae_alpine"), 0.45))), T.mul(Af("ae_ledge"), 0.7))
    grass_f = T.mul(grass_f, T.inv(T.ss(Af("ae_slope"), 50.0, 60.0)))   # tufts on walls read as specks of dirt
    scatter(T.clamp01(grass_f), "Grass", T.mul(I("Grass Density"), 8.0), 'RANDOM', 0.0,
            0.55, 1.35, 0.65, 0.03, 404, tilt=0.12, pkey="grass", ground_cover=True)
    boulder_f = T.add(T.mul(Af("ae_talus"), 0.9), T.add(T.mul(Af("ae_scree"), 0.25), T.mul(Af("ae_veg"), 0.015)))
    boulder_f = T.add(boulder_f, T.add(T.mul(Af("ae_beach"), 0.04), T.mul(Af("ae_shingle"), 0.35)))
    # shore boulders: giant corestones standing on the sand and in the shallows (Seychelles, Bay of Fires)
    sb = pval("shore_boulders")
    boulder_f = T.add(boulder_f, T.mul(sb, T.add(Af("ae_beach"), T.mul(Af("ae_under"), T.ss(Af("ae_height"), -3.0, -1.0)))))
    scatter(T.clamp01(boulder_f), "Boulders", T.mul(I("Rock Density"), 0.09), 'POISSON', T.add(1.3, T.mul(sb, 4.0)),
            0.35, 2.8, 0.6, 0.3, 505, scale_pow=2.2, tilt=0.6, pkey="boulders",
            scale_mul=T.add(1.0, T.mul(T.mul(sb, 5.0), T.clamp01(T.add(Af("ae_beach"), T.add(Af("ae_under"), Af("ae_shingle")))))))
    scree_f = T.mul(T.add(Af("ae_scree"), T.mul(Af("ae_talus"), 0.8)), T.inv(Af("ae_cave")))
    scatter(T.clamp01(scree_f), "Scree", T.mul(I("Rock Density"), 1.6), 'RANDOM', 0.0,
            0.12, 0.55, 0.85, 0.05, 606, scale_pow=1.8, tilt=0.5, pkey="boulders", ground_cover=True)
    shore = T.mul(T.inv(T.ss(Af("ae_height"), 0.6, 1.8)), T.ss(Af("ae_height"), -1.6, -0.6))
    peb_f = T.clamp01(T.add(T.mul(shore, T.inv(Af("ae_cliff"))), T.mul(Af("ae_shingle"), 1.5)))
    scatter(peb_f, "Pebbles", T.mul(I("Pebble Density"), 3.0), 'RANDOM', 0.0,
            0.05, 0.2, 0.9, 0.015, 707, scale_pow=1.5, tilt=0.3, pkey="pebbles", ground_cover=True)
    cr_f = T.mul(T.add(Af("ae_ledge"), T.mul(Af("ae_talus"), 0.25)), T.inv(Af("ae_cave_near")))
    cr_lo = T.mul(I("Cliff Rock Size"), T.mul(sp, 0.3))
    cr_hi = T.mul(I("Cliff Rock Size"), T.mul(sp, 0.85))
    scatter(cr_f, "Cliff Rocks", T.mul(I("Cliff Rock Density"), 0.035), 'POISSON', 3.0,
            cr_lo, cr_hi, 1.0, 0.0, 909, scale_pow=1.6, tilt=0.07, x_axis=n1, pkey="cliffrocks")
    scatter(Af("ae_ceiling"), "Stalactites", T.mul(I("Stalactite Density"), 0.9), 'POISSON', 0.55,
            0.2, 0.9, 0.0, -0.08, 808, scale_pow=2.0, tilt=0.06, pkey="stalactites")

    # ---------------------------------------------------------------- 7b. waterfalls and lava
    n_flow = T.mul(I("Flows"), pval("flow"))
    has_flow = T.m('GREATER_THAN', T.mul(n_flow, T.mul(1.0, is_final)), 0.001)
    spring = T.mul(T.ss(Af("ae_vline"), pval("spring_v"), T.add(pval("spring_v"), 0.1)),
                   T.mul(T.ss(Af("ae_relh"), pval("spring_lo"), T.add(pval("spring_lo"), 0.08)),
                         T.inv(T.ss(Af("ae_relh"), 0.86, 0.95))))
    spring = T.mul(spring, T.inv(Af("ae_cave")))
    tubes, flow_sea, trail = FL.trace(T, pval, switch, terrain_final, spring, sea, voxel, seed, n_flow)
    fm = AM.flow_materials()
    is_lava = T.m('GREATER_THAN', pval("steam"), 0.001)
    tubes = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": tubes, "Material":
                  switch(is_lava, matnode(fm["fall"]), matnode(fm["lava"]), 'MATERIAL')}))
    puffs = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": FL.mist(T, pval, trail, sea, seed), "Material":
                  switch(is_lava, matnode(fm["mist"]), matnode(fm["steam"]), 'MATERIAL')}))
    drops = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": FL.splash(T, pval, trail, sea), "Material": matnode(fm["drops"])}))
    puffs = switch(is_vp, puffs, None, 'GEOMETRY')
    drops = switch(is_vp, drops, None, 'GEOMETRY')
    fj = T.new("GeometryNodeJoinGeometry")
    T.L.new(drops, fj.inputs[0])
    T.L.new(tubes, fj.inputs[0])
    T.L.new(puffs, fj.inputs[0])
    layers.append(switch(has_flow, None, T.out(fj), 'GEOMETRY'))
    flow_sea = switch(has_flow, None, flow_sea, 'GEOMETRY')

    scat_join = T.new("GeometryNodeJoinGeometry")
    for lay in reversed(layers):
        T.L.new(lay, scat_join.inputs[0])
    show_s = T.out(T.new("FunctionNodeBooleanMath", {0: I("Show Scatter"), 1: is_final}, operation='AND'))
    scat = switch(show_s, None, T.out(scat_join), 'GEOMETRY')

    # ---------------------------------------------------------------- 8. sea + shoreline foam
    ext_sz = T.mul(T.mx(sx, sy), I("Ocean Extent"))
    depth = T.add(T.sub(sea, minz), 60.0)
    box = T.new("GeometryNodeMeshCube", {"Size": T.xyz(ext_sz, ext_sz, depth), "Vertices X": 2,
                                         "Vertices Y": 2, "Vertices Z": 2})
    box = T.new("GeometryNodeTransform", {"Geometry": T.out(box, "Mesh"),
                                          "Translation": T.xyz(cx, cy, T.sub(sea, T.mul(depth, 0.5)))})
    water = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": T.out(box), "Material": pick(pdata["water"], 'MATERIAL')}))

    fres = T.mul(voxel, 2.5)
    fgrid = T.new("GeometryNodeMeshGrid", {"Size X": sx, "Size Y": sy,
                                           "Vertices X": T.m('FLOOR', T.add(T.m('DIVIDE', sx, fres), 2.0)),
                                           "Vertices Y": T.m('FLOOR', T.add(T.m('DIVIDE', sy, fres), 2.0))})
    fgrid = T.out(T.new("GeometryNodeTransform", {"Geometry": T.out(fgrid, "Mesh"),
                                                  "Translation": T.xyz(cx, cy, T.add(sea, 0.03))}))
    fprox = T.new("GeometryNodeProximity", {"Geometry": terrain_final}, target_element='FACES')
    fdist = T.out(fprox, "Distance")
    near_cliff = T.out(T.new("GeometryNodeSampleNearestSurface", {"Mesh": terrain_final, "Value": A("ae_cliff")},
                             data_type='FLOAT'), "Value")
    fw = T.mul(I("Foam Width"), T.add(1.0, T.mul(near_cliff, 0.6)))
    fl_prox = T.new("GeometryNodeProximity", {"Geometry": flow_sea}, target_element='POINTS')
    fl_d = switch(T.out(fl_prox, "Is Valid"), 1000.0, T.out(fl_prox, "Distance"))
    fdist = T.mn(fdist, T.mul(fl_d, 0.45))                  # surf where a fall or a lava stream reaches the sea
    k = T.inv(T.ss(fdist, 0.0, T.mx(fw, 0.01)))
    far = T.out(T.new("FunctionNodeCompare", {"A": fdist, "B": T.add(fw, 1.0)}, data_type='FLOAT',
                      operation='GREATER_THAN'))
    foam = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": fgrid, "Name": "ae_foam", "Value": k},
                       data_type='FLOAT', domain='POINT'))
    foam = T.out(T.new("GeometryNodeStoreNamedAttribute", {"Geometry": foam, "Name": "ae_foam_cliff",
                                                            "Value": near_cliff}, data_type='FLOAT', domain='POINT'))
    foam = T.out(T.new("GeometryNodeDeleteGeometry", {"Geometry": foam, "Selection": far}, domain='POINT', mode='ALL'))
    foam = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": foam, "Material": matnode(pdata["foam"])}))
    sea_join = T.new("GeometryNodeJoinGeometry")
    T.L.new(foam, sea_join.inputs[0])
    T.L.new(water, sea_join.inputs[0])
    # In the viewport the foam sheet is left out (it shows as white slabs in Solid view). The sea stays a
    # closed box so that a Cycles viewport render still gets a proper water volume; its Solid-view colour
    # is translucent.
    show_w = T.out(T.new("FunctionNodeBooleanMath", {0: I("Show Water"), 1: is_final}, operation='AND'))
    show_w = T.out(T.new("FunctionNodeBooleanMath", {0: show_w, 1: T.m('GREATER_THAN', pval("sea_show"), 0.5)},
                         operation='AND'))                                      # desert geologies have no sea
    sea_geo = switch(show_w, None, switch(is_vp, T.out(sea_join), water, 'GEOMETRY'), 'GEOMETRY')
    # Dry geologies: a desert floor at Sea Level out to the horizon instead of the sea
    gplane = T.new("GeometryNodeMeshGrid", {"Size X": ext_sz, "Size Y": ext_sz, "Vertices X": 2, "Vertices Y": 2})
    gplane = T.new("GeometryNodeTransform", {"Geometry": T.out(gplane, "Mesh"), "Translation": T.xyz(cx, cy, T.sub(sea, 0.02))})
    gplane = T.out(T.new("GeometryNodeSetMaterial", {"Geometry": T.out(gplane), "Material": pick(pdata["ground"], 'MATERIAL')}))
    show_g = T.out(T.new("FunctionNodeBooleanMath", {0: I("Show Water"), 1: T.m('LESS_THAN', pval("sea_show"), 0.5)},
                         operation='AND'))
    sea_geo = switch(show_g, sea_geo, gplane, 'GEOMETRY')

    final = T.new("GeometryNodeJoinGeometry")
    for g in (scat, sea_geo, terrain_final):
        T.L.new(g, final.inputs[0])
    T.L.new(T.out(final), go.inputs[0])
    if os.environ.get("AE_DEBUG"):           # developer aid: output an intermediate stage instead
        T.L.new(locals()[os.environ["AE_DEBUG"]], go.inputs[0])
    _layout(ng)
    for item in ng.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT':
            if item.name == "Geology":
                item.default_value = GEO.PRESETS[0]["name"]
            elif item.name == "View":
                item.default_value = "Final"
    return ng


def _layout(nt):
    lay_out(nt)


def set_input(mod, name, value):
    """Set a modifier input by interface name on 4.x and 5.x."""
    sid = next(s.identifier for s in mod.node_group.interface.items_tree
               if s.item_type == 'SOCKET' and s.in_out == 'INPUT' and s.name == name)
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        getattr(mod.properties.inputs, sid).value = value
    else:
        mod[sid] = value
