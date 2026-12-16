# SPDX-License-Identifier: GPL-3.0-or-later
"""Demo-film shots of the add-on's own workflow: an ordinary mesh, then Make Landscape.

usage: python film_anymesh.py ADDON.zip OUTDIR JOBS
JOBS is a comma list of case:Geology Name[:look], for example "cube:Tower Karst,plane:Navajo Sandstone:clay".
Cases: cube (Blender's default 2 m cube), plane (a 2 m plane with faces pulled up), modelled (a sphere,
a cube and a cone pushed together). look is "clay" (the mesh as Blender's Solid view shows it) or "render"
(Cycles, default). Environment: RES=960x540 SPP=16 VOXEL=0.4 (render detail in metres).
Finished images are skipped, so the script can be re-run after an interruption.
"""
import os
import sys
import tempfile
import time
import zipfile

import bpy
import bmesh
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[-3:]
zip_path, outdir, jobs = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2]
RES = [int(v) for v in os.environ.get("RES", "960x540").split("x")]
SPP = int(os.environ.get("SPP", "16"))
VOXEL = float(os.environ.get("VOXEL", "0.4"))
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zip_path).extractall(os.path.join(tmp, "auto_environment"))
sys.path.insert(0, tmp)
import auto_environment as AE  # noqa: E402

os.makedirs(outdir, exist_ok=True)


def cube(bm):
    bmesh.ops.create_cube(bm, size=2.0)


def plane(bm):
    """A 2 m plane cut into a 6 x 6 grid with faces extruded by hand: a hill, a block on it, a ledge, a stack."""
    bmesh.ops.create_grid(bm, x_segments=6, y_segments=6, size=1.0)

    def pull(pred, dz, dxy=(0.0, 0.0)):
        fs = [f for f in bm.faces if f.normal.z > 0.9 and pred(f.calc_center_median())]
        ex = bmesh.ops.extrude_face_region(bm, geom=fs)
        bmesh.ops.translate(bm, verts=[g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)],
                            vec=(dxy[0], dxy[1], dz))
        bm.normal_update()
    pull(lambda c: abs(c.x) < 0.55 and abs(c.y) < 0.55, 0.12)
    pull(lambda c: c.z > 0.1 and -0.2 < c.x < 0.5 and -0.2 < c.y < 0.5, 0.18)
    pull(lambda c: c.z > 0.28 and c.x > 0.1, 0.16, (0.06, 0.0))
    pull(lambda c: c.z < 0.01 and c.x < -0.6 and c.y < -0.6, 0.22)


def modelled(bm):
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Diagonal((1.6, 1.0, 0.6, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((1.2, 0.3, 0.2)) @ Matrix.Rotation(0.5, 4, 'Z'))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.35, radius2=0.2, depth=1.6,
                          matrix=Matrix.Translation((-1.0, -0.6, 0.5)))


# case: builder, real-world width (m), camera (azimuth from +X in degrees, elevation in degrees, distance in widths)
CASES = {"cube": (cube, 110.0, (-62.0, 8.0, 3.0)),
         "plane": (plane, 250.0, (-58.0, 9.0, 1.15)),
         "modelled": (modelled, 250.0, (-70.0, 9.0, 1.6))}

AE.register()
for job in jobs.split(","):
    parts = job.split(":")
    case, geo = parts[0], parts[1]
    look = parts[2] if len(parts) > 2 else "render"
    out = os.path.join(outdir, f"any_{case}_{'clay' if look == 'clay' else geo.replace(' ', '_')}.png")
    if os.path.exists(out):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build, width, (az, el, dist) = CASES[case]
    me = bpy.data.meshes.new(case)
    bm = bmesh.new()
    build(bm)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(case, me)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    # framing from the mesh as modelled (a 2 m object in the scene)
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    w = max(hi.x - lo.x, hi.y - lo.y)
    assert bpy.ops.autoenv.make(size=width) == {'FINISHED'}
    bpy.ops.autoenv.lighting()
    mod = AE.find_modifier(ob)
    if geo:
        AE.set_input(mod, "Geology", geo)
    AE.set_input(mod, "Render Voxel Size", VOXEL)
    AE.set_input(mod, "Ocean Extent", 200.0)      # far edge of the sea beyond the horizon
    import math
    a, e = math.radians(az), math.radians(el)
    target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 0.35 * (hi.z - lo.z)))
    d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.location = target + d * dist * w
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = 40.0, w * 0.002, w * 2000.0
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    if look == "clay":
        # the mesh as the user modelled it, the way Solid view shows it
        mod.show_render = False
        sc.render.engine = 'BLENDER_WORKBENCH'
        sh = sc.display.shading
        sh.light, sh.color_type, sh.single_color = 'STUDIO', 'SINGLE', (0.62, 0.62, 0.62)
        sh.show_cavity, sh.cavity_type = True, 'WORLD'
        sh.show_object_outline = False
        sc.world.color = (0.045, 0.047, 0.052)
        sc.render.film_transparent = False
    else:
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = SPP
    sc.render.filepath = out
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {out} in {time.time() - t:.1f}s", flush=True)
print("ANYDONE", flush=True)
