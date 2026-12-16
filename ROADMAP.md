# Roadmap

A snapshot of the project tracker as of 2026-12-16 (version 1.1.0).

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
| Granite Coast | 3 / 5 | Smooth one side only and keep lee and sea faces at 70-85° with 4-8 m block steps; replace the crossing joint lattice with surface-parallel sheeting plus one vertical set |
| Columnar Basalt | 3 / 5 | Bench height random 6-25 m with 3-20 m setbacks; talus or turf on 30-50% of each riser; column pavement 0.5-1.5 m |
| Chalk Cliffs | 3 / 5 | Cap inland slope at 8-15° and undulate the cliff crest; deeper arch (now a shallow recess); broken, irregular flint bands |
| Navajo Sandstone | 2.5 / 5 | Convex 15-35° cap over a 75-90° wall; joints incised 0.5-1 m; bleach ring at most 15% of height |
| Tower Karst | 3.5 / 5 | Open water in the corridors; tower height 0.5-2× with height:width at least 1.5; less canopy on steep faces; better shrub stand-ins |

All presets: keep more of the summit's height through the landform reshape.

## Where we paused (2026-12-16)
- Next geology to build: **#6 Granite domes and big walls** (Yosemite), then the rest of the table in order.
- The five geologies added in 1.1.0 have not had an art review yet.
- Still to do from earlier: a hands-on test of the add-on in Blender's window, the granite diagonal-joint
  fix, and the open fixes per preset listed above.

## Geology library
Built so far: 10 of 24. The other 14 are built in this order, quickest first. Estimates are working time to
the standard of the current five; reaching 4/5 adds about 1 to 2 hours each.

| Order | Geology | Real places | Estimate | Why |
|---|---|---|---|---|
| 1 | Orange-lichen granite | Bay of Fires | done in 1.1.0 | Granite with rounder forms and an orange lichen palette |
| 2 | Sandstone mesas and buttes | Monument Valley | done in 1.1.0 | Sandstone over a sloping shale apron |
| 3 | Limestone stacks and arches | Twelve Apostles, Durdle Door | done in 1.1.0 | Chalk rules with golden layered limestone |
| 4 | Layered flagstone cliffs | Cliffs of Moher | done in 1.1.0 | Flat-lying beds: basalt-style benches, sedimentary rock |
| 5 | Tropical granite boulders | Anse Source d'Argent | done in 1.1.0 | Granite boulders with flutes, plus a palm tree |
| 6 | Granite domes and big walls | Yosemite | 3-4 h | Exfoliation sheets, large talus |
| 7 | Sandstone fins and arches | Arches NP | 3-4 h | Parallel fins, freestanding arches |
| 8 | Dolomite spires | Tre Cime | 3-4 h | Pale towers over scree cones |
| 9 | Granite spires | Torres del Paine, Fitz Roy | 3-4 h | Vertical towers, dark caps |
| 10 | Hoodoos | Bryce Canyon | 3-4 h | Pinnacles under caprocks |
| 11 | Volcanic tuff chimneys | Cappadocia | 3-4 h | Soft cones under hard caps |
| 12 | Layered canyon | Grand Canyon | 3-4 h | Cliff-slope staircase of many layers |
| 13 | Badlands | Badlands NP, Zabriskie Point | 3-4 h | Dense rills, banded colour, no plants |
| 14 | Folded slate coast | Tintagel | 3-4 h | Steeply folded layers |
| 15 | Volcanic fluted cliffs | Nā Pali | 3-4 h | Knife ridges and deep vertical flutes |
| 16 | Lava coast | Hawaiʻi, Lanzarote | 3-4 h | Lava-flow surfaces, black sand |
| 17 | Glacial fjord | Geirangerfjord, Milford Sound | 5-8 h | U-shaped valleys, hanging valleys, waterfalls |
| 18 | Arctic layered mountains | Svalbard | 5-8 h | Glaciers, huge scree aprons |
| 19 | Coral atoll | Maldives, Bora Bora | 5-8 h | Reefs, lagoons, very low islands |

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
