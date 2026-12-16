# SPDX-License-Identifier: GPL-3.0-or-later
"""Pictures of what a user gets: Make Landscape on ordinary shapes, in Blender's three display engines.
usage: python visual_test.py dist/auto_environment-1.0.0.zip OUTDIR [cases] [engines]
Workbench is what Solid view shows, EEVEE what Material Preview shows, Cycles the full render.
"""
import math, os, sys, tempfile, time, zipfile
import bpy, bmesh
from mathutils import Matrix, Vector

zip_path, outdir = os.path.abspath(sys.argv[-4]), os.path.abspath(sys.argv[-3])
cases, engines = sys.argv[-2].split(","), sys.argv[-1].split(",")
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zip_path).extractall(os.path.join(tmp, "auto_environment")); sys.path.insert(0, tmp)
import auto_environment as AE
os.makedirs(outdir, exist_ok=True)


def cube(bm):
    bmesh.ops.create_cube(bm, size=2.0)


def plane_pulled(bm):
    """A 2 m plane, cut up and pulled the way someone would by hand: a hill, a cliff block, a notch."""
    bmesh.ops.create_grid(bm, x_segments=6, y_segments=6, size=1.0)
    def pull(pred, dz, dxy=(0, 0)):
        fs = [f for f in bm.faces if f.normal.z > 0.9 and pred(f.calc_center_median())]
        ex = bmesh.ops.extrude_face_region(bm, geom=fs)
        bmesh.ops.translate(bm, verts=[g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)], vec=(dxy[0], dxy[1], dz))
        bm.normal_update()
    pull(lambda c: abs(c.x) < 0.55 and abs(c.y) < 0.55, 0.12)
    pull(lambda c: c.z > 0.1 and c.x > -0.2 and c.y > -0.2 and c.x < 0.5 and c.y < 0.5, 0.18)
    pull(lambda c: c.z > 0.28 and c.x > 0.1, 0.16, (0.06, 0.0))
    pull(lambda c: c.z < 0.01 and c.x < -0.6 and c.y < -0.6, 0.22)


def modelled(bm):
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Diagonal((1.6, 1.0, 0.6, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((1.2, 0.3, 0.2)) @ Matrix.Rotation(0.5, 4, 'Z'))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.35, radius2=0.2, depth=1.6,
                          matrix=Matrix.Translation((-1.0, -0.6, 0.5)))


BUILD = {"cube": cube, "plane": plane_pulled, "modelled": modelled}
for case in cases:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "autoenv" not in dir(bpy.ops) or not hasattr(bpy.types, "AUTOENV_PT_main"):
        AE.register()
    sc = bpy.context.scene
    me = bpy.data.meshes.new(case); bm = bmesh.new(); BUILD[case](bm); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(case, me); sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    assert bpy.ops.autoenv.make() == {'FINISHED'}
    bpy.ops.autoenv.lighting()
    mod = AE.find_modifier(ob)
    AE.set_input(mod, "Render Voxel Size", 1.0)
    AE.set_input(mod, "Geology", os.environ.get("GEO", "Granite Coast"))
    bpy.context.view_layer.update()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector((min(p[i] for p in pts) for i in range(3))); hi = Vector((max(p[i] for p in pts) for i in range(3)))
    c, w = (lo + hi) / 2, max(hi.x - lo.x, hi.y - lo.y)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
    cam.location = c + Vector((1.25 * w, -1.7 * w, 0.75 * w))
    cam.rotation_euler = (c + Vector((0, 0, -0.1 * w)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = 32.0, w * 0.01, w * 400
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 640, 360
    sc.display.shading.light, sc.display.shading.color_type = 'STUDIO', 'MATERIAL'
    for eng in engines:
        sc.render.engine = eng
        if eng == 'CYCLES':
            sc.cycles.samples = 12
        sc.render.filepath = os.path.join(outdir, f"{case}_{eng}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("VISUAL", case, eng, round(time.time() - t, 1), "s", flush=True)
    AE.unregister()
