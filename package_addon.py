# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the installable Blender extension: dist/auto_environment-<version>.zip

usage:  python package_addon.py            (a Python with the bpy wheel: pip install bpy)
        blender -b -P package_addon.py

The zip holds the add-on (addon/__init__.py, blender_manifest.toml), the two helper modules it imports,
the licence, and ae_library.blend: the generator node group with its materials and stand-in plants and
rocks, built here from the ae_*.py sources.
"""
import os
import re
import shutil
import sys
import zipfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ae_assets
import ae_geonodes
import ae_materials

PKG = "auto_environment"
manifest = open(os.path.join(HERE, "addon", "blender_manifest.toml")).read()
version = re.search(r'^version\s*=\s*"([^"]+)"', manifest, re.M).group(1)
stage = os.path.join(HERE, "build", PKG)
shutil.rmtree(os.path.join(HERE, "build"), ignore_errors=True)
os.makedirs(stage)

# 1. the library: generator + everything it references, nothing else
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
M = ae_materials.build_presets()
colls = ae_assets.build_presets(M)
ng = ae_geonodes.build({"terrain": M["terrain"], "water": M["water"], "ground": M["ground"], "foam": M["foam"],
                        "debug": M["debug"], "colls": colls, "plants": ae_assets.plant_collections()})
ng.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(stage, "ae_library.blend"), compress=True)

# 2. the add-on files
for src, dst in (("addon/__init__.py", "__init__.py"), ("addon/blender_manifest.toml", "blender_manifest.toml"),
                 ("ae_scene.py", "ae_scene.py"), ("ae_demo_mesh.py", "ae_demo_mesh.py"), ("LICENSE", "LICENSE")):
    shutil.copy(os.path.join(HERE, src), os.path.join(stage, dst))

# 3. zip with the files at the top level, as Blender's "Install from Disk" expects
os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
out = os.path.join(HERE, "dist", f"{PKG}-{version}.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(os.listdir(stage)):
        if not name.endswith(".blend1"):
            z.write(os.path.join(stage, name), name)
print("PACKAGED", out, round(os.path.getsize(out) / 1e6, 2), "MB")
