# SPDX-License-Identifier: GPL-3.0-or-later
"""Quick look at geologies while working on them. Reuses the plants and rocks already in build/ae_library.blend
(run package_addon.py once), rebuilds the generator and the terrain shaders from source, renders the demo island.

usage: python dev_render.py OUTDIR key[,key...] [voxel=1.0] [res=960x540] [samples=16] [cam=az,el,dist] [set="A=1;B=2"]
"""
import math, os, sys, time
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "build")]
import ae_geology as GEO, ae_geonodes, ae_materials as AM, ae_demo_mesh, ae_scene
out, keys = sys.argv[1], sys.argv[2].split(",")
kw = dict(a.split("=", 1) for a in sys.argv[3:])
if keys == ["all"]:
    keys = [p["key"] for p in GEO.PRESETS]
os.makedirs(out, exist_ok=True)
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "build", "auto_environment", "ae_library.blend"))
D = bpy.data
for n in ("AE_Rock_granite", "AE_Rock_basalt", "AE_Rock_chalk", "AE_Rock_sandstone", "AE_Rock_karst", "AE_Rock_sheet",
          "AE_Rock_strata", "AE_Rock_lava", "AE_RockSurface"):
    if n in D.node_groups:
        D.node_groups[n].name = n + "_old"
for g in [g for g in D.node_groups if g.name.startswith("AE_Lab_")]:
    g.name += "_old"
for f in ("granite", "basalt", "chalk", "sandstone", "karst", "sheet", "strata", "lava"):
    getattr(AM, "rock_group_" + f)()
terr = [AM.terrain_material_preset(p) if p["key"] in keys else D.materials["AE_Terrain_" + p["key"]] for p in GEO.PRESETS]
water = [AM.water_material_preset(p) if p["key"] in keys else D.materials["AE_Water_" + p["key"]] for p in GEO.PRESETS]
ground = [AM.ground_material_preset(p) if p["key"] in keys else D.materials["AE_Ground_" + p["key"]] for p in GEO.PRESETS]
if kw.get("rebuild") == "rocks":          # rebuild=rocks: also remake the loose rocks' materials
    for p in GEO.PRESETS:
        if p["key"] in keys:
            for wet in (False, True):
                n = "AE_Rock_" + p["key"] + ("_wet" if wet else "")
                old = D.materials.get(n)
                if old:
                    old.name = n + "_old"
                    old.user_remap(AM.rock_asset_material_preset(p, wet))
import ae_assets
plants = {s: [D.collections["AEP_" + n] for n in names] for s, names in ae_assets.plant_names().items()}
colls = {s: [D.collections[f"AE_{p['key']}_{s.replace(' ', '')}"] for p in GEO.PRESETS] for s in GEO.SLOTS}
D.materials["AE_Foam"].name = "AE_Foam_old"
foam = AM.foam_material()
debug = next(m for m in D.materials if m.name.startswith("AE_Debug"))
ng = ae_geonodes.build({"terrain": terr, "water": water, "ground": ground, "foam": foam, "debug": debug, "colls": colls, "plants": plants})
import bmesh
bm = ae_demo_mesh.build_demo_bmesh()
me = D.meshes.new("demo"); bm.to_mesh(me); bm.free()
ob = D.objects.new("demo", me)
sc = bpy.context.scene
sc.collection.objects.link(ob)
mod = ob.modifiers.new("AutoEnvironment", 'NODES'); mod.node_group = ng
spec = __import__("importlib.util").util.spec_from_file_location("auto_environment", os.path.join(HERE, "addon", "__init__.py"),
                                                                submodule_search_locations=[HERE])
sys.modules["auto_environment"] = AE = __import__("importlib.util").util.module_from_spec(spec)
sys.modules["auto_environment.ae_scene"] = ae_scene; sys.modules["auto_environment.ae_demo_mesh"] = ae_demo_mesh
spec.loader.exec_module(AE)
AE.setup_lighting(sc)
az, el, dist = (float(x) for x in kw.get("cam", "-62,11,0.95").split(","))
tgt = Vector([float(x) for x in kw.get("tgt", "5,0,16").split(",")])
d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)),
            math.sin(math.radians(el))))
cam = D.objects.new("cam", D.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = tgt + d * dist * 256; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = float(kw.get("lens", 35)); cam.data.clip_end = 60000
AE.set_input(mod, "Render Voxel Size", float(kw.get("voxel", 1.0)))
AE.set_input(mod, "Ocean Extent", 200.0)
AE.set_input(mod, "Viewport Voxel Size", 12.0)
for kv in filter(None, kw.get("set", "").split(";")):
    k, v = kv.split("=")
    AE.set_input(mod, k, {"True": True, "False": False}.get(v, v) if not v.replace(".", "").replace("-", "").isdigit() else (float(v) if "." in v else int(v)))
AE.set_input(mod, "Show Water", kw.get("water", "1") == "1")
sc.cycles.samples = int(kw.get("samples", 16))
sc.render.resolution_x, sc.render.resolution_y = (int(x) for x in kw.get("res", "960x540").split("x"))
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
print("READY", round(time.time() - t0), "s", flush=True)
for k in keys:
    t = time.time()
    AE.set_input(mod, "Geology", GEO.get(k)["name"])
    sc.render.filepath = os.path.join(os.path.abspath(out), kw.get("tag", "") + k + ".jpg")
    dg = bpy.context.evaluated_depsgraph_get()
    bpy.ops.render.render(write_still=True)
    print("DONE", k, round(time.time() - t), "s", flush=True)
