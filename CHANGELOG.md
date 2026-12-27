# Changelog

Every change to AutoEnvironment, newest first. Each version that changed the look was scored by an
independent art review against photos of the real places (1 to 5; the target is 4). One image per version is
in [docs/history/](docs/history/).

## 1.8.0 - 2026-12-27: real falling water

### Changed
- **Waterfalls rebuilt** from what CodeWorld learned about falling water. Water leaves the rock clear, turns white as it
  falls, and tears into clumps and threads that stretch as they speed up. Heavy water outruns fine spray.
- Mist at the foot, and steam where lava meets the sea, are real clouds that light passes through (before: soft balls).
- Drops are thrown up where water lands hard.
- **The water moves.** Play the timeline: it falls at real speed (at 24 frames a second), and the landscape is not worked
  out again.
- Gorse is yellow again, and dry grass runs together instead of standing in dots (both from plant-lab).

### Known issues
- A fall seen from near makes the picture slower to render.
- Splash drops blink in place instead of flying. Rivers between falls are still thin, and lava does not move yet.

## 1.7.0 - 2026-12-27: six more rocks

### Added
- Weathered basalt (Fluted Volcanic Cliffs, Coral Lagoon), hoodoo mudstone, banded gneiss (Glacial Fjord), dolomite,
  golden limestone with honeycomb holes, and shale ledges (Layered Canyon, Arctic): the second order from texture-lab.
  Every geology now has a rock that was made for it or that fits it. 42 surfaces in total.

### Fixed
- Brick-like joints on dolomite, limestone and canyon walls. Texture-lab found the cause.

## 1.6.0 - 2026-12-27: real plants

### Added
- **Real plants from plant-lab** in all 24 geologies, in place of the round stand-ins: spruce, fir, larch, birch,
  aspen, pinyon, juniper, sea almond, banana, tree fern, coconut palm, eucalyptus, heather, gorse, sagebrush, prickly pear, hibiscus, moss, fern and six grasses.
  No two have quite the same colour.
- Two switches under *Plants and Rocks*. Renders use the real plants. The viewport keeps the light stand-ins unless you
  turn on *Detailed Plants in Viewport*, which is slow.
- `plant_bridge.py` brings plants in; `plants/plants.json` lists them.

### Fixed
- A flat sheet whose edge stood above the sea ended in a ragged, hanging rim. It now ends in a cliff.
- Black specks in dense trees: making a landscape now lets Cycles look through 64 layers of leaves.
- Fresh lava no longer grows a lawn.

### Known issues
- The download grew from 37 MB to 75 MB.
- Gorse looks rust brown from afar (fixed in 1.8.0), and some geologies still have one kind of tree. Both are on order in plant-lab.

## 1.5.0 - 2026-12-26: every surface made to order

### Added
- All 20 surfaces ordered from texture-lab are in, 36 in total. New: slate that follows its folds, karst with rain
  grooves, chalk with flints, basalt columns, tuff with pebbles, badlands clay, thin-bedded flagstone, pink granite,
  glacier ice, black sand, coral shingle, coral reef, desert pavement, red soil, short turf and tundra.
- A tide line on sea rock: weed and mussels, then barnacles, then black lichen, by height above the sea.
- Orange sea lichen is now real round crusts, on cliffs and on loose boulders.

### Changed
- Colour and height of a surface share one picture, which halves the texture reads.

### Known issues
- The download grew from 23 MB to 37 MB.
- Six geologies borrow a rock that is not quite theirs until the second order is made (fluted cliffs, hoodoos, fjord,
  dolomite, limestone stacks, canyon).
- Plants are still our own stand-ins (fixed in 1.6.0).

## 1.4.0 - 2026-12-26: close-up surfaces from texture-lab

### Added
- Sixteen surfaces from texture-lab (our own, made by code) give rock, gravel, sand and forest floors real detail up
  close. Each geology keeps its own colours and the detail fades with distance.
- Lichen and moss grow in patches on the rock and on loose boulders, by share and by shade.
- Beach shingle and broken scree are now two different surfaces.
- Ropy lava, desert sandstone with tilted layers, and wind-carved old snow: the first three surfaces made to our order.
- `texture_bridge.py` brings surfaces in; `textures/order_for_texture_lab.json` lists 20 we asked for, 17 still to be made.

### Changed
- Orange and grey lichen bands break up into crusts instead of flat patches.
- Limestone, flagstone, dolomite, canyon and arctic cliffs show real beds with chipped blocks.
- Lava streams are a little thicker, and the pale net on old lava is gone.
- Slate and hoodoos lost their brick-like joints. The white band at the foot of the sandstone is softer.
- No green moss in the caves of desert geologies.

### Fixed
- Sea foam seen close up was a net of cells. It is now torn lace with bubbles.

### Known issues
- Close-up renders take about 40% longer than in 1.3.0. The download grew from 12 to 23 MB.
- Glacier ice, basalt columns, badlands clay, tuff, slate, chalk, karst and others use stand-in surfaces until their own are made.

## 1.3.0 - 2026-12-25: running water, live lava, thick ice, real leaves

Not yet scored by an independent art review.

### Added
- **Flows** (`ae_flows.py`, new *Flows* input): water and lava are traced down the finished terrain under gravity.
  Threads slide along the rock, leave it at a lip, fall free, and raise spray, surf and steam. Glacial Fjord and
  Fluted Volcanic Cliffs get waterfalls; Lava Coast gets glowing streams that run into the sea.
- **Glaciers are real ice**: they fill the valleys to about two thirds of their depth, end in a snout, and have
  crevasses cut into the surface, blue ice on steep faces and bands of carried rock.
- A blocky granite pattern: flat-faced blocks along one joint set, each slab broken at its own heights.

### Changed
- Lava Coast rebuilt: long smooth flows with ropy skin instead of round lumps.
- Broadleaf trees, jungle, junipers and shrubs have leaves instead of smooth blobs.
- Chalk Cliffs: flint seams have uneven spacing and break into separate nodules.
- Limestone Stacks and Flagstone Cliffs use the layered-bed pattern (uneven beds, ledges, blocks) instead of evenly
  spaced lines.
- Columnar Basalt: benches of uneven height, lighter rock.
- Navajo Sandstone: the white waterline ring is a thin band; no hard colour stripes across the summit.
- Granite Coast and Orange-Lichen Granite: blocky cliffs.
- Geologies share their plant meshes, so the download stays about the same size.

### Known issues
- Flows are still, not animated.

## 1.2.0 - 2026-12-25: the geology library is complete (24)

Not yet scored by an art review.

### Added
- **Granite Domes** (Yosemite): bald domes peeling in curved shells, sheer walls with dark water streaks, conifers, clear lake.
- **Sandstone Fins** (Arches NP): rows of parallel red walls, some pierced by freestanding arches, desert floor (no sea).
- **Dolomite Spires** (Tre Cime di Lavaredo): pale level-bedded towers over white scree, spruce, alpine lake.
- **Granite Spires** (Torres del Paine, Fitz Roy): tall granite needles with dark slate caps, snow, milky glacial lake.
- **Hoodoos** (Bryce Canyon): clusters of banded orange and white pinnacles below a pine plateau (no sea).
- **Tuff Chimneys** (Cappadocia): smooth cream cones, many under a dark balanced cap stone (no sea).
- **Layered Canyon** (Grand Canyon): staircase of red and cream cliffs and rubble slopes, side canyons, muddy river.
- **Badlands** (Badlands NP, Zabriskie Point): knife ridges and rills in banded clay, almost no plants (no sea).
- **Folded Slate Coast** (Tintagel, Hartland Quay): dark beds bent into folds across the sea cliffs, green tops.
- **Fluted Volcanic Cliffs** (Nā Pali): knife ridges and deep flutes in red-brown lava under green growth.
- **Lava Coast** (Hawaiʻi, Lanzarote): low black lava flows to the sea, black sand, almost no plants.
- **Glacial Fjord** (Geirangerfjord, Milford Sound): high dark walls out of deep water, broad hanging valleys, waterfalls, spruce.
- **Arctic Layered Mountains** (Svalbard): level beds in cliff-and-slope steps, glaciers in the valleys, tundra, no trees.
- **Coral Lagoon** (Bora Bora): green volcanic island in a turquoise lagoon with a ring reef and palm islets.
- `ae_landform.py`: gullies that branch down the slope, layered cliff-and-slope steps, spires and cones, parallel
  fins with arches cut through them, balanced cap stones, and a ring reef with a lagoon.
- Four rock patterns (massive sheeted granite, level beds, folded beds, lava) and three rock shaders.
- Waterfalls and glacier ice, painted on the terrain where valleys meet steep walls or hold ice.
- `dev_render.py`: quick test renders that rebuild only the generator and terrain shaders.

### Fixed
- A pale sheet with a stepped edge on the sea around every shore: the haze was also applied to the fully
  transparent part of the foam.
- Granite Coast and Orange-Lichen Granite no longer have the crossing diagonal joints that quilted smooth
  domes. They use the new sheeted pattern. Both look different from 1.1.0.
- Granite Boulders and Orange-Lichen Granite: only shore boulders are enlarged, not those on slopes.
- The demo island's reef has no abrupt edge.

### Changed
- The generator is split into node groups (constants, rock patterns). Packaging takes about 1 minute, was 4.
- `audit_run.sh` covers every geology.

### Known issues
- Waterfalls are a surface colour, not moving water or separate geometry.
- Glaciers are a surface too: they colour the valley floor but add no ice thickness.
- Lava Coast is the plainest of the set: its flows read weakly from a distance.

## 1.1.0 - 2026-12-16: new geologies, agent guide

Not yet scored by the art review.

### Added
- **Orange-Lichen Granite** (Bay of Fires, Tasmania): rounded granite headlands and boulders crusted
  bright orange from the splash zone up, white quartz sand, clear turquoise water, coastal heath.
- **Sandstone Mesas** (Monument Valley): sheer red walls over debris aprons, flat tops, a red desert
  floor to the horizon instead of a sea, sparse juniper, pinyon and sage.
- **Limestone Stacks** (Twelve Apostles, Durdle Door): golden layered limestone, sheer cliffs under a flat
  grassy plateau, stacks with undercut bases, sandy coves, blue-green water.
- **Flagstone Cliffs** (Cliffs of Moher): dark thinly bedded sandstone and shale ribbed with ledges, green
  grass to the edge, boulder beaches, dark Atlantic water.
- **Granite Boulders** (Anse Source d'Argent, Seychelles): giant rounded pink-grey boulders on the sand and in
  the shallows, fluted by tropical rain, white coral sand, very clear turquoise water, palms and forest.
- A coconut palm stand-in (`make_palm`), used by the new `palm` tree family.
- Per-geology settings for the new looks: lichen band height and cover, lichen on loose boulders, how
  much rock pattern stays on gentle slopes, extra talus for debris aprons, sandstone bleaching, calcite
  crust on fluted rock, giant shore boulders, and "no sea" (a desert floor at Sea Level).
- `AGENTS.md`, `CLAUDE.md`, `ae_render.py` (mesh file in, render out), `list_inputs.py` and
  `docs/inputs.md`.
- Pebbles for a new geology take their colours from its rock unless given their own.
- The chalk shader's grey patches and freshly eroded faces now follow the geology's own rock colours
  (they were fixed off-white). Chalk Cliffs looks the same.

### Known issues
- The crossing diagonal joints of the granite style still quilt smooth domes, in both granite geologies.
- Granite Boulders also makes the talus boulders on slopes five times larger, not only the shore boulders.
- The Monument Valley shale apron has no banding yet.

## 1.0.1 - 2026-12-16: works on any mesh, usable viewport

First hands-on test (Blender 5.2.2 LTS on a cloud PC) found 1.0.0 unusable: far too slow, almost impossible
to select anything, purple in the viewport, and it only really worked on a dense grid.

### Added
- **Make Landscape** works on any selected mesh: a plane, a cube, a modelled shape, at any size, open or
  closed, rotated or scaled. The mesh is rebuilt at real scale inside the object (*Real-World Width*,
  250 m by default) and the object is scaled down by the same factor, so it keeps its size and place.
- **New Flat Plane**: a single quad that is already a seabed; cut it up and pull land out of it.
- **Remove Landscape**.
- Closed meshes keep their sides; only open sheets are skirted and trimmed.
- Sea level, tree line and snow line are set from the shape's height when the landscape is made.
- A simple second shader on every material for Blender's realtime engine, and a Solid-view colour.
- Support for Blender 5.1.
- `visual_test.py`: renders Make Landscape on a cube, a pulled plane and a modelled shape.

### Fixed
- **Purple viewport.** The terrain shader read about 40 attributes and the realtime engine refused it
  ("uses too many attributes"). Reproduced here, then fixed: the full shader now feeds Cycles only.
- **Could not select anything.** The landscape was drawn over the mesh in Edit Mode. It is now hidden while
  editing unless *Live While Editing* is on.
- **Unusably slow.** The viewport drew 3 to 5 million triangles of grass, pebbles and scree and rebuilt at
  1.5 to 2 m detail. Ground cover is now off in the viewport (*Viewport Grass and Pebbles*), new
  landscapes start at *Draft* (3 m), and the landform grid follows the viewport detail. The demo rebuilds
  in about 3.5 s instead of 14 s on a 2-core CPU, with a few hundred instances instead of about 10,000.
- The foam sheet no longer shows as white slabs in Solid view.

### Changed
- Removed New Blockout Grid and Add to Selected Mesh; Make Landscape and New Flat Plane replace them.
- Haze, water depth and view-distance effects are divided by the object's scale, so a scaled-down
  landscape renders like the full-size one (checked: mean difference 4 to 8 of 255 per channel).

### Demo film
- Re-rendered with the 1.0.1 generator, so the torn edges of the old cut are gone.
- New segment: a default cube, a plane with a few faces pulled up, and a sphere, cube and cone pushed
  together, each shown as Solid view draws them and then after Make Landscape (tower karst, Navajo
  sandstone, chalk cliffs). Rendered through the add-on itself by `film_anymesh.py`.
- The finale is shorter to make room; the film is still 60 seconds. `film_all.sh` runs the whole pipeline.

### Tested
- `test_addon.py` passes on Blender 5.1.2, 5.2.6 LTS and 5.3.0. The zip is built with 5.1.2.
- Granite Coast re-audited on the new generator: 0 overlaps, 0 folds.
- Not tested: Blender's window itself, GPU rendering, the "full render preview was broken" report (no
  details yet).

## 1.0.0 - 2026-12-16: installable add-on

### Added
- **Blender extension** `auto_environment`, installed from `dist/auto_environment-1.0.0.zip` with
  Install from Disk. The generator, its materials and its stand-in plants and rocks ship in
  `ae_library.blend` inside the zip and are appended the first time they are needed.
- **Sidebar panel** (3D Viewport > N > AutoEnv) with the Geology and View dropdowns and 26 of the 66
  settings in five groups. All settings stay on the modifier.
- Operators: **New Blockout Grid** (also in Add > Mesh), **Add to Selected Mesh**, **Demo Island**,
  **Sun, Sky and Colour Setup**, and **Draft / Normal / Fine** viewport quality.
- **Update While Editing** toggle in the panel.
- `package_addon.py` builds the zip; `test_addon.py` installs it headless, runs every operator, evaluates
  all five geologies and resolves every sidebar input.
- GPL-3.0-or-later licence and SPDX headers.

### Changed
- New modifiers start at 2 m viewport detail (was 1.5 m), about 8 s per update instead of 14 s on the
  demo with a 2-core CPU.

### Tested
- `test_addon.py` passes on Blender 5.2.6 LTS and 5.3.0. The zip is built with 5.2.6 so both can read it.
- Not tested: the panel's appearance in Blender's window, GPU rendering, Blender 5.1 and older.

### Not changed
- The generator and the five presets are the same as 0.6.0, so the art-review scores stand.
- The demo film still shows the 0.5.0 look.

## 0.6.0 - 2026-12-16: artifact audit and Clean Re-mesh

A measured audit of every preset's terrain at render resolution (about 1.1 million triangles each) found
faces overlapping and folding through each other in all five. Cause: rock relief, the wave notch and the
silhouette pull moved the surface after it was meshed.

| Preset | Overlapping face pairs | Fold-overs | Inward shading normals |
|---|---|---|---|
| Granite Coast | 7,364 → 0 | 2,352 → 0 | 2,026 → 1 |
| Columnar Basalt | 821 → 0 | 6,973 → 0 | 4,081 → 3 |
| Chalk Cliffs | 38 → 0 | 670 → 0 | 199 → 0 |
| Navajo Sandstone | 3,212 → 0 | 1,109 → 0 | 1,147 → 2 |
| Tower Karst | 384 → 0 | 1,561 → 0 | 1,286 → 0 |

Full numbers: [docs/audit/](docs/audit/). Picture: [docs/artifact_audit_before_after.jpg](docs/artifact_audit_before_after.jpg).

### Added
- **Clean Re-mesh** (Shape panel, on by default). After all displacement the surface is closed, converted
  back to a volume and meshed once more, so it cannot cross itself. Gaps and blades thinner than one voxel
  are sealed or removed, zero-area faces are welded, and loose points and stray shells are deleted. Every
  `ae_*` mask is carried over from the old surface.
- `ae_audit.py` and `audit_run.sh`: count overlaps, folds, loose shells, holes, non-manifold edges,
  degenerate and sliver triangles, and inward shading normals.
- `audit_render.py` and `audit_render_run.sh`: render each preset textured and with every material replaced
  by plain clay.

### Fixed
- Water shader exceeded Cycles' closure limit ("Maximum number of closures exceeded: 77 > 64"). Its two
  volume nodes are now one; the water renders the same.
- Basalt: broken column pieces stood on cliff rims like fence posts. They now lie on their sides.
- Basalt: column outlines smeared into a quilted mosaic on oblique faces. They fade there, and cross
  joints are kept to walls.
- Boulders, scree and cliff slabs were faceted low-poly hulls. They are subdivided and relaxed so they
  shade smoothly.
- Grass tufts on near-vertical walls read as specks of dirt. Grass stops at about 55 degrees.
- The re-mesh stage silently lost its closing slab because a later variable reused the name `cap`.

### Changed
- A full-resolution update of the 256 m demo takes about 160 s on 2 CPU cores, up from about 135 s.
- Rock detail finer than about two voxels is slightly softer.

### Not checked
- The after-fix audit of the final file was run on Granite Coast only. The other four were audited on the
  same terrain code just before the last material and rock-asset changes.
- Scatter (trees, shrubs, rocks) was checked by eye, not measured.
- The demo film was not re-rendered.

## 0.5.0 - 2026-12-08: Cave Style and the demo film

### Added
- **Cave Style** slider (Landform panel, 0 to 1). At 0 caves and overhangs stay exactly as modelled. At 1
  the cave stays where it was put but takes the rock's own shape: granite joint slot, basalt arched cave
  (at most 14 m), chalk narrow arch (at most 13 m), sandstone rounded alcove, karst 3.5 m tidal notch.
- One-minute demo film, 1280×720 with a synthesised soundtrack: the blockout is pulled out in five moves
  and bursts into the geologies. `film_render.py`, `film_jobs.json`, `film_run.sh`, `film_make.py`.
- `ae_demo_mesh.build_demo_bmesh(stage, t)` builds the blockout part-way through its five pulls.

### Not reviewed
- This version was not scored by the art review.

## 0.4.0 - 2026-12-07: Landform reshape

Review round 3: granite 3, basalt 3, chalk 3, sandstone 2.5, karst 3.5 (average 3.0, was 2.8).

### Added
- **Landform** and **Landform Scale** (Landform panel). Each geology reshapes the blockout's height and
  outline at full tier scale before any rock detail: granite whalebacks, basalt lava-flow benches of about
  9 m, chalk downland behind one sheer sea wall, sandstone domes, karst towers split by drowned corridors.
  Landform 0 returns the blockout unchanged. Modelled caves and overhangs are kept.
- No trees within 40 m of the sea on the granite coast.
- Joints, slots and alcoves fade to smooth slab on moderate slopes.

### Reviewer notes still open
- Summit relief dropped in every preset; granite and sandstone share one dome skyline.
- Basalt benches are too regular; the chalk hill is too steep for downland.

## 0.3.0 - 2026-12-07: silhouette shaping

Review round 2: granite 2.5, basalt 3, chalk 2.5, sandstone 2.5, karst 3.5 (average 2.8, was 2.4).

### Added
- **Silhouette** panel: Softness, Soft Radius, Thin Feature Protection. The surface is pulled toward a
  heavily smoothed copy of the solid, by different amounts on the coast and inland per geology.
- Shore rules: basalt column pavement stepping into the sea, a 12 m sandstone bathtub ring with no plants
  below it, karst scrub on walls up to about 88 degrees, chalk grass on scarps up to about 42 degrees.
- Cliff rocks only sit on ledges.

### Fixed
- The demo's sea stacks were built narrower than intended (4 × 2 m instead of 6 × 6 m), and carving ate
  thin features. Stacks now keep their width; carving and the pull are capped at 10% of local thickness
  per side.

## 0.2.0 - 2026-12-07: five geologies

Review round 1: granite 2, basalt 3, chalk 2, sandstone 2, karst 3 (average 2.4).

### Added
- **Geology** dropdown with five presets, each with its own rock pattern, shader, water, shore and plants:
  Granite Coast, Columnar Basalt, Chalk Cliffs, Navajo Sandstone, Tower Karst.
- **Natural Variety** panel: sun-facing and shaded slopes, wind exposure and lean, drainage hollows.
- **View** dropdown: Final, Zones, Slope, Height.
- A library of 24 candidate geologies to build one at a time (now [ROADMAP.md](ROADMAP.md)).

## 0.1.0 - 2026-12-06: first build

### Added
- The pull-geometry generator for Blender 5.x: a blockout sheet is fused into a solid, weathered and
  re-meshed, then every point is classified by height above sea level, slope, enclosure, convexity and
  distance to sea and cliffs.
- Zones: seabed, shingle, beach, splash zone, meadow, forest, scree, cliff, talus, alpine, snow, cave.
- Granite-style jointed rock, scatter of procedural trees, shrubs, grass and rocks, a sea with depth
  colour and shoreline foam, sun and sky, four demo cameras, Cycles renders.
