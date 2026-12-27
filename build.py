# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the AutoEnvironment system (+ demo scene) into a .blend.

Headless:  python build.py --out AutoEnvironment.blend           (bpy wheel)
           blender -b -P build.py -- --out AutoEnvironment.blend
Inside Blender: open in the Text Editor and Run Script (adds everything to the current file).
"""
import os
import sys
import time

import bpy


def _here():
    """Folder holding the ae_*.py modules (works headless and from Blender's Text Editor)."""
    cands = []
    if "__file__" in globals():
        cands.append(os.path.dirname(os.path.abspath(__file__)))
    for t in bpy.data.texts:
        if t.filepath:
            cands.append(os.path.dirname(bpy.path.abspath(t.filepath)))
    cands.append(os.getcwd())
    for c in cands:
        if os.path.exists(os.path.join(c, "ae_geonodes.py")):
            return c
    raise RuntimeError("Keep build.py next to the ae_*.py files")


HERE = _here()
sys.path.insert(0, HERE)
import ae_geonodes
import ae_materials
import ae_assets
import ae_scene
import ae_demo_mesh
import ae_geology
import ae_rockstyles

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return args[args.index(name) + 1] if name in args else default


def build(fresh=True):
    if fresh:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0

    M = ae_materials.build_presets()
    colls = ae_assets.build_presets(M)
    ng = ae_geonodes.build({"terrain": M["terrain"], "water": M["water"], "ground": M["ground"], "foam": M["foam"],
                            "debug": M["debug"], "colls": colls, "plants": ae_assets.plant_collections()})

    # demo terrain: a grid edited with proportional grab + extrude
    me = bpy.data.meshes.new("AE_Terrain")
    bm = ae_demo_mesh.build_demo_bmesh()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("AE_Terrain", me)
    sc.collection.objects.link(ob)
    mod = ob.modifiers.new("AutoEnvironment", 'NODES')
    mod.node_group = ng
    mod.show_in_editmode = True
    # render-time micro-displacement: adaptive dicing after the generator (Cycles)
    sub = ob.modifiers.new("MicroDisplacement", 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'
    sub.levels = 0
    sub.render_levels = 0
    sub.use_adaptive_subdivision = True
    sub.adaptive_pixel_size = 2.0
    sub.show_render = False          # opt-in: needs ~32 GB RAM on a full island (see README)
    sub.show_viewport = False

    # raw input copy for before/after renders (hidden by default)
    raw = bpy.data.objects.new("AE_Input_Preview", me)
    sc.collection.objects.link(raw)
    raw.hide_render = True
    raw.hide_set(True)
    clay = bpy.data.materials.get("AE_Clay") or bpy.data.materials.new("AE_Clay")
    clay.diffuse_color = (0.55, 0.55, 0.55, 1)
    if bpy.app.version < (5, 0):
        clay.use_nodes = True
    bsdf = clay.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        bsdf.inputs["Roughness"].default_value = 0.8
    raw.data.materials.clear()
    raw.data.materials.append(clay)

    ae_scene.sun_and_sky()
    ae_scene.render_settings()
    ae_scene.camera("CAM_Hero", (75.0, -215.0, 6.0), (-22.7, 15.1, 24.5), lens=45.0)
    ae_scene.camera("CAM_SeaCave", (-2.0, -106.0, 2.6), (-8.0, -62.0, 7.5), lens=28.0)
    ae_scene.camera("CAM_Aerial", (-60.0, -250.0, 190.0), (14.0, 10.0, 6.0), lens=38.0)
    ae_scene.camera("CAM_Meadow", (-33.1, -16.1, 6.0), (-45.8, -74.7, 14.5), lens=24.0)
    sc.camera = bpy.data.objects["CAM_Hero"]

    txt = bpy.data.texts.get("AE_README") or bpy.data.texts.new("AE_README")
    txt.from_string(README)
    return ob


README = """AUTO ENVIRONMENT  -  pull geometry, get a landscape
=====================================================
1. Select AE_Terrain, Tab into Edit Mode. The modifier runs live in edit mode.
2. Extrude (E), grab with proportional editing (G + O), push faces sideways for overhangs.
   Everything is re-meshed as one solid, so overlapping or folded geometry is fine.
3. The modifier classifies every point by:
     height above Sea Level  ->  seabed / wet band / beach / lowland / tree line / alpine / snow
     slope                   ->  ground / scree / cliff (with talus aprons at cliff bases)
     sky cover (raycast up)  ->  caves and overhangs (dark damp rock, stalactites)
     convexity               ->  worn bright lips, dark soil-filled hollows, forests in hollows
4. Tweak zones in the modifier panel (Sea & Shore, Slopes, Altitude Zones, Scatter).
5. Swap proxies: put your own assets into the AE_Assets/* collections (origin at base, Z up),
   or point the Assets inputs at your own collections.
6. The ae_* attributes (ae_cliff, ae_beach, ae_snow ...) can drive any shader you write.

Performance: Viewport Voxel Size and Viewport Scatter keep editing interactive;
renders always use Render Voxel Size and 100% scatter. Turn Show Scatter off while sculpting.
"""

if __name__ == "__main__" or "bpy" in sys.modules:
    t = time.time()
    in_ui = bpy.app.background is False
    build(fresh=not in_ui)
    out = arg("--out")
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
        print("saved", out)
    print("build time", round(time.time() - t, 1), "s")
