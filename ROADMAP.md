# Roadmap

A snapshot of the project tracker as of 2026-12-27 (version 1.8.0).

## Phases
| # | Phase | Item | Status |
|---|---|---|---|
| 1 | Core | Pull-geometry environment generator | Done |
| 2 | Core | Geology dropdown and 5 presets | Done |
| 3 | Core | Natural variety and View dropdown | Done |
| 4 | Silhouette | Per-geology silhouette shaping | Done |
| 5 | Silhouette | Independent re-review of all 5 presets | Done |
| 6 | Silhouette | Per-preset landform reshape | Done |
| 7 | Silhouette | Per-preset caves and landform variety | In build: Cave Style is done; the items below are open |
| 8 | Silhouette | Artifact audit and Clean Re-mesh | Done |
| 9 | Biome blending | Per-point geology weights, so two or more geologies share one scene | Next |
| 10 | Biome blending | Blend modes: painted mask, gradient, noise mosaic, by height, by distance from sea, by influence object | Next |
| 11 | Biome blending | Natural transitions: contacts follow strata, joints and valleys; plants interfinger; debris spills downhill | Next |
| 12 | Biome blending | Blended rock and materials per point | Next |
| 12b | Surfaces | Close-up textures from texture-lab, through `texture_bridge.py` | Done: 42 in use in 1.7.0, both orders are in |
| 12c | Plants | Real trees, shrubs and grass from plant-lab, replacing the stand-ins, through `plant_bridge.py` | Done in 1.6.0; more kinds are on order |
| 12d | Falling water | Waterfalls that tear, stretch and move; mist and steam as real clouds | Done in 1.8.0. Next: streams on the ground, moving lava |
| 13 | Large scale | Climate gradients over hundreds to thousands of km (temperature, rainfall, rain shadow) | Backlog |
| 14 | Large scale | Geologic provinces map | Backlog |
| 15 | Large scale | Scale-aware detail and tiling | Backlog |
| 16 | Plugin | Blender add-on: installable extension, sidebar panel, blockout and demo buttons | Done in 1.0.0 |
| 16b | Plugin | Preset browser with thumbnails, mask painting, bake, export | Backlog |
| 17 | Plugin | Presets as shareable files | Backlog |
| 18 | Unreal | Port the rules to Unreal 5 (Landscape, PCG, runtime material) | Backlog |

## Open fixes on the built presets
Scores are from review round 3 (version 0.4.0). Versions 0.5.0 and 0.6.0 have not been re-scored.

| Preset | Score | Open fixes |
|---|---|---|
| Granite Coast | 3 / 5 | Smooth one side only and keep lee and sea faces at 70-85° with 4-8 m block steps; (crossing joints replaced in 1.2.0) |
| Columnar Basalt | 3 / 5 | Bench height random 6-25 m with 3-20 m setbacks; talus or turf on 30-50% of each riser; column pavement 0.5-1.5 m |
| Chalk Cliffs | 3 / 5 | Cap inland slope at 8-15° and undulate the cliff crest; deeper arch (now a shallow recess); broken, irregular flint bands |
| Navajo Sandstone | 2.5 / 5 | Convex 15-35° cap over a 75-90° wall; joints incised 0.5-1 m; bleach ring at most 15% of height |
| Tower Karst | 3.5 / 5 | Open water in the corridors; tower height 0.5-2× with height:width at least 1.5; less canopy on steep faces; better shrub stand-ins |

All presets: keep more of the summit's height through the landform reshape.

## Where we are (2026-12-27)
- 1.4.0 and 1.5.0 give every geology its own close-up surfaces from texture-lab. Both orders are in (26 surfaces).
  New wishes go in `orders/autoenvironment.json` in that repo. 1.6.0 puts plant-lab's
  plants in every geology.
- The geology library is complete: 24 of 24 are built. 1.3.0 reworked the weakest: lava, waterfalls, glaciers,
  chalk, limestone, flagstone, basalt, granite, sandstone and all broadleaf plants.
- Next: an art review of the 19 geologies added since 1.1.0 (and of the re-patterned granite), then biome
  blending (phase 9).
- Still open: a hands-on test of the add-on in Blender's window, and the fixes per preset listed above.

## Geology library
All 24 are built. This was the build order. Reaching 4/5 in review is estimated at 1 to 2 hours each.

| Order | Geology | Real places | Estimate | Why |
|---|---|---|---|---|
| 1 | Orange-lichen granite | Bay of Fires | done in 1.1.0 | Granite with rounder forms and an orange lichen palette |
| 2 | Sandstone mesas and buttes | Monument Valley | done in 1.1.0 | Sandstone over a sloping shale apron |
| 3 | Limestone stacks and arches | Twelve Apostles, Durdle Door | done in 1.1.0 | Chalk rules with golden layered limestone |
| 4 | Layered flagstone cliffs | Cliffs of Moher | done in 1.1.0 | Flat-lying beds: basalt-style benches, sedimentary rock |
| 5 | Tropical granite boulders | Anse Source d'Argent | done in 1.1.0 | Granite boulders with flutes, plus a palm tree |
| 6 | Granite domes and big walls | Yosemite | done in 1.2.0 | Exfoliation sheets, large talus |
| 7 | Sandstone fins and arches | Arches NP | done in 1.2.0 | Parallel fins, freestanding arches |
| 8 | Dolomite spires | Tre Cime | done in 1.2.0 | Pale towers over scree cones |
| 9 | Granite spires | Torres del Paine, Fitz Roy | done in 1.2.0 | Vertical towers, dark caps |
| 10 | Hoodoos | Bryce Canyon | done in 1.2.0 | Pinnacles under caprocks |
| 11 | Volcanic tuff chimneys | Cappadocia | done in 1.2.0 | Soft cones under hard caps |
| 12 | Layered canyon | Grand Canyon | done in 1.2.0 | Cliff-slope staircase of many layers |
| 13 | Badlands | Badlands NP, Zabriskie Point | done in 1.2.0 | Dense rills, banded colour, no plants |
| 14 | Folded slate coast | Tintagel | done in 1.2.0 | Steeply folded layers |
| 15 | Volcanic fluted cliffs | Nā Pali | done in 1.2.0 | Knife ridges and deep vertical flutes |
| 16 | Lava coast | Hawaiʻi, Lanzarote | done in 1.2.0 | Lava-flow surfaces, black sand |
| 17 | Glacial fjord | Geirangerfjord, Milford Sound | done in 1.2.0 | U-shaped valleys, hanging valleys, waterfalls |
| 18 | Arctic layered mountains | Svalbard | done in 1.2.0 | Glaciers, huge scree aprons |
| 19 | Coral atoll | Maldives, Bora Bora | done in 1.2.0 | Reefs, lagoons, very low islands |

### Built
| Geology | Real places | Review score |
|---|---|---|
| Granite coast | Lofoten, Land's End, Bohuslän | 3 / 5 |
| Columnar basalt coast | Giant's Causeway, Reynisfjara, Fingal's Cave | 3 / 5 |
| Chalk cliffs | Étretat, Dover, Seven Sisters, Rügen | 3 / 5 |
| Sandstone canyon walls | Zion, Coyote Buttes, Antelope Canyon | 2.5 / 5 |
| Tower karst seascape | Hạ Long Bay, Phang Nga Bay, El Nido | 3.5 / 5 |
| Orange-lichen granite | Bay of Fires | not reviewed |
| Sandstone mesas | Monument Valley | not reviewed |
| Limestone stacks | Twelve Apostles, Durdle Door | not reviewed |
| Flagstone cliffs | Cliffs of Moher | not reviewed |
| Granite boulders | Anse Source d'Argent | not reviewed |
| Granite Domes | Yosemite | not reviewed |
| Sandstone Fins | Arches NP | not reviewed |
| Dolomite Spires | Tre Cime di Lavaredo | not reviewed |
| Granite Spires | Torres del Paine, Fitz Roy | not reviewed |
| Hoodoos | Bryce Canyon | not reviewed |
| Tuff Chimneys | Cappadocia | not reviewed |
| Layered Canyon | Grand Canyon | not reviewed |
| Badlands | Badlands NP, Zabriskie Point | not reviewed |
| Folded Slate Coast | Tintagel, Hartland Quay | not reviewed |
| Fluted Volcanic Cliffs | Nā Pali | not reviewed |
| Lava Coast | Hawaiʻi, Lanzarote | not reviewed |
| Glacial Fjord | Geirangerfjord, Milford Sound | not reviewed |
| Arctic Layered Mountains | Svalbard | not reviewed |
| Coral Lagoon | Bora Bora | not reviewed |
