# SPDX-License-Identifier: GPL-3.0-or-later
"""Bring plants from quacktheplanet/plant-lab into AutoEnvironment.

usage: python plant_bridge.py PATH_TO_PLANT_LAB      (a Python with bpy 5.1 and Pillow, and node; run `npm i` in plant-lab once)

plant-lab's convert/autoenvironment.json says which plants make up a family, and which family each landscape gets.
plants/plants.json keeps a copy of that, plus our own settings: `detail` (1 near, .35 middle, .12 far), `detail_for` (by
kind of plant), `picture_size`. Writes plants/plants.blend: one collection per family, called AEP_<family>, in metres,
at the origin; families share their plants. package_addon.py puts them into the add-on. Pictures are made smaller and numbers rounded, so the file stays
small: nobody can see a tenth of a millimetre on a tree.
"""
import importlib.util, json, os, sys, tempfile
import bpy
import bmesh
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))


def slim_mesh(m):
    b = bmesh.new()                                                     # leaf cards and tubes are quads at heart: a third less to store
    b.from_mesh(m)
    bmesh.ops.join_triangles(b, faces=b.faces[:], cmp_uvs=True, cmp_materials=True, angle_face_threshold=0.2,
                             angle_shape_threshold=1.2)
    b.to_mesh(m)
    b.free()
    n = len(m.vertices)
    co = np.empty(n * 3, "f4")
    m.vertices.foreach_get("co", co)
    size = np.ptp(co.reshape(-1, 3), axis=0).max()
    step = 2.0 ** np.floor(np.log2(max(size, 0.05) / 12000.0))          # about 1 mm on a 12 m tree, .02 mm on grass
    m.vertices.foreach_set("co", np.round(co / step) * step)
    uv = m.uv_layers[0].data
    a = np.empty(len(uv) * 2, "f4")
    uv.foreach_get("uv", a)
    uv.foreach_set("uv", np.round(a * 2048) / 2048)
    if "custom_normal" in m.attributes:                                 # the path tracer works out its own shade
        m.attributes.remove(m.attributes["custom_normal"])
    c = m.color_attributes["Col"]
    v = np.empty(n * 4, "f4")
    c.data.foreach_get("color", v)
    top = float(v.max())
    m.color_attributes.remove(c)
    c = m.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
    c.data.foreach_set("color", np.clip(v, 0, 1))
    for a in ("sharp_face", "sharp_edge", ".select_vert", ".select_edge", ".select_poly"):
        if a in m.attributes:
            m.attributes.remove(m.attributes[a])
    m.update()
    return top


def slim_image(im, tmp, limit):
    a = Image.open(bpy.path.abspath(im.filepath))
    grey = "alpha" in im.name
    a = a.convert("L" if grey else "RGB")
    k = limit / max(a.size)
    if k < 1:
        a = a.resize((max(1, round(a.width * k)), max(1, round(a.height * k))), Image.LANCZOS)
    f = os.path.join(tmp, im.name + ".webp")
    a.save(f, quality=84, method=6)
    data = im.colorspace_settings.name
    im.filepath = f
    im.reload()
    im.colorspace_settings.name = data
    im.pack()


def main():
    lab = os.path.abspath(sys.argv[1])
    spec = json.load(open(f"{HERE}/plants/plants.json"))
    theirs = json.load(open(f"{lab}/convert/autoenvironment.json"))
    spec["families"], spec["landscapes"] = theirs["families"], theirs["landscapes"]
    json.dump(spec, open(f"{HERE}/plants/plants.json", "w"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sp = importlib.util.spec_from_file_location("render", f"{lab}/tools/render.py")
    R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    kit = R.Kit()
    total, made = 0, {}
    for fam, plants in spec["families"].items():
        c = bpy.data.collections.new("AEP_" + fam)
        c.use_fake_user = True
        for i, (plant, seed, size) in enumerate(plants):
            key = (plant, seed, size)
            if key not in made:
                d = spec["detail_for"].get(plant, spec["detail_for"].get(plant.split("/")[0], spec["detail"]))
                m = made[key] = kit.get({"is": plant, "seed": seed, "detail": d}).copy()
                m.transform(R.Matrix.Scale(size, 4))
                m.name = f"AEP_{plant.replace('/', '_')}_{seed}"
                slim_mesh(m)
                t = sum(len(q.vertices) - 2 for q in m.polygons)
                total += t
                print("OK", plant, seed, t, "triangles", f"{max(v.co.z for v in m.vertices):.2f} m tall")
            c.objects.link(bpy.data.objects.new(f"AEP_{fam}{i}", made[key]))
    for m in list(bpy.data.meshes):
        if not m.users:
            bpy.data.meshes.remove(m)
    for m in bpy.data.materials:
        m.name = m.name.replace("CW_", "AEP_")
    with tempfile.TemporaryDirectory() as tmp:
        for im in list(bpy.data.images):
            if im.source == 'FILE':
                im.name = "AEP_" + os.path.basename(os.path.dirname(im.filepath)) + "_" + os.path.basename(im.filepath).split(".")[0]
                slim_image(im, tmp, spec["picture_size"])
        out = f"{HERE}/plants/plants.blend"
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("TOTAL", total, "triangles,", round(os.path.getsize(out) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
