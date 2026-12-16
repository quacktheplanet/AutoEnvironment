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
check("operators registered", all(hasattr(bpy.ops.autoenv, n) for n in ("make", "plane", "remove", "demo", "lighting", "preview")))

def mesh_size(ob):
    bpy.context.view_layer.update()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return tuple(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))


def world_box(ob, water=False):
    """World-space bounding box of the generated terrain (the sea switched off)."""
    import mathutils
    m = AE.find_modifier(ob)
    AE.set_input(m, "Show Water", water)
    AE.set_input(m, "Show Scatter", False)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    n = len(pts)
    lo = [min(p[i] for p in pts) for i in range(3)] if n else [0, 0, 0]
    hi = [max(p[i] for p in pts) for i in range(3)] if n else [0, 0, 0]
    ev.to_mesh_clear()
    AE.set_input(m, "Show Water", True); AE.set_input(m, "Show Scatter", True)
    return n, lo, hi


def new_object(name, build):  # noqa
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); build(bm, bmesh); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    return ob


# 1. Blender's default 2 m cube -> Make Landscape
cube = new_object("Cube", lambda bm, bmesh: bmesh.ops.create_cube(bm, size=2.0))
cube.location = (3.0, -2.0, 1.0)
check("make landscape on a default cube", bpy.ops.autoenv.make() == {'FINISHED'})
mod = AE.find_modifier(cube)
check("cube keeps its place and size in the scene", abs(cube.scale.x - 2.0 / 250.0) < 1e-6 and
      all(abs(a - 2.0) < 1e-4 for a in mesh_size(cube)) and abs(cube.location.x - 3.0) < 1e-6,
      f"scale={cube.scale.x:.4f} size={tuple(round(d, 3) for d in mesh_size(cube))}")
check("landscape is hidden while editing by default", mod.show_in_editmode is False)
n, lo, hi = world_box(cube)
check("cube landscape fills the cube", n > 300 and hi[2] - lo[2] > 1.2 and hi[0] - lo[0] > 1.2 and
      hi[0] - lo[0] < 2.6, f"verts={n} world size={[round(hi[i] - lo[i], 2) for i in range(3)]}")
check("making it twice is refused", bpy.ops.autoenv.make() == {'CANCELLED'})
check("remove operator", bpy.ops.autoenv.remove() == {'FINISHED'} and AE.find_modifier(cube) is None)
bpy.data.objects.remove(cube, do_unlink=True)

# 2. one flat plane
check("new flat plane operator", bpy.ops.autoenv.plane() == {'FINISHED'})
plane = bpy.context.view_layer.objects.active
n, lo, hi = world_box(plane)
check("flat plane is a flat seabed", n > 50 and len(plane.data.polygons) == 1 and hi[2] - lo[2] < 0.6,
      f"verts={n} world size={[round(hi[i] - lo[i], 2) for i in range(3)]}")
# edit it the way a user would: inset the face and extrude the middle up
import bmesh
bm = bmesh.new(); bm.from_mesh(plane.data)
r = bmesh.ops.inset_region(bm, faces=list(bm.faces), thickness=70.0)
mid = [f for f in bm.faces if abs(f.calc_center_median().x) < 1 and abs(f.calc_center_median().y) < 1]
ex = bmesh.ops.extrude_face_region(bm, geom=mid)
bmesh.ops.translate(bm, verts=[g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, 60.0))
bm.to_mesh(plane.data); bm.free(); plane.data.update()
n2, lo2, hi2 = world_box(plane)
check("extruding a face raises land", n2 > n and hi2[2] - lo2[2] > 1.5, f"verts={n2} world height={hi2[2] - lo2[2]:.2f}")
bpy.data.objects.remove(plane, do_unlink=True)

# 3. a modelled, rotated, non-uniformly scaled solid
def rock(bm, bmesh):
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bmesh.ops.create_cube(bm, size=1.2, matrix=__import__("mathutils").Matrix.Translation((1.1, 0.2, -0.3)))
solid = new_object("Modelled", rock)
solid.scale = (2.0, 1.0, 0.7); solid.rotation_euler = (0.0, 0.0, 0.6)
bpy.context.view_layer.update()
dims0 = tuple(solid.matrix_world.to_scale()[i] * 1.0 for i in range(3)); size0 = None
pts0 = [solid.matrix_world @ v.co for v in solid.data.vertices]
size0 = tuple(max(p[i] for p in pts0) - min(p[i] for p in pts0) for i in range(3))
check("make landscape on a modelled solid", bpy.ops.autoenv.make() == {'FINISHED'})
bpy.context.view_layer.update()
check("modelled solid keeps its size in the scene", all(abs(a - b) < 1e-3 for a, b in zip(mesh_size(solid), size0)),
      f"before={tuple(round(v, 3) for v in size0)} after={tuple(round(v, 3) for v in mesh_size(solid))}")
n, lo, hi = world_box(solid)
check("modelled solid becomes a landscape", n > 300 and hi[2] - lo[2] > 0.6, f"verts={n}")
bpy.data.objects.remove(solid, do_unlink=True)

# 3. the demo island in every geology
check("demo operator", bpy.ops.autoenv.demo() == {'FINISHED'})
demo = bpy.context.view_layer.objects.active
mod = AE.find_modifier(demo)
sc = bpy.context.scene
check("sun, world and camera exist", bpy.data.objects.get("AE_Sun") is not None and sc.world is not None and sc.camera is not None)
seen = set()
menu = [n for n in mod.node_group.nodes if n.bl_idname == "GeometryNodeMenuSwitch"][0]
GEOS = [it.name for it in menu.enum_definition.enum_items]
for geo in GEOS:
    AE.set_input(mod, "Geology", geo)
    nv, mats, inst, dt = evaluate(demo)
    seen.add((nv, inst, tuple(mats)))
    check(f"demo in {geo}", nv > 2000 and inst > 20 and any("Terrain" in m for m in mats) and
          any(("Water" in m or "Ground" in m) for m in mats),
          f"verts={nv} instances={inst} materials={mats} time={dt}s")
check("every geology gives a different result", len(seen) == len(GEOS), f"{len(seen)} distinct of {len(GEOS)}")

check("new landscapes start at Draft viewport quality", abs(AE.get_input(mod, "Viewport Voxel Size") - 3.0) < 1e-6)
check("viewport quality operator", bpy.ops.autoenv.preview(level='FINE') == {'FINISHED'}
      and abs(AE.get_input(mod, "Viewport Voxel Size") - 1.2) < 1e-6)
nv3, _, _, dt = evaluate(demo)
check("fine quality is denser", nv3 > nv, f"verts={nv3} time={dt}s")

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
