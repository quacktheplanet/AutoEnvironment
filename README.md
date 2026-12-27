# AutoEnvironment

Pull geometry out of a mesh in Blender and get a landscape. One Geometry Nodes modifier reads every
surface's height above sea level, its slope, how enclosed it is, and how far it is from the sea and from
cliffs. From that it builds seabed, beach, meadow, forest, scree, cliff, cave and snow, in the style of a
chosen real-world geology, and scatters matching plants and rocks. It renders in Cycles.

![Five geologies from one blockout](docs/presets.jpg)

The same blockout in the first five geologies (left: wide view, right: sea cave). A one-minute demo film is in
[docs/AutoEnvironment_Demo.mp4](docs/AutoEnvironment_Demo.mp4).

**Status:** version 1.6.0, a free Blender add-on under GPL-3.0-or-later. 24 geology presets. Needs
Blender 5.1 or newer; tested on 5.1.2, 5.2.6 LTS and 5.3.0, on CPU. See [CHANGELOG.md](CHANGELOG.md) for
what changed and when, and [ROADMAP.md](ROADMAP.md) for what is next.

## Install
1. Download [dist/auto_environment-1.6.0.zip](dist/auto_environment-1.6.0.zip). Do not unzip it.
2. In Blender: Edit > Preferences > Get Extensions. Open the menu at the top right, choose
   **Install from Disk** and pick the zip.
3. In the 3D Viewport press **N** and open the **AutoEnv** tab.

## Quick start
1. Model anything, at any size: a plane, a cube, a shape you built. Or click **New Flat Plane**.
2. Select it and click **Make Landscape**.
3. Pick a **Geology** and adjust the sliders.
4. To reshape it, press Tab, edit the mesh as usual (extrude, grab, rotate, inset, knife), and press Tab
   again. The landscape rebuilds when you leave Edit Mode.

![Make Landscape on a cube, a pulled plane and a modelled shape](docs/make_landscape_any_mesh.jpg)

- **Your mesh stays your mesh.** The landscape is a modifier on it. In Edit Mode you see and select your own
  geometry; turn on **Live While Editing** to watch the landscape update as you work.
- **Any size works.** *Real-World Width* (250 m by default) says how big the shape is as a landform. The
  object keeps its size and place in your scene; internally it is rebuilt at real scale and scaled back
  down, so a 2 m cube becomes a 250 m sea stack that still measures 2 m.
- **Open or closed.** A closed mesh keeps its sides. An open sheet such as a plane is treated as ground
  that carries on below, and is trimmed at its edge.
- **Up is the object's Z axis,** and the sea starts a little above the lowest point. Move it with
  *Sea Level*, or switch it off with *Show Sea*.
- **Demo Island** builds the 256 m demo with a sun, sky and camera.

The sidebar shows the 28 settings that matter most. All 70 are on the modifier in Properties > Modifiers.

**What you see in each viewport mode**
- *Solid:* the landscape in flat colours, trees and big rocks only.
- *Material Preview:* a simple colour-by-zone shader (grass, rock, sand, snow, seabed).
- *Rendered with Cycles:* the full shaders. This is the real look.

**Speed.** Each rebuild of the demo island takes about 3.5 s at *Draft* viewport quality on a 2-core CPU,
8 s at *Normal* and 14 s at *Fine*. A full-quality render rebuild takes about 3 minutes on that machine.
Grass, pebbles and scree are left out of the viewport by default (they are several million triangles);
renders always include them.

## For AI agents and scripts
[AGENTS.md](AGENTS.md) explains how to drive the add-on from Python or through a Blender MCP: the operators,
`set_input`, timings and checks. `ae_render.py` goes from a mesh file to a rendered landscape in one command:

```
python ae_render.py --mesh island.glb --geology "Chalk Cliffs" --out chalk.png
```

## Build from source
```
python package_addon.py                          # dist/auto_environment-<version>.zip
python test_addon.py dist/auto_environment-1.6.0.zip
python visual_test.py dist/auto_environment-1.6.0.zip out cube,plane,modelled BLENDER_WORKBENCH,CYCLES
python build.py --out AutoEnvironment.blend      # the demo file with four cameras
```
These need a Python with the `bpy` wheel (`pip install bpy`), or run them with `blender -b -P <script>`.
`AutoEnvironment.blend` in this repository is that demo file (saved with Blender 5.1.2), ready to open
without installing anything.

## What is in this repository
| Path | What it is |
|---|---|
| `AGENTS.md`, `docs/inputs.md` | Guide for AI agents; every modifier input with its range |
| `ae_render.py`, `list_inputs.py` | Mesh file in, rendered landscape out; regenerate the input reference |
| `addon/` | The add-on: operators, sidebar panel and extension manifest |
| `package_addon.py`, `test_addon.py`, `visual_test.py` | Build the installable zip; test it headless; render what a user gets from ordinary shapes |
| `dist/` | The built add-on zip |
| `AutoEnvironment.blend` | The generator plus the demo island and cameras, ready to open |
| `build.py` | Rebuilds the `.blend` from the modules below |
| `ae_geonodes.py` | The Geometry Nodes generator: landform, zones, rock, clean re-mesh, scatter, sea |
| `textures/` | Close-up surfaces from texture-lab, the list of what we use (`surfaces.json`) and what we still want (`order_for_texture_lab.json`) |
| `plants/`, `plant_bridge.py` | Real plants from plant-lab, and the script that brings them in |
| `texture_bridge.py` | Bakes those surfaces from a texture-lab checkout. Run it again when recipes improve |
| `ae_flows.py` | Waterfalls and lava that run down the finished terrain |
| `ae_landform.py` | Landform shapes: gullies, layered steps, spires, fins and arches, cap stones, reefs |
| `ae_geology.py` | The 24 presets as data: one block of numbers, colours and plant families each |
| `ae_rockstyles.py` | Rock patterns per geology (joints, columns, beds, flutes) |
| `ae_materials.py` | Terrain, rock, water, foam and foliage shaders |
| `ae_assets.py` | Procedural stand-in trees, shrubs, grass and rocks |
| `ae_scene.py`, `ae_demo_mesh.py`, `ae_nodes.py` | Sun, sky and cameras; the demo blockout; a node-building helper |
| `render.py`, `make_sheet.py` | Headless renders of the demo cameras; the labelled comparison sheet |
| `ae_audit.py`, `audit_run.sh` | Measure the generated terrain for render-breaking faults |
| `audit_render.py`, `audit_render_run.sh` | Render each preset textured and as plain clay |
| `film_all.sh`, `film_finish.sh`, `film_render.py`, `film_jobs.json`, `film_run.sh`, `film_anymesh.py`, `film_make.py` | Render and cut the demo film (`PY=python ./film_all.sh`, resumable, about 2 hours on 2 CPU cores; `film_finish.sh` redoes only the any-mesh shots and the cut) |
| `docs/` | Images, the demo film, audit results, and one image per past version |

## Checking for artifacts
After any change to the generator, run the audit. It evaluates each preset at render resolution and counts
overlapping faces, fold-overs, loose pieces, holes, non-manifold edges, zero-area faces and shading normals
that face into the rock.

```
PY=python ./audit_run.sh mytag            # writes audit/mytag_<Preset>.json and audit/mytag.log
PY=python ./audit_render_run.sh audit/img # textured and clay renders of every preset
```

`PY` must be a Python that has the `bpy` wheel. The numbers for version 0.6.0 are in
[docs/audit/](docs/audit/) and summarised in the changelog. All five presets should report 0 overlapping
pairs and 0 folds.

![Before and after the clean re-mesh](docs/artifact_audit_before_after.jpg)

## Geology presets (the dropdown at the top of the modifier)
| Preset | Real references | What changes |
|---|---|---|
| Granite Coast | Lofoten, Land's End, Bohuslan | curved sheeting + one vertical joint set, black-lichen splash zone, spruce/fir, shingle |
| Columnar Basalt | Giant's Causeway, Reynisfjara, Fingal's Cave | colonnade/entablature flow units, hex columns (micro-displaced), black sand, moss, no trees |
| Chalk Cliffs | Etretat, Dover, Seven Sisters | sheer white walls, nodular flint bands, rain runnels, green algae base, flint shingle, milky water |
| Navajo Sandstone | Zion, Lake Powell, Coyote Buttes | cross-bedded dune sets, alcoves, slot joints, desert varnish, white "bathtub ring", juniper/pinyon/sage |
| Tower Karst | Ha Long Bay, Phang Nga, El Nido | deep waterline notch, solution flutes, pockets, jungle on steep faces, stalactites, emerald water |
| Orange-Lichen Granite | Bay of Fires | rounded granite crusted bright orange, white quartz sand, turquoise water, coastal heath |
| Sandstone Mesas | Monument Valley | sheer red walls over debris aprons, flat tops, red desert floor to the horizon (no sea) |
| Limestone Stacks | Twelve Apostles, Durdle Door | golden layered limestone, stacks with undercut bases, grassy plateau, sandy coves |
| Flagstone Cliffs | Cliffs of Moher | dark thin beds ribbed with ledges, grass to the edge, boulder beaches, Atlantic water |
| Granite Boulders | Anse Source d'Argent | giant rounded pink-grey boulders on the sand and in the shallows, palms, clear turquoise water |
| Granite Domes | Yosemite | bald domes peeling in curved shells, sheer walls with dark water streaks, conifers, clear lake |
| Sandstone Fins | Arches NP | rows of parallel red walls, some pierced by freestanding arches, desert floor (no sea) |
| Dolomite Spires | Tre Cime di Lavaredo | pale level-bedded towers over white scree, spruce, alpine lake |
| Granite Spires | Torres del Paine, Fitz Roy | tall granite needles with dark slate caps, snow, milky glacial lake |
| Hoodoos | Bryce Canyon | clusters of banded orange and white pinnacles below a pine plateau (no sea) |
| Tuff Chimneys | Cappadocia | smooth cream cones, many under a dark balanced cap stone (no sea) |
| Layered Canyon | Grand Canyon | staircase of red and cream cliffs and rubble slopes, side canyons, muddy river |
| Badlands | Badlands NP, Zabriskie Point | knife ridges and rills in banded clay, almost no plants (no sea) |
| Folded Slate Coast | Tintagel, Hartland Quay | dark beds bent into folds across the sea cliffs, green tops |
| Fluted Volcanic Cliffs | Nā Pali | knife ridges and deep flutes in red-brown lava under green growth |
| Lava Coast | Hawaiʻi, Lanzarote | low black lava flows to the sea, black sand, almost no plants |
| Glacial Fjord | Geirangerfjord, Milford Sound | high dark walls out of deep water, broad hanging valleys, waterfalls, spruce |
| Arctic Layered Mountains | Svalbard | level beds in cliff-and-slope steps, glaciers in the valleys, tundra, no trees |
| Coral Lagoon | Bora Bora | green volcanic island in a turquoise lagoon with a ring reef and palm islets |

![All 24 geologies, from the same blockout](docs/all_24_geologies.jpg)

Up close, with the surfaces made in texture-lab:

![All 24 geologies up close](docs/close_up_surfaces.jpg)

Only the first five have had an independent art review. Pictures of all of them are in
[docs/geologies/](docs/geologies/).

Each preset lives in `ae_geology.py` as one block of data (rock style, scales, palette, water, ecology,
proxy families). The full library and its build status are in [ROADMAP.md](ROADMAP.md). Adding a preset = one new block (plus a rock style if it needs a new pattern).

**Landform panel:** each geology first reshapes your blockout into the landform that rock really makes.
The top surface is sampled to a height grid, reshaped, and rebuilt as a solid; the air under overhangs and
in caves you modelled is cut back out, so your caves survive.
- **Landform** (0-1): 0 keeps your shape exactly; 1 is the full natural landform.
  - Granite Coast: tiers merge into glacier-smoothed whalebacks; sea walls stay steep.
  - Columnar Basalt: heights snap to ~9 m lava-flow benches with steep risers.
  - Chalk Cliffs: everything inland becomes rolling downland that ends in one sheer sea wall with a sharp
    top edge.
  - Navajo Sandstone: slickrock domes above sheer walls; bare rock on slopes above ~30 degrees.
  - Tower Karst: drowned corridors split the mass into separate steep towers with domed tops.
- **Landform Scale:** multiplies hill radius and tower spacing.
- **Cave Style** (0-1): 0 keeps your caves and overhangs exactly as modelled; 1 re-cuts them the way the
  rock forms caves. Your cave stays where you put it; only its shape changes.
  - Granite Coast: joint-guided slots (zawns) along *Joint Direction*; the rest of the overhang fills in.
  - Columnar Basalt: an arched cave, at most 14 m high.
  - Chalk Cliffs: narrow rounded arches, at most 13 m high.
  - Navajo Sandstone: a full-height alcove with a rounded roof.
  - Tower Karst: a tidal notch, 3.5 m above the water.
  - Values: `cave_keep`, `cave_slot`, `cave_slot_gap`, `cave_round` in `ae_geology.py`.
- Stacks and islets that are small next to the landform radius keep their own height.
- Per-preset values live in `ae_geology.py` (`macro`, `macro_r`, `macro_land`, `macro_terrace`,
  `macro_towers`, `macro_tower_size`, `macro_gap`, `cave_keep`).

**Silhouette panel:** a finer pass on top of the landform.
- **Softness** (x preset): pulls the surface toward a heavily smoothed copy of the solid. Flat extruded tiers
  become slopes, plateaus become downland, crests become domes or whalebacks. Each preset has its own coastal and
  inland amounts: chalk keeps a sheer sea wall with soft downland inland, sandstone domes everything, karst
  rounds only tower tops, and basalt keeps its benches. Covered rock (caves) is never softened.
- **Soft Radius** (x preset): the size of the smoothing, from 6 m (karst crowns) to 20 m (chalk downland).
- **Thin Feature Protection:** rock carving and the silhouette pull never cut more than 10% of the local thickness per side (measured by a ray cast
  through the rock), so stacks, fins and arches keep their width. Features thinner than the softening radius round off
  instead of collapsing.
- **Clean Re-mesh** (Shape panel, on by default): after the silhouette pull, rock relief and wave notch have
  moved the surface, it is closed, turned back into a volume and meshed once more. A surface made this way
  cannot cross itself, so there are no overlapping faces, folds or inward-facing shading normals. Gaps and
  blades thinner than one voxel are sealed or removed, zero-area faces are welded, and loose points and
  stray shells are deleted. Every mask is carried over from the old surface. Leave it on for renders;
  turning it off saves roughly 30 s per full-resolution update on the demo.
- **Shore rules:** basalt replaces beaches with a column pavement stepping into the sea. Sandstone gets a
  12 m white "bathtub ring" with no plants below it. Karst scrub clings to walls up to ~88 degrees. Chalk keeps
  grass on scarps up to ~42 degrees.

**View dropdown:** Final, Zones (colour-coded classification), Slope, Height (with 5 m contours).
Use it while sculpting to see exactly what the system decided and why.

**Natural Variety panel:**
- **Sun Side / Aspect Strength:** sunny slopes get a higher snow line and drier grass; shaded slopes get
  moss and a lower snow line. In dry presets the forest moves into the shade.
- **Wind From / Wind Strength:** exposed windward rims lose trees, and trees lean downwind.
- **Drainage:** hollows on slopes become damp gullies with lusher plants.

**Close-ups:** fine rock detail (column edges, flint nodules, cross-bed laminae, karst flutes, granite grain)
comes from each preset's rock shader and renders as per-pixel bump by default. For true micro-displacement
(crisp silhouettes in extreme close-ups), enable the *MicroDisplacement* modifier for render and set the
terrain material's Displacement to "Displacement and Bump". It dices adaptively at 2 px, but on a full
256 m island it needs roughly 16–32 GB of RAM. *Micro Detail* scales it either way.

## How it works (every edit)
1. **Fuse.** *Plan Warp* bends ruler-straight extrusion edges. The sheet is closed into a solid and
   converted to an SDF volume, so extrusions may overlap, fold or overhang.
   - **Landform.** The geology reshapes the solid at full landform scale (see the Landform panel).
2. **Weather.** *Weathering* (SDF mean) rounds crests. *Talus Fill* (SDF fillet) fills concave feet. The
   result is re-meshed evenly at *Render / Viewport Voxel Size*.
3. **Measure.**
   - slope, from smoothed normals
   - height above *Sea Level*
   - convexity
   - **enclosure**: 5 rays (up and 4 oblique); 3 or more hits means cave
   - distance to the nearest cliff
   - distance to open water
4. **Zone.** Every threshold is broken up with noise.
   - Seabed, then shingle in the spray zone and sand only in gentle coves.
   - The **splash zone** is bare rock with black lichen, up to *Splash Height*. It fades out with
     distance from the sea.
   - Meadow and forest. Trees keep a *Cliff Setback* from rims and grow taller away from exposed edges.
     Krummholz grows in the rim band.
   - Scree, cliff, talus apron, granite slabs on convex ground, alpine, snow, cave, ledges.
5. **Rock.** Each geology has its own rock style in `ae_rockstyles.py`: granite joint sets and sheeting,
   basalt columns in flow units, chalk bedding with flint bands, sandstone cross-beds and slot joints,
   karst flutes and pockets.
   - *Joint Direction* turns the joint frame; *Feature Size*, *Rock Relief* and *Big Forms* scale it.
   - Joints, slots and alcoves fade to smooth slab on slopes under about 50-68 degrees.
   - A *Wave Notch* is cut where rock meets the sea.
   - Openings are protected: near caves, displacement can only carve inward.
   - **Clean Re-mesh** then rebuilds the displaced surface so it cannot overlap itself.
6. **Scatter.** Trees, shrubs, grass, boulders, scree, shingle pebbles, cliff slabs and stalactites, from
   the geology's own proxy families. Grass does not grow on walls steeper than about 55 degrees.
7. **Sea.**
   - A water volume coloured by depth (absorption), with wind-aligned waves.
   - Reflections blur with distance.
   - Surf foam forms a ribbon whose width comes from the distance to the shore, wider against cliffs.

Every mask is stored as an `ae_*` point attribute: `ae_cliff`, `ae_beach`, `ae_shingle`, `ae_splash`,
`ae_lichen`, `ae_snow`, `ae_cave`, `ae_joint`, `ae_block`, `ae_carve`, `ae_sea_dist`, `ae_cliff_dist` and
others. The terrain shader reads them, and your own shaders (or an Unreal material, after export) can too.

## Swapping in real assets
Put your own assets into the `AE_Assets/*` collections, or point the *Assets* inputs at your own
collections. Each object is one variant and is picked at random. Origins should sit at the base, +Z up,
in metres. **Cliff Rocks** are aligned to the joint direction: model them with their long axis on +X and
their face on +Z. Photoscanned cliff pieces there give the biggest jump in quality.

## Performance
- Editing uses *Viewport Voxel Size* (1.5 m) and *Viewport Scatter* (15 %).
- Renders always use full settings (0.4 m voxels, 100 % scatter).
- On the 256 m demo, a full-resolution evaluation takes about 160 s on 2 CPU cores (about 30 s of that is
  the Clean Re-mesh). A workstation is several times faster.
- Turn **Show Scatter** off while blocking out big shapes.

## Scale
The demo compresses vertical zones (tree line 42 m, snow 64 m) to fit a 256 m island. For real mountains,
set real Tree Line and Snow Line values and use a coarser voxel size.

## Known limits
- Independent art review scores the presets 2.5 to 3.5 out of 5 against photos of the real places; the
  target is 4. The open fixes per preset are in [ROADMAP.md](ROADMAP.md).
- Trees, shrubs and rocks are procedural stand-ins. Up close the shrubs read as smooth green blobs. Swap in
  scanned assets for final quality.
- Clean Re-mesh softens rock detail finer than about two voxels. Use a smaller *Render Voxel Size* for
  crisper close-ups.
- Scatter is only checked by eye: trees or rocks can still intersect each other.
- The water surface is flat geometry with bump waves. For low hero angles, add an Ocean modifier.
- There is no automatic wave-cut platform or seabed skirt yet; shape the shallows in the input mesh.
- The add-on's operators and inputs are covered by an automated test, which cannot open Blender's window.
  Layout problems in the sidebar are possible; please report them.
- Solid view shows the whole terrain in one colour, and Material Preview shows a simplified shader. Only a
  Cycles render shows the real materials.
- The sea is a finite sheet (*Sea Size*). From high cameras its far edge is visible.
- One file has one landscape scale: haze and water depth follow the landscape made or synced last
  (Scene > Sun, Sky and Colour Setup re-syncs).
- Open meshes that are not ground-like sheets (a tube without caps, a head with eye holes) get curtains
  from their open edges down to the floor. Close the holes first.
- Only CPU rendering has been tested.

## Licence
GPL-3.0-or-later. See [LICENSE](LICENSE).

Support this project: [ko-fi.com/madebynodev](https://ko-fi.com/madebynodev)
