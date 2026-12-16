# SPDX-License-Identifier: GPL-3.0-or-later
"""One command from a mesh to a rendered landscape. Made for scripts and AI agents.

usage: python ae_render.py --shape cube --geology "Tower Karst" --width 110 --out karst.png
       python ae_render.py --mesh my_island.obj --geology "Chalk Cliffs" --out chalk.png --save-blend chalk.blend

Needs a Python with the bpy wheel (pip install bpy==5.1.2, 5.2.x or 5.3.x), or run it with
blender -b -P ae_render.py -- <arguments>. Uses the packaged add-on in dist/ (newest zip) unless --zip is given.

--mesh      .obj .glb .gltf .fbx .ply .stl, or file.blend:ObjectName. All mesh objects in the file are joined.
            Files are read as Y-up, the usual convention; add --z-up for OBJ/PLY/STL files written Z-up.
--shape     cube | plane | demo   (instead of --mesh; demo is the 256 m demo island)
--geology   one of the names printed by --list
--width     real-world width of the shape in metres (default 250; ignored for demo)
--underwater share of the shape's height that starts below sea level (default 0.08)
--set       "Input Name=value;Other Input=value", any input in docs/inputs.md
--detail    render detail in metres (default 0.6; 0.4 is the full quality, about 3x slower)
--res       WIDTHxHEIGHT (default 1280x720)
--samples   Cycles samples (default 32)
--camera    azimuth,elevation,distance (write --camera=-60,9,2.2 when it starts with a minus): degrees
            from +X, degrees above the horizon, distance in widths of
            the shape (default -60,9,2.2)
--lens      focal length in mm (default 40)
--out       PNG to write
--save-blend also save the scene as a .blend
--list      print the geology names and every input name, then exit
"""
import argparse
import glob
import math
import os
import sys
import tempfile
import time
import zipfile

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser(description="Mesh in, rendered AutoEnvironment landscape out.")
src = ap.add_mutually_exclusive_group()
src.add_argument("--mesh")
src.add_argument("--shape", choices=["cube", "plane", "demo"])
ap.add_argument("--geology", default="Granite Coast")
ap.add_argument("--width", type=float, default=250.0)
ap.add_argument("--underwater", type=float, default=0.08)
ap.add_argument("--set", default="")
ap.add_argument("--detail", type=float, default=0.6)
ap.add_argument("--res", default="1280x720")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--camera", default="-60,9,2.2")
ap.add_argument("--lens", type=float, default=40.0)
ap.add_argument("--out")
ap.add_argument("--save-blend")
ap.add_argument("--z-up", action="store_true", help="the OBJ/FBX/PLY/STL file uses Z as up (most use Y)")
ap.add_argument("--zip")
ap.add_argument("--list", action="store_true")
a = ap.parse_args(argv)


def log(*m):
    print("[ae_render]", *m, flush=True)


# ---- load the add-on from its zip, exactly as Blender installs it
zips = [a.zip] if a.zip else sorted(glob.glob(os.path.join(HERE, "dist", "auto_environment-*.zip")),
                                     key=lambda p: [int(x) for x in p.rsplit("-", 1)[1][:-4].split(".")])
if not zips:
    sys.exit("No add-on zip found. Build one with: python package_addon.py")
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zips[-1]).extractall(os.path.join(tmp, "auto_environment"))
sys.path.insert(0, tmp)
bpy.ops.wm.read_factory_settings(use_empty=True)
import auto_environment as AE  # noqa: E402
AE.register()
log("add-on", os.path.basename(zips[-1]), "on Blender", bpy.app.version_string)

if a.list:
    ng = AE.ensure_group()
    menu = [n for n in ng.nodes if n.bl_idname == "GeometryNodeMenuSwitch"]
    geos = [it.name for it in menu[0].enum_definition.enum_items] if menu else []
    print("GEOLOGIES:", ", ".join(geos))
    print("INPUTS:", ", ".join(AE.input_ids(ng)))
    sys.exit(0)
if not (a.mesh or a.shape) or not a.out:
    sys.exit("Give --mesh or --shape, and --out. See --help.")

sc = bpy.context.scene
# ---- the shape
if a.shape == "demo":
    bpy.ops.autoenv.demo()
    ob = bpy.context.view_layer.objects.active
else:
    if a.shape:
        me = bpy.data.meshes.new(a.shape)
        bm = bmesh.new()
        if a.shape == "cube":
            bmesh.ops.create_cube(bm, size=2.0)
        else:
            bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(a.shape, me)
        sc.collection.objects.link(ob)
    else:
        path = a.mesh
        name = None
        if ".blend:" in path:
            path, name = path.split(".blend:")
            path += ".blend"
        path = os.path.abspath(path)
        before = set(bpy.data.objects)
        ext = os.path.splitext(path)[1].lower()
        if ext == ".blend":
            with bpy.data.libraries.load(path, link=False) as (s, d):
                d.objects = [n for n in s.objects if name is None or n == name]
            for o in d.objects:
                if o is not None:
                    sc.collection.objects.link(o)
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=path, **({"up_axis": 'Z', "forward_axis": 'Y'} if a.z_up else {}))
        elif ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=path)
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=path)
        elif ext == ".ply":
            bpy.ops.wm.ply_import(filepath=path, **({"up_axis": 'Z', "forward_axis": 'Y'} if a.z_up else {}))
        elif ext == ".stl":
            bpy.ops.wm.stl_import(filepath=path, **({"up_axis": 'Z', "forward_axis": 'Y'} if a.z_up else {}))
        else:
            sys.exit(f"Unsupported mesh file: {ext}")
        meshes = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
        if not meshes:
            sys.exit("No mesh objects found in " + a.mesh)
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        if len(meshes) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        log("mesh", a.mesh, len(ob.data.vertices), "vertices")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if bpy.ops.autoenv.make(size=a.width, underwater=a.underwater) != {'FINISHED'}:
        sys.exit("Make Landscape failed (see the message above)")
    bpy.ops.autoenv.lighting()

mod = AE.find_modifier(ob)
AE.set_input(mod, "Geology", a.geology)
AE.set_input(mod, "Render Voxel Size", a.detail)
for kv in filter(None, a.set.split(";")):
    k, v = (s.strip() for s in kv.split("=", 1))
    for conv in (int, float):
        try:
            v = conv(v)
            break
        except ValueError:
            continue
    else:
        v = {"true": True, "false": False}.get(v.lower(), v)
    AE.set_input(mod, k, v)
    log("set", k, "=", v)

# ---- camera framed on the shape as it sits in the scene
bpy.context.view_layer.update()
pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
lo = Vector((min(p[i] for p in pts) for i in range(3)))
hi = Vector((max(p[i] for p in pts) for i in range(3)))
w = max(hi.x - lo.x, hi.y - lo.y)
az, el, dist = (float(x) for x in a.camera.split(","))
target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 0.35 * (hi.z - lo.z)))
d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)),
            math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
cam = bpy.data.objects.new("AE_RenderCamera", bpy.data.cameras.new("AE_RenderCamera"))
sc.collection.objects.link(cam)
cam.location = target + d * dist * w
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens, cam.data.clip_start, cam.data.clip_end = a.lens, w * 0.002, w * 2000.0
sc.camera = cam
AE.set_input(mod, "Ocean Extent", 200.0)      # push the sea's far edge past the horizon

sc.render.engine = 'CYCLES'
sc.cycles.samples = a.samples
sc.render.resolution_x, sc.render.resolution_y = (int(x) for x in a.res.split("x"))
sc.render.resolution_percentage = 100
sc.render.filepath = os.path.abspath(a.out)
t = time.time()
bpy.ops.render.render(write_still=True)
log("rendered", a.out, f"in {time.time() - t:.0f} s")
if a.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    log("saved", a.save_blend)
