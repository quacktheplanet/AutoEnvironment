# Roadmap

A snapshot of the project tracker as of 2026-12-16 (version 1.0.0).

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

## Geology library
Built so far: 5 of 24.

| # | Geology | Real places | Status |
|---|---|---|---|
| 1 | Granite coast | Lofoten, Land's End, Bohuslän | Built, in review |
| 2 | Columnar basalt coast | Giant's Causeway, Reynisfjara, Fingal's Cave | Built, in review |
| 3 | Chalk cliffs | Étretat, Dover, Seven Sisters, Rügen | Built, in review |
| 4 | Sandstone canyon walls | Zion, Coyote Buttes, Antelope Canyon | Built, in review |
| 5 | Sandstone mesas and buttes | Monument Valley | Backlog |
| 6 | Tower karst seascape | Hạ Long Bay, Phang Nga Bay, El Nido | Built, in review |
| 7 | Limestone stacks and arches | Twelve Apostles, Durdle Door, Ponta da Piedade | Backlog |
| 8 | Layered flagstone cliffs | Cliffs of Moher | Backlog |
| 9 | Volcanic fluted cliffs | Nā Pali Coast | Backlog |
| 10 | Lava coast | Hawaiʻi Island, Lanzarote | Backlog |
| 11 | Glacial fjord | Geirangerfjord, Milford Sound | Backlog |
| 12 | Granite domes and big walls | Yosemite | Backlog |
| 13 | Tropical granite boulders | Anse Source d'Argent | Backlog |
| 14 | Hoodoos | Bryce Canyon | Backlog |
| 15 | Badlands | Badlands NP, Zabriskie Point | Backlog |
| 16 | Layered canyon | Grand Canyon | Backlog |
| 17 | Dolomite spires | Tre Cime | Backlog |
| 18 | Volcanic tuff chimneys | Cappadocia | Backlog |
| 19 | Sandstone fins and arches | Arches NP | Backlog |
| 20 | Coral atoll | Maldives, Bora Bora | Backlog |
| 21 | Arctic layered mountains | Svalbard | Backlog |
| 22 | Granite spires | Torres del Paine, Fitz Roy | Backlog |
| 23 | Folded slate coast | Tintagel, North Cornwall | Backlog |
| 24 | Orange-lichen granite | Bay of Fires | Backlog |
