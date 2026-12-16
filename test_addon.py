# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless check of the packaged extension: install the zip's contents as a module, run every operator
in an empty file, evaluate all five geologies at viewport quality, and resolve every sidebar input.
usage: python test_addon.py dist/auto_environment-1.0.0.zip      (a Python with the bpy wheel)
It cannot open Blender's window, so it does not prove the panel looks right; it proves nothing errors.
"""
import os, sys, tempfile, time, zipfile
import bpy

zip_path = os.path.abspath(sys.argv[-1])
tmp = tempfile.mkdtemp()
with zipfile.ZipFile(zip_path) as z:
    z.extractall(os.path.join(tmp, "auto_environment"))
sys.path.insert(0, tmp)
bpy.ops.wm.read_factory_settings(use_empty=True)
import auto_environment as AE

AE.register()
fails = []


def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name, info, flush=True)
    if not cond:
        fails.append(name)


def evaluate(ob):
    t = time.time()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    nv, mats = len(me.vertices), sorted({m.name for m in me.materials if m})
    ev.to_mesh_clear()
    inst = sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == ob)
    return nv, mats, inst, round(time.time() - t, 1)


print("Blender", bpy.app.version_string)
check("operators registered", all(hasattr(bpy.ops.autoenv, n) for n in ("add", "blockout", "demo", "lighting", "preview")))

# 1. a new flat blockout grid
check("blockout operator", bpy.ops.autoenv.blockout() == {'FINISHED'})
grid = bpy.context.view_layer.objects.active
mod = AE.find_modifier(grid)
check("blockout has the modifier", mod is not None and mod.node_group.library is None)
nv, mats, inst, dt = evaluate(grid)
check("flat grid evaluates", nv > 100, f"verts={nv} time={dt}s")
bpy.data.objects.remove(grid, do_unlink=True)

# 2. add to an existing mesh
import bmesh
me = bpy.data.meshes.new("plane"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=20, y_segments=20, size=40.0)
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.x) < 10 and abs(c.y) < 10:
        for v in f.verts: v.co.z = 12.0
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new("plane", me); bpy.context.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
check("add operator", bpy.ops.autoenv.add() == {'FINISHED'} and AE.find_modifier(ob) is not None)
nv, mats, inst, dt = evaluate(ob)
check("small raised plane evaluates", nv > 100, f"verts={nv} time={dt}s")
bpy.data.objects.remove(ob, do_unlink=True)

# 3. the demo island in every geology
check("demo operator", bpy.ops.autoenv.demo() == {'FINISHED'})
demo = bpy.context.view_layer.objects.active
mod = AE.find_modifier(demo)
sc = bpy.context.scene
check("sun, world and camera exist", bpy.data.objects.get("AE_Sun") is not None and sc.world is not None and sc.camera is not None)
seen = set()
for geo in ("Granite Coast", "Columnar Basalt", "Chalk Cliffs", "Navajo Sandstone", "Tower Karst"):
    AE.set_input(mod, "Geology", geo)
    nv, mats, inst, dt = evaluate(demo)
    seen.add((nv, inst, tuple(mats)))
    check(f"demo in {geo}", nv > 5000 and inst > 100 and any("Terrain" in m for m in mats) and any("Water" in m for m in mats),
          f"verts={nv} instances={inst} materials={mats} time={dt}s")
check("the five geologies give five different results", len(seen) == 5, f"{len(seen)} distinct")

sid = AE.input_ids(mod.node_group)["Viewport Voxel Size"]
check("new modifiers start at Normal viewport quality", abs(getattr(mod.properties.inputs, sid).value - 2.0) < 1e-6)
check("viewport quality operator", bpy.ops.autoenv.preview(level='DRAFT') == {'FINISHED'}
      and abs(getattr(mod.properties.inputs, sid).value - 3.0) < 1e-6)
nv3, _, _, dt = evaluate(demo)
check("draft quality is coarser", nv3 < nv, f"verts={nv3} time={dt}s")

# 4. every input the sidebar draws exists on the modifier
class FakeLayout:
    def __init__(self): self.props = []; self.use_property_split = False; self.use_property_decorate = False
    def prop(self, data, prop, text=None):
        getattr(data, prop) if not prop.startswith("[") else data[prop[2:-2]]
        self.props.append(text)
    def column(self, **k): return self
    def row(self, **k): return self
    def label(self, **k): pass
    def operator(self, *a, **k):
        class _O: pass
        return _O()

ids = AE.input_ids(mod.node_group)
wanted = ["Geology", "View"] + [n for c in AE.CLASSES if hasattr(c, "inputs") for n, _ in c.inputs]
missing = [n for n in wanted if n not in ids]
check("sidebar inputs all exist", not missing, f"{len(wanted)} inputs, missing={missing}")
lay = FakeLayout()
for n in wanted:
    AE.draw_input(lay, mod, n)
check("sidebar inputs all readable", len(lay.props) == len(wanted), f"{len(lay.props)} of {len(wanted)}")

# 5. nothing stays linked to the library file, and the result saves and reloads
check("appended data is local", all(d.library is None for d in list(bpy.data.materials) + list(bpy.data.node_groups) + list(bpy.data.collections)))
out = os.path.join(tmp, "roundtrip.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.wm.open_mainfile(filepath=out)
ob2 = bpy.data.objects.get("AE_Terrain")
check("saved file reloads with the modifier", ob2 is not None and AE.find_modifier(ob2) is not None)
AE.unregister()
check("unregister", not hasattr(bpy.types, "AUTOENV_PT_main"))
print("RESULT", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
