# SPDX-License-Identifier: GPL-3.0-or-later
"""Demo-film renders: the blockout part-way through its pulls, as clay or as a finished geology.
usage: python film_render.py BLEND OUTDIR JOBS.json
job: {"name": "...", "mode": "clay"|"style", "stage": 1-5, "t": 0-1, "geo": "Granite Coast", "cam": "CAM_Film",
      "res": [w, h], "spp": n, "set": {"Render Voxel Size": 0.5}}
"""
import sys, os, json, time
blend, outdir, jobs_path = sys.argv[-3], sys.argv[-2], sys.argv[-1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import ae_demo_mesh, ae_geonodes, ae_scene

bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.use_persistent_data = False
ter = bpy.data.objects["AE_Terrain"]
raw = bpy.data.objects["AE_Input_Preview"]
mod = ter.modifiers["AutoEnvironment"]
ae_scene.camera("CAM_Film", (112.0, -238.0, 74.0), (-10.0, -18.0, 10.0), lens=38.0)

# clay look: slightly warm clay + a glassy sea plane so height above the water reads
clay = bpy.data.materials["AE_Clay"]
bs = clay.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = (0.5, 0.48, 0.45, 1)
wm = bpy.data.materials.new("AE_FilmSea")
if bpy.app.version < (5, 0):
    wm.use_nodes = True
wb = wm.node_tree.nodes.get("Principled BSDF")
wb.inputs["Base Color"].default_value = (0.05, 0.22, 0.32, 1)
wb.inputs["Roughness"].default_value = 0.12
wb.inputs["Alpha"].default_value = 0.55
pm = bpy.data.meshes.new("AE_FilmSea")
pm.from_pydata([(-128, -128, 0), (128, -128, 0), (128, 128, 0), (-128, 128, 0)], [], [(0, 1, 2, 3)])
pm.materials.append(wm)
sea = bpy.data.objects.new("AE_FilmSea", pm)
sc.collection.objects.link(sea)

os.makedirs(outdir, exist_ok=True)
jobs = json.load(open(jobs_path))
last_key = None
n_style = 0
applied = {}
for j in jobs:
    out = os.path.join(outdir, j["name"] + ".png")
    if os.path.exists(out):
        continue
    key = (j.get("stage", 99), round(j.get("t", 1.0), 4))
    if key != last_key:
        bm = ae_demo_mesh.build_demo_bmesh(stage=key[0], t=key[1])
        me = bpy.data.meshes.new("AE_Terrain_film")
        bm.to_mesh(me); bm.free()
        me.materials.append(clay)
        old = ter.data
        ter.data = me; raw.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
        last_key = key
    clay_mode = j["mode"] == "clay"
    ter.hide_render = clay_mode
    raw.hide_render = not clay_mode
    sea.hide_render = not clay_mode
    if not clay_mode:
        # Only touch inputs that change. With persistent render data the landscape is then rebuilt only
        # when it has to be, so the hero and sea-cave shots of one geology share a single rebuild.
        want = dict(j.get("set", {}), Geology=j["geo"])
        for k, v in want.items():
            if applied.get(k) != v:
                ae_geonodes.set_input(mod, k, v)
                applied[k] = v
        sc.render.use_persistent_data = True
    sc.camera = bpy.data.objects[j.get("cam", "CAM_Film")]
    sc.render.resolution_x, sc.render.resolution_y = j.get("res", [960, 540])
    sc.render.resolution_percentage = 100
    sc.cycles.samples = j.get("spp", 16)
    sc.render.filepath = out
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {out} in {time.time() - t0:.1f}s", flush=True)
    n_style += 0 if clay_mode else 1
    nxt = next((k for k in jobs[jobs.index(j) + 1:] if not os.path.exists(os.path.join(outdir, k["name"] + ".png"))), None)
    same_next = nxt is not None and nxt.get("geo") == j.get("geo") and nxt.get("set") == j.get("set") and \
        nxt.get("stage", 99) == j.get("stage", 99)
    if n_style >= 4 and not same_next:     # fresh process every few generator renders keeps memory flat
        print("PARTIAL", flush=True)
        sys.exit(0)
print("JOBSDONE", flush=True)
