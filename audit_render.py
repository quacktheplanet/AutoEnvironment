# SPDX-License-Identifier: GPL-3.0-or-later
"""Visual audit: each preset from the hero and sea-cave cameras, textured and with every material
replaced by plain clay (so geometry and shading-normal faults cannot hide behind textures).
usage: python audit_render.py BLEND OUTDIR "Preset Name" [WxH] [spp]
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import ae_geonodes

args = sys.argv[sys.argv.index("--") + 1:]
blend, outdir, preset = args[0], args[1], args[2]
res = [int(v) for v in (args[3] if len(args) > 3 else "960x540").split("x")]
spp = int(args[4]) if len(args) > 4 else 16
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
ter = bpy.data.objects["AE_Terrain"]
mod = [m for m in ter.modifiers if m.type == 'NODES'][0]
ae_geonodes.set_input(mod, "Geology", preset)
bpy.data.objects["AE_Input_Preview"].hide_render = True
sc.render.resolution_x, sc.render.resolution_y = res
sc.render.resolution_percentage = 100
sc.cycles.samples = spp
sc.render.use_persistent_data = True
clay = bpy.data.materials.new("AE_AuditClay")
if bpy.app.version < (5, 0):
    clay.use_nodes = True
b = clay.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1)
b.inputs["Roughness"].default_value = 0.55
os.makedirs(outdir, exist_ok=True)
key = preset.replace(" ", "_")
for look in ("tex", "clay"):
    bpy.context.view_layer.material_override = clay if look == "clay" else None
    for cam in ("CAM_Hero", "CAM_SeaCave"):
        out = os.path.join(outdir, f"{look}_{cam}_{key}.png")
        if os.path.exists(out):
            continue
        sc.camera = bpy.data.objects[cam]
        sc.render.filepath = out
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out} in {time.time() - t0:.1f}s", flush=True)
print("PRESETDONE", preset, flush=True)
