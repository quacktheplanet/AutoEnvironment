# SPDX-License-Identifier: GPL-3.0-or-later
"""Geology presets: one block of data per real-world rock / coast type.

Each preset drives four layers of the system:
  gn       -> constants inside the Geometry Nodes group (rock style, scales, ecology multipliers)
  palette  -> ground-layer colours of that preset's terrain material
  rock     -> which rock-surface shader (pattern, colour, micro-displacement) and its colours
  water    -> absorption / scattering of the sea or lake
  assets   -> which proxy families fill each scatter slot

Adding a library entry = adding one dict here (plus a rock style if it needs a new pattern).
"""

STYLE_GRANITE, STYLE_BASALT, STYLE_CHALK, STYLE_SANDSTONE, STYLE_KARST = range(5)

PRESETS = [
    dict(
        key="granite", name="Granite Coast",
        ref="Lofoten (Norway), Land's End (Cornwall), Bohuslan (Sweden)",
        gn=dict(style=STYLE_GRANITE, feature=3.5, relief=1.6, big=5.0, notch=1.0, weather=0,
                trees=0.35, trees_high=0.8, shrubs=1.0, grass=1.0, boulders=1.0, pebbles=1.0,
                stalactites=0.0, cliffrocks=1.0, steep_veg=0.0, dryness=0.2, slab=1.0, micro=0.06, pavement=0.0, soft_tops=0.0, splash=0.8, shrub_scale=0.45, soft_coast=0.2, soft_inland=0.55, soft_radius=10.0, scree_off=0, cliff_off=0,
                macro=0.85, macro_r=14.0, macro_land=2.5, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=1000.0, cave_slot=4.5, cave_slot_gap=13.0, cave_round=0.8, tree_sea_gap=40.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.05, 0.092, 0.025), (0.11, 0.13, 0.045), (0.16, 0.15, 0.07)),
                     floor=((0.05, 0.036, 0.02), (0.03, 0.05, 0.014)),
                     alpine=((0.16, 0.135, 0.07), (0.10, 0.10, 0.05)),
                     sand=((0.30, 0.255, 0.18), (0.40, 0.35, 0.26)),
                     gravel=((0.10, 0.092, 0.08), (0.24, 0.225, 0.2)),
                     seabed=(0.12, 0.11, 0.09), splash=(0.032, 0.032, 0.03), lichen=(0.42, 0.19, 0.04)),
        rock=dict(light=(0.23, 0.215, 0.195), mid=(0.13, 0.122, 0.112), dark=(0.055, 0.051, 0.047),
                  accent=(0.36, 0.29, 0.21)),
        water=dict(absorb=(0.12, 0.55, 0.65), density=0.5, scatter=(0.15, 0.42, 0.42), sdensity=0.016),
        assets=dict(trees="spruce", trees_high="fir", shrubs="heath", grass="temperate", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="basalt", name="Columnar Basalt",
        ref="Giant's Causeway (N. Ireland), Reynisfjara (Iceland), Fingal's Cave (Staffa)",
        gn=dict(style=STYLE_BASALT, feature=0.6, relief=1.0, big=4.0, notch=0.6, weather=-1,
                trees=0.0, trees_high=0.0, shrubs=1.4, grass=1.0, boulders=0.9, pebbles=0.9,
                stalactites=0.0, cliffrocks=0.0, steep_veg=0.0, dryness=0.3, slab=0.0, micro=0.09, pavement=1.0, soft_tops=0.0, splash=1.0, shrub_scale=1.0, soft_coast=0.0, soft_inland=0.1, soft_radius=6.0, scree_off=0, cliff_off=0,
                macro=1.0, macro_r=7.0, macro_land=2.0, macro_terrace=9.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=14.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=3.8, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.07, 0.11, 0.02), (0.12, 0.13, 0.04), (0.18, 0.15, 0.07)),
                     floor=((0.06, 0.09, 0.02), (0.05, 0.07, 0.02)),
                     alpine=((0.12, 0.12, 0.05), (0.07, 0.08, 0.04)),
                     sand=((0.03, 0.029, 0.028), (0.055, 0.052, 0.05)),
                     gravel=((0.03, 0.03, 0.03), (0.07, 0.068, 0.065)),
                     seabed=(0.03, 0.03, 0.03), splash=(0.02, 0.02, 0.02), lichen=(0.35, 0.33, 0.12)),
        rock=dict(light=(0.085, 0.082, 0.08), mid=(0.05, 0.049, 0.048), dark=(0.022, 0.021, 0.021),
                  accent=(0.13, 0.1, 0.075)),
        water=dict(absorb=(0.1, 0.45, 0.55), density=0.7, scatter=(0.1, 0.3, 0.35), sdensity=0.012),
        assets=dict(trees="none", trees_high="none", shrubs="moss", grass="iceland", rocks="column",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="chalk", name="Chalk Cliffs",
        ref="Etretat (Normandy), Dover & Seven Sisters (England), Ruegen (Germany)",
        gn=dict(style=STYLE_CHALK, feature=1.6, relief=0.35, big=2.5, notch=0.5, weather=-2,
                trees=0.0, trees_high=0.0, shrubs=1.2, grass=1.4, boulders=0.25, pebbles=1.6,
                stalactites=0.0, cliffrocks=0.0, steep_veg=0.0, dryness=0.2, slab=0.0, micro=0.05, pavement=0.0, soft_tops=0.0, splash=1.0, shrub_scale=0.8, soft_coast=0.0, soft_inland=0.9, soft_radius=20.0, scree_off=9, cliff_off=8,
                macro=1.0, macro_r=28.0, macro_land=3.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=13.0, cave_slot=8.0, cave_slot_gap=26.0, cave_round=3.4, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.05, 0.10, 0.025), (0.08, 0.12, 0.035), (0.14, 0.14, 0.06)),
                     floor=((0.05, 0.04, 0.02), (0.04, 0.06, 0.015)),
                     alpine=((0.12, 0.12, 0.06), (0.09, 0.1, 0.05)),
                     sand=((0.22, 0.21, 0.19), (0.38, 0.36, 0.33)),
                     gravel=((0.18, 0.17, 0.16), (0.5, 0.49, 0.46)),
                     seabed=(0.32, 0.33, 0.29), splash=(0.09, 0.13, 0.05), lichen=(0.45, 0.4, 0.2)),
        rock=dict(light=(0.72, 0.71, 0.66), mid=(0.58, 0.57, 0.52), dark=(0.35, 0.35, 0.31),
                  accent=(0.035, 0.032, 0.03)),
        water=dict(absorb=(0.2, 0.75, 0.8), density=0.35, scatter=(0.55, 0.85, 0.8), sdensity=0.06),
        assets=dict(trees="broadleaf", trees_high="none", shrubs="gorse", grass="lush", rocks="hull",
                    pebbles="flint", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="sandstone", name="Navajo Sandstone",
        ref="Zion & Lake Powell (Utah), Coyote Buttes (Arizona)",
        gn=dict(style=STYLE_SANDSTONE, feature=6.0, relief=0.9, big=6.0, notch=0.5, weather=0,
                trees=0.45, trees_high=0.6, shrubs=1.3, grass=0.35, boulders=0.6, pebbles=0.5,
                stalactites=0.0, cliffrocks=0.3, steep_veg=0.0, dryness=1.0, slab=1.8, micro=0.05, pavement=0.0, soft_tops=0.0, splash=4.0, shrub_scale=1.0, soft_coast=0.45, soft_inland=0.85, soft_radius=12.0, scree_off=-10, cliff_off=-16,
                macro=0.9, macro_r=15.0, macro_land=2.5, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=1000.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=4.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.08, 0.09, 0.035), (0.14, 0.13, 0.06), (0.22, 0.18, 0.09)),
                     floor=((0.22, 0.10, 0.045), (0.14, 0.12, 0.06)),
                     alpine=((0.2, 0.16, 0.08), (0.16, 0.13, 0.07)),
                     sand=((0.40, 0.19, 0.085), (0.52, 0.28, 0.13)),
                     gravel=((0.24, 0.12, 0.06), (0.42, 0.24, 0.13)),
                     seabed=(0.25, 0.14, 0.07), splash=(0.55, 0.52, 0.47), lichen=(0.2, 0.12, 0.06), moss=0.0),
        rock=dict(light=(0.66, 0.38, 0.19), mid=(0.52, 0.2, 0.08), dark=(0.30, 0.1, 0.04),
                  accent=(0.045, 0.03, 0.02)),
        water=dict(absorb=(0.08, 0.6, 0.55), density=0.4, scatter=(0.1, 0.45, 0.4), sdensity=0.01),
        assets=dict(trees="juniper", trees_high="pinyon", shrubs="sage", grass="dry", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="karst", name="Tower Karst",
        ref="Ha Long Bay (Vietnam), Phang Nga Bay (Thailand), El Nido (Philippines)",
        gn=dict(style=STYLE_KARST, feature=2.5, relief=1.2, big=5.0, notch=1.25, weather=0,
                trees=2.2, trees_high=0.0, shrubs=2.6, grass=0.8, boulders=0.4, pebbles=0.4,
                stalactites=0.35, cliffrocks=0.3, steep_veg=1.0, dryness=0.0, slab=0.3, micro=0.08, pavement=0.0, soft_tops=1.0, splash=0.8, shrub_scale=1.2, soft_coast=0.3, soft_inland=0.6, soft_radius=6.0, scree_off=0, cliff_off=0,
                macro=1.0, macro_r=9.0, macro_land=1.5, macro_terrace=0.0, macro_towers=1.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=3.5, cave_slot=0.0, cave_slot_gap=20.0, cave_round=1.3, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.04, 0.09, 0.02), (0.07, 0.12, 0.03), (0.12, 0.13, 0.05)),
                     floor=((0.04, 0.04, 0.02), (0.03, 0.06, 0.015)),
                     alpine=((0.06, 0.1, 0.03), (0.05, 0.08, 0.03)),
                     sand=((0.42, 0.38, 0.28), (0.55, 0.5, 0.4)),
                     gravel=((0.18, 0.17, 0.15), (0.32, 0.31, 0.28)),
                     seabed=(0.25, 0.25, 0.18), splash=(0.09, 0.085, 0.07), lichen=(0.4, 0.22, 0.08)),
        rock=dict(light=(0.30, 0.29, 0.27), mid=(0.19, 0.185, 0.175), dark=(0.07, 0.07, 0.065),
                  accent=(0.018, 0.017, 0.016)),
        water=dict(absorb=(0.15, 0.8, 0.6), density=0.45, scatter=(0.3, 0.8, 0.6), sdensity=0.03),
        assets=dict(trees="tropical", trees_high="none", shrubs="tropical_shrub", grass="tropical",
                    rocks="hull", pebbles="round", stalactites="stalactite", cliffrocks="slab"),
    ),
    dict(
        key="lichen_granite", name="Orange-Lichen Granite",
        ref="Bay of Fires (Tasmania)",
        # Low rounded granite headlands and boulder fields, crusted bright orange from the splash zone up;
        # white quartz-sand beaches, clear turquoise water, coastal heath with a few trees behind the shore.
        gn=dict(style=STYLE_GRANITE, feature=4.5, relief=0.9, big=3.5, notch=0.4, weather=3,
                trees=0.12, trees_high=0.0, shrubs=1.5, grass=0.8, boulders=2.4, pebbles=0.35,
                stalactites=0.0, cliffrocks=0.5, steep_veg=0.0, dryness=0.45, slab=0.5, micro=0.05, pavement=0.0, soft_tops=0.6, splash=0.6, shrub_scale=0.55, soft_coast=0.7, soft_inland=0.85, soft_radius=9.0, scree_off=0, cliff_off=0,
                macro=0.95, macro_r=11.0, macro_land=2.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=3.0, cave_slot=3.0, cave_slot_gap=11.0, cave_round=1.5, tree_sea_gap=35.0, lichen_band=10.0, slope_rock=0.4, sea_show=1.0, talus_add=0, shore_boulders=0.4),
        palette=dict(grass=((0.07, 0.08, 0.035), (0.12, 0.12, 0.05), (0.19, 0.17, 0.09)),
                     floor=((0.08, 0.06, 0.03), (0.05, 0.06, 0.02)),
                     alpine=((0.16, 0.135, 0.07), (0.10, 0.10, 0.05)),
                     sand=((0.62, 0.60, 0.55), (0.76, 0.74, 0.69)),
                     gravel=((0.075, 0.07, 0.064), (0.2, 0.18, 0.165)),
                     seabed=(0.55, 0.55, 0.48), splash=(0.05, 0.05, 0.045), lichen=(0.62, 0.21, 0.025),
                     lichen_cover=0.9, lichen_strength=0.92, boulder_lichen=0.9),
        rock=dict(light=(0.27, 0.245, 0.225), mid=(0.17, 0.155, 0.142), dark=(0.065, 0.06, 0.055),
                  accent=(0.42, 0.30, 0.20)),
        water=dict(absorb=(0.25, 0.85, 0.85), density=0.28, scatter=(0.3, 0.75, 0.75), sdensity=0.04),
        assets=dict(trees="broadleaf", trees_high="none", shrubs="heath", grass="dry", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="mesa", name="Sandstone Mesas",
        ref="Monument Valley (Arizona / Utah)",
        # Sheer jointed De Chelly sandstone walls above long debris aprons of red shale; flat caprock tops;
        # red sand desert floor with sparse sage, juniper and pinyon. No sea: Sea Level is the desert floor.
        gn=dict(style=STYLE_SANDSTONE, feature=7.0, relief=0.6, big=5.0, notch=0.0, weather=1,
                trees=0.08, trees_high=0.1, shrubs=0.9, grass=0.35, boulders=1.2, pebbles=0.4,
                stalactites=0.0, cliffrocks=0.6, steep_veg=0.0, dryness=1.0, slab=1.0, micro=0.05, pavement=0.0, soft_tops=0.0, splash=0.0, shrub_scale=0.9, soft_coast=0.0, soft_inland=0.15, soft_radius=8.0, scree_off=-4, cliff_off=10,
                macro=0.6, macro_r=5.0, macro_land=1.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=6.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=3.0, tree_sea_gap=0.0, lichen_band=0.0, slope_rock=0.3, sea_show=0.0, talus_add=22, shore_boulders=0.0),
        palette=dict(grass=((0.24, 0.13, 0.065), (0.29, 0.16, 0.08), (0.34, 0.19, 0.09)),
                     floor=((0.30, 0.11, 0.045), (0.24, 0.12, 0.055)),
                     alpine=((0.2, 0.16, 0.08), (0.16, 0.13, 0.07)),
                     sand=((0.42, 0.15, 0.055), (0.55, 0.23, 0.09)),
                     gravel=((0.22, 0.085, 0.04), (0.36, 0.15, 0.07)),
                     seabed=(0.45, 0.17, 0.065), splash=(0.3, 0.12, 0.05), lichen=(0.3, 0.12, 0.05), moss=0.0),
        rock=dict(light=(0.56, 0.22, 0.085), mid=(0.42, 0.14, 0.05), dark=(0.2, 0.065, 0.03),
                  accent=(0.04, 0.025, 0.02), bleach=0.0),
        water=dict(absorb=(0.3, 0.45, 0.4), density=0.5, scatter=(0.3, 0.3, 0.25), sdensity=0.02),
        assets=dict(trees="juniper", trees_high="pinyon", shrubs="sage", grass="dry", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="limestone", name="Limestone Stacks",
        ref="Twelve Apostles (Victoria), Durdle Door (Dorset), Ponta da Piedade (Algarve)",
        # Soft golden limestone in horizontal beds: sheer cliffs under a flat grassy plateau, stacks with
        # undercut bases, arches and sea caves, sandy coves, blue-green Southern Ocean water, low coastal scrub.
        gn=dict(style=STYLE_CHALK, feature=1.2, relief=0.5, big=3.0, notch=1.0, weather=-1,
                trees=0.0, trees_high=0.0, shrubs=1.3, grass=1.2, boulders=0.5, pebbles=0.5,
                stalactites=0.0, cliffrocks=0.0, steep_veg=0.0, dryness=0.3, slab=0.3, micro=0.05, pavement=0.0, soft_tops=0.0, splash=1.0, shrub_scale=0.6, soft_coast=0.0, soft_inland=0.6, soft_radius=14.0, scree_off=6, cliff_off=6,
                macro=0.9, macro_r=18.0, macro_land=3.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=10.0, cave_slot=6.0, cave_slot_gap=22.0, cave_round=3.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.06, 0.10, 0.03), (0.10, 0.13, 0.04), (0.17, 0.16, 0.07)),
                     floor=((0.06, 0.05, 0.025), (0.05, 0.07, 0.02)),
                     alpine=((0.12, 0.12, 0.06), (0.09, 0.1, 0.05)),
                     sand=((0.48, 0.32, 0.15), (0.60, 0.43, 0.22)),
                     gravel=((0.2, 0.13, 0.06), (0.36, 0.24, 0.12)),
                     seabed=(0.42, 0.31, 0.17), splash=(0.12, 0.1, 0.06), lichen=(0.45, 0.35, 0.15)),
        rock=dict(light=(0.52, 0.31, 0.12), mid=(0.40, 0.225, 0.085), dark=(0.19, 0.10, 0.04),
                  accent=(0.24, 0.13, 0.055)),
        water=dict(absorb=(0.16, 0.62, 0.7), density=0.4, scatter=(0.3, 0.6, 0.6), sdensity=0.035),
        assets=dict(trees="none", trees_high="none", shrubs="heath", grass="lush", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="flagstone", name="Flagstone Cliffs",
        ref="Cliffs of Moher (Ireland), Kilkee (Ireland)",
        # Flat-lying dark sandstone, siltstone and shale in thin beds: sheer walls ribbed by ledges, green grass
        # to the very edge, boulder beaches at the foot, dark grey-green Atlantic water.
        gn=dict(style=STYLE_CHALK, feature=0.6, relief=1.6, big=3.0, notch=0.5, weather=-2,
                trees=0.0, trees_high=0.0, shrubs=0.5, grass=1.5, boulders=1.0, pebbles=1.0,
                stalactites=0.0, cliffrocks=0.6, steep_veg=0.0, dryness=0.1, slab=0.6, micro=0.06, pavement=0.0, soft_tops=0.0, splash=1.2, shrub_scale=0.6, soft_coast=0.0, soft_inland=0.5, soft_radius=14.0, scree_off=8, cliff_off=4,
                macro=0.9, macro_r=24.0, macro_land=3.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=8.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=2.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.04, 0.11, 0.02), (0.07, 0.14, 0.03), (0.12, 0.15, 0.05)),
                     floor=((0.04, 0.05, 0.02), (0.03, 0.06, 0.015)),
                     alpine=((0.1, 0.12, 0.05), (0.07, 0.09, 0.04)),
                     sand=((0.12, 0.11, 0.09), (0.2, 0.18, 0.15)),
                     gravel=((0.06, 0.055, 0.05), (0.16, 0.15, 0.13)),
                     seabed=(0.1, 0.1, 0.09), splash=(0.025, 0.025, 0.025), lichen=(0.4, 0.38, 0.2)),
        rock=dict(light=(0.2, 0.18, 0.15), mid=(0.12, 0.108, 0.09), dark=(0.04, 0.037, 0.032),
                  accent=(0.012, 0.011, 0.01)),
        water=dict(absorb=(0.1, 0.45, 0.55), density=0.6, scatter=(0.15, 0.35, 0.4), sdensity=0.02),
        assets=dict(trees="none", trees_high="none", shrubs="gorse", grass="lush", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="boulders", name="Granite Boulders",
        ref="Anse Source d'Argent (La Digue, Seychelles), Anse Lazio (Praslin)",
        # Huge rounded pink-grey granite boulders cut by deep vertical solution flutes and dark streaks,
        # white coral sand, very clear turquoise shallows, coconut palms and broadleaf forest behind.
        # Uses the fluted (karst) rock pattern: tropical rain flutes granite the same way.
        gn=dict(style=STYLE_KARST, feature=3.0, relief=1.1, big=4.0, notch=0.3, weather=4,
                trees=0.8, trees_high=1.0, shrubs=1.6, grass=0.6, boulders=2.6, pebbles=0.2,
                stalactites=0.0, cliffrocks=0.4, steep_veg=0.5, dryness=0.0, slab=0.3, micro=0.05, pavement=0.0, soft_tops=1.0, splash=0.4, shrub_scale=1.0, soft_coast=0.9, soft_inland=0.9, soft_radius=9.0, scree_off=0, cliff_off=0,
                macro=1.0, macro_r=9.0, macro_land=1.5, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=3.0, cave_slot=4.0, cave_slot_gap=9.0, cave_round=2.0, tree_sea_gap=0.0, lichen_band=2.0, slope_rock=0.3, sea_show=1.0, talus_add=0, shore_boulders=1.0),
        palette=dict(grass=((0.04, 0.1, 0.02), (0.07, 0.13, 0.03), (0.12, 0.14, 0.05)),
                     floor=((0.05, 0.045, 0.025), (0.035, 0.06, 0.015)),
                     alpine=((0.06, 0.1, 0.03), (0.05, 0.08, 0.03)),
                     sand=((0.74, 0.72, 0.66), (0.84, 0.82, 0.77)),
                     gravel=((0.2, 0.16, 0.14), (0.36, 0.3, 0.26)),
                     seabed=(0.68, 0.66, 0.58), splash=(0.05, 0.045, 0.04), lichen=(0.08, 0.07, 0.06)),
        rock=dict(light=(0.46, 0.31, 0.26), mid=(0.33, 0.21, 0.17), dark=(0.11, 0.07, 0.06),
                  accent=(0.03, 0.025, 0.022), calcite=0.0),
        water=dict(absorb=(0.3, 0.9, 0.88), density=0.2, scatter=(0.4, 0.85, 0.8), sdensity=0.05),
        assets=dict(trees="palm", trees_high="tropical", shrubs="tropical_shrub", grass="tropical", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="slab"),
    ),
]

SLOTS = ["Trees Lowland", "Trees Highland", "Shrubs", "Grass", "Boulders", "Scree", "Pebbles",
         "Stalactites", "Cliff Rocks"]


def names():
    return [p["name"] for p in PRESETS]


def get(key):
    return next(p for p in PRESETS if p["key"] == key)
