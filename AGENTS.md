# AutoEnvironment: guide for AI agents

AutoEnvironment turns any mesh into a landscape in a real-world geology. It is a Blender add-on: one
Geometry Nodes modifier ("AutoEnvironment") that rebuilds the mesh at real scale, then classifies every
surface by height above the sea, slope and exposure. From that it makes cliffs, beaches, forest, scree and
caves in the chosen rock style, and scatters plants and rocks. The look is only right in Cycles.

Read this file before driving it. The full input reference is [docs/inputs.md](docs/inputs.md).

## Pick a way in

| Situation | Use |
|---|---|
| You have a shell and want images | `ae_render.py`: one command, mesh file in, PNG out |
| You are writing Python against `bpy` (headless) | Load the add-on from the zip, then the operators below |
| You drive a user's open Blender (Blender MCP, Python console) | Install the zip once, then the operators below |

Requirements: Blender 5.1 or newer, or the `bpy` wheel for Python 3.13 (`pip install bpy==5.1.2`, `5.2.x` or
`5.3.x`). Tested on 5.1.2, 5.2.6 LTS and 5.3.0, CPU only.

## 1. One command: `ae_render.py`

```
python ae_render.py --shape cube --geology "Tower Karst" --width 110 --out karst.png
python ae_render.py --mesh island.glb --geology "Chalk Cliffs" --out chalk.png --save-blend chalk.blend
python ae_render.py --list          # geology names and every input name
```

- `--mesh`: `.obj .glb .gltf .fbx .ply .stl`, or `file.blend:ObjectName`. All meshes in the file are
  joined. Files are read as Y-up; add `--z-up` for OBJ, PLY or STL files written Z-up.
- `--shape cube|plane|demo` instead of a file. `demo` is the 256 m demo island.
- `--width`: real-world width of the shape in metres (default 250).
- `--set "Input Name=value;..."`: any input in [docs/inputs.md](docs/inputs.md).
- `--detail`: render detail in metres. 0.6 is the default, 0.4 is full quality and about 3 times slower,
  and 1.2 suits quick previews.
- `--camera=az,el,dist`: degrees from +X, degrees above the horizon, distance in shape-widths. Write it
  with `=` when it starts with a minus sign (`--camera=-60,9,2.2`).
- `--res`, `--samples`, `--lens`.

Run `python ae_render.py --help` for the rest.

## 2. Python API

### Load the add-on

Headless, straight from the zip (this is what `ae_render.py` does):

```python
import bpy, sys, zipfile, tempfile, os
tmp = tempfile.mkdtemp()
zipfile.ZipFile("dist/auto_environment-1.6.0.zip").extractall(os.path.join(tmp, "auto_environment"))
sys.path.insert(0, tmp)
import auto_environment as AE
AE.register()
```

In a user's Blender, install the zip once (Edit > Preferences > Get Extensions > Install from Disk, or
`bpy.ops.extensions.package_install_files(filepath=..., repo="user_default")`). Then find the module:

```python
import sys
AE = next(m for n, m in sys.modules.items() if n.endswith(".auto_environment") or n == "auto_environment")
```

When installed, the module is `bl_ext.user_default.auto_environment`.

### Operators

| Operator | What it does |
|---|---|
| `bpy.ops.autoenv.make(size=250.0, underwater=0.08)` | Turns the active mesh into a landscape. Any mesh, any size, open or closed. `size` is its real-world width in metres. |
| `bpy.ops.autoenv.plane(size=250.0, shown=10.0)` | Adds one flat quad that is already a landscape (seabed just under water), at the 3D cursor. |
| `bpy.ops.autoenv.demo()` | Adds the 256 m demo island, with sun, sky and a camera if the scene has none. |
| `bpy.ops.autoenv.lighting()` | Low warm sun, physical sky, Cycles, AgX. Replaces the world. Also syncs the haze to the object's scale. |
| `bpy.ops.autoenv.preview(level='DRAFT')` | Viewport detail: `DRAFT` 3 m, `NORMAL` 2 m or `FINE` 1.2 m. Renders are unaffected. |
| `bpy.ops.autoenv.remove()` | Takes the landscape off the active object. |

All of them need an active object in Object Mode; `make` switches to Object Mode itself.

### Helpers

```python
mod = AE.find_modifier(ob)                    # the AutoEnvironment modifier on an object, or None
AE.set_input(mod, "Geology", "Chalk Cliffs")  # any input by its name, in any Blender version
AE.get_input(mod, "Sea Level")
AE.input_ids(mod.node_group)                  # {name: socket identifier}
AE.sync_scale(ob)                             # after scaling the object yourself
```

Always use `set_input`. Raw modifier properties differ between versions: dropdowns are numbers in 5.1 and
names in 5.2+, and 5.2+ keeps inputs under `mod.properties.inputs`.

### Recipe: a modelled shape to a render

```python
import bpy, bmesh
me = bpy.data.meshes.new("rock"); bm = bmesh.new()
bmesh.ops.create_cube(bm, size=2.0); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new("rock", me); bpy.context.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.autoenv.make(size=110.0)              # a 110 m landform, still 2 m in the scene
bpy.ops.autoenv.lighting()
mod = AE.find_modifier(ob)
AE.set_input(mod, "Geology", "Tower Karst")
AE.set_input(mod, "Render Voxel Size", 0.6)
# add a camera, then:
sc = bpy.context.scene; sc.cycles.samples = 32
sc.render.filepath = "/tmp/out.png"; bpy.ops.render.render(write_still=True)
```

## How it thinks about the mesh

- **Up is the object's local Z.** Rotate the object, not the view, if the land comes out sideways.
- **Real scale inside, any size outside.** `make` rescales the mesh data to `size` metres and scales the
  object down by the same factor, so it keeps its place and size in the scene. All lengths you set
  (Sea Level, Tree Line, Render Voxel Size) are real metres in the object's own space.
- **Sea Level** is a height in that space. `make` puts it a little above the lowest point. Below it is
  seabed and above it is land.
- **Closed meshes keep their sides. Open sheets** (a plane, a grid) are treated as ground that continues
  below, and trimmed at their edge. Open meshes that are not ground-like (a tube without caps) get
  curtains down to the floor, so close holes first.
- **Editing:** reshape the mesh in Edit Mode as usual. The landscape is hidden while editing and rebuilds
  on leaving Edit Mode, unless the modifier's `show_in_editmode` is on.

## Time (2 CPU cores, 256 m demo island)

| Step | Time |
|---|---|
| Viewport rebuild at DRAFT / NORMAL / FINE | about 3.5 / 8 / 14 s |
| Render rebuild at Render Voxel Size 1.2 / 0.6 / 0.4 | about 30 s / 1.5 min / 3 min |
| Cycles, 1280x720, 32 samples | 1 to 3 min |

Time grows with area divided by voxel size squared. For a 1 km shape, use a voxel of 1 m or more. To stay
inside tool time limits, preview at `--detail 1.2 --samples 8 --res 640x360`, and do one render per
command.

## What you will see

- **Solid view:** flat colours; trees and big rocks only.
- **Material Preview / EEVEE:** a simple colour-by-zone shader (grass, rock, sand, snow, seabed). It is
  not the real look.
- **Cycles:** the real look. Judge results only from Cycles renders.
- **View** input: `Zones`, `Slope` or `Height` colour-codes what the system decided. Use it to debug.
- Grass, pebbles and scree are left out of the viewport (`Viewport Ground Cover` = 0). Renders include them.

## Checking your work

```
python test_addon.py dist/auto_environment-1.6.0.zip                     # every operator, all geologies
python visual_test.py dist/auto_environment-1.6.0.zip out cube,plane,modelled BLENDER_WORKBENCH,CYCLES
PY=python ./audit_run.sh mytag                                           # geometry faults per geology
```

`ae_audit.py` should report 0 self-intersecting pairs and 0 folds for every geology. After any change to
the generator, run `test_addon.py` on the oldest supported Blender (5.1).

## Changing the add-on

| To change | Edit | Then |
|---|---|---|
| A geology's numbers, colours, plants, water | `ae_geology.py` (one dict per geology) | `python package_addon.py` |
| Rock patterns (joints, columns, beds, flutes) | `ae_rockstyles.py` | same |
| Shaders | `ae_materials.py` | same |
| The generator (zones, landform, scatter, sea) | `ae_geonodes.py` | same, then the audit |
| Sidebar, operators | `addon/__init__.py` | same |
| Stand-in plants and rocks | `ae_assets.py` | same |

Build the zip with the oldest supported Blender (5.1.2), so that every newer version can read its library.
Every input needs a description: the sidebar and [docs/inputs.md](docs/inputs.md) show it.
Regenerate that reference with `python list_inputs.py` after `python build.py --out AutoEnvironment.blend`.

## Known limits

- Waterfalls and lava (`Flows` input) are still geometry, not animated. They add a few seconds to a rebuild; set
  `Flows` to 0 to switch them off.
- The art-review scores per geology are in [ROADMAP.md](ROADMAP.md); none has reached the 4/5 target yet.
- Trees, shrubs and rocks are procedural stand-ins.
- The sea is a finite box (`Ocean Extent`); at low angles its far edge can show, so raise it.
- One landscape scale per file: haze and water depth follow the landscape made or synced last.
- Not tested: GPU rendering, Blender older than 5.1, the official Blender MCP server.

## Textures: the bridge to texture-lab

- `SURFACES` in `ae_geology.py` says which surface each geology uses. Files are in `textures/`.
- To refresh or add one: edit `textures/surfaces.json`, then `python texture_bridge.py PATH_TO_TEXTURE_LAB name,name`,
  then `python package_addon.py`.
- Missing surfaces go in `textures/order_for_texture_lab.json`. A copy goes to `orders/autoenvironment.json` in
  texture-lab, whose session makes them and sets `status` to `ready`.
- Plants, leaves and bark come from plant-lab, not from here or texture-lab.

## Plants: the bridge to plant-lab

- `assets` in `ae_geology.py` names the plant family per slot. `plants/plants.json` says which plants make a family.
- To refresh: `python plant_bridge.py PATH_TO_PLANT_LAB` (needs bpy 5.1, Pillow, node), then `python package_addon.py`.
- Renders use the real plants (`Real Plants`), the viewport uses light stand-ins (`Real Plants in Viewport` is off).
- Your own plants: fill *Trees Lowland*, *Trees Highland*, *Shrubs* or *Grass* with a collection. That overrides both.
- Wishes go in `orders/autoenvironment.json` in plant-lab.
