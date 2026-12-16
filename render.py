# SPDX-License-Identifier: GPL-3.0-or-later
"""Render demo cameras.  python render.py file.blend OUTDIR --cams CAM_Hero,CAM_SeaCave --res 960x540 --spp 32
--before renders the raw input mesh (clay) instead of the generated environment."""
import os
import sys
import time
import bpy

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
blend, outdir = a[0], a[1]


def opt(name, default):
    return a[a.index(name) + 1] if name in a else default


cams = opt("--cams", "CAM_Hero").split(",")
w, h = map(int, opt("--res", "960x540").split("x"))
spp = int(opt("--spp", "32"))
tag = opt("--tag", "")
before = "--before" in a
threads = int(opt("--threads", "0"))

bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.cycles.samples = spp
if threads:
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
geo = opt("--geo", "")
sets = opt("--set", "")
if geo or sets:
    sys.path.insert(0, os.path.dirname(os.path.abspath(blend)))
    import ae_geonodes
    mod = bpy.data.objects["AE_Terrain"].modifiers["AutoEnvironment"]
    if geo:
        ae_geonodes.set_input(mod, "Geology", geo)
    for kv in [x for x in sets.split(";") if "=" in x]:
        k, v = kv.split("=")
        v = {"true": True, "false": False}.get(v.lower(), v)
        try:
            v = float(v) if not isinstance(v, bool) else v
        except ValueError:
            pass
        ae_geonodes.set_input(mod, k, v)
if before:
    t = bpy.data.objects["AE_Terrain"]
    r = bpy.data.objects["AE_Input_Preview"]
    t.hide_render = True
    r.hide_render = False
os.makedirs(outdir, exist_ok=True)
for c in cams:
    sc.camera = bpy.data.objects[c]
    sc.render.filepath = os.path.join(outdir, f"{c}{tag}{'_before' if before else ''}.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {sc.render.filepath} in {time.time() - t0:.1f}s", flush=True)
