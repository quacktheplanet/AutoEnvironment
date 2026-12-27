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

(STYLE_GRANITE, STYLE_BASALT, STYLE_CHALK, STYLE_SANDSTONE, STYLE_KARST,
 STYLE_SHEET, STYLE_BEDDED, STYLE_FOLDED, STYLE_LAVA, STYLE_BLOCKY) = range(10)

# Landform operators (ae_landform.py) and zone offsets. Off unless a preset sets them.
GN_DEFAULTS = dict(
    gain=1.0,                 # vertical exaggeration of the averaged landform
    use_slope=0.0,            # 1 when gullies or slope-only spires need the downslope direction
    gully=0.0, gully_size=40.0, gully_u=0.0, gully_fine=1.0,   # depth (share of height), spacing (m), 0 V-shaped .. 1 glacial U
    strata=0.0, strata_cliff=0.6,                   # layer thickness (m), share of it that stands as cliff
    spire=0.0, spire_size=30.0, spire_base=0.3, spire_gap=0.04, spire_edge=0.3, spire_pow=1.0, spire_vary=0.4,
    spire_flat=0.0,                                 # blunter tops
    spire_min=6.0, spire_slope=0.0,                 # only above this height; 1 = only on slopes
    cap=0.0, cap_share=0.7,                         # cap stone radius (share of spire size), share of spires with one
    fin=0.0, fin_size=14.0, fin_gap=5.0, arch=0.0,  # parallel walls; share of 17 m wall lengths with an arch
    reef=0.0,                                       # distance of the ring reef from the land (m)
    beach_off=0.0,                                  # added to Beach Max Slope
    snow_off=0.0, tree_off=0.0, glacier=0.0, ice_min=10.0, ice_level=0.66, falls=0.0,
    # flows (ae_flows.py): springs, distance between them (m), stream width, strand thickness, time step, friction
    flow=0.0, flow_gap=26.0, flow_n=130.0, flow_width=2.6, flow_strand=0.06, flow_dt=0.13, flow_friction=0.93, flow_wander=9.0, flow_hold=0.8, flow_air=1.0,
    spring_v=0.66, spring_lo=0.42, steam=0.0,
)

PRESETS = [
    dict(
        key="granite", name="Granite Coast",
        ref="Lofoten (Norway), Land's End (Cornwall), Bohuslan (Sweden)",
        gn=dict(style=STYLE_BLOCKY, feature=4.6, relief=1.2, big=2.3, notch=1.0, weather=-4,
                trees=0.35, trees_high=0.8, shrubs=1.0, grass=1.0, boulders=1.0, pebbles=1.0,
                stalactites=0.0, cliffrocks=1.0, steep_veg=0.0, dryness=0.2, slab=1.0, micro=0.06, pavement=0.0, soft_tops=0.0, splash=0.8, shrub_scale=0.45, soft_coast=0.2, soft_inland=0.55, soft_radius=10.0, scree_off=0, cliff_off=0,
                macro=0.85, macro_r=14.0, macro_land=2.5, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=1000.0, cave_slot=4.5, cave_slot_gap=13.0, cave_round=0.8, tree_sea_gap=40.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.05, 0.092, 0.025), (0.11, 0.13, 0.045), (0.16, 0.15, 0.07)),
                     floor=((0.05, 0.036, 0.02), (0.03, 0.05, 0.014)),
                     alpine=((0.16, 0.135, 0.07), (0.10, 0.10, 0.05)),
                     sand=((0.30, 0.255, 0.18), (0.40, 0.35, 0.26)),
                     gravel=((0.10, 0.092, 0.08), (0.24, 0.225, 0.2)),
                     seabed=(0.12, 0.11, 0.09), splash=(0.032, 0.032, 0.03), lichen=(0.42, 0.19, 0.04)),
        rock=dict(light=(0.2, 0.187, 0.168), mid=(0.115, 0.108, 0.099), dark=(0.035, 0.033, 0.031),
                  accent=(0.27, 0.215, 0.155), streak=0.55),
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
                macro=1.0, macro_r=9.0, macro_land=2.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=14.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=3.8, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0, strata=13.0, strata_cliff=0.86),
        palette=dict(grass=((0.07, 0.11, 0.02), (0.12, 0.13, 0.04), (0.18, 0.15, 0.07)),
                     floor=((0.06, 0.09, 0.02), (0.05, 0.07, 0.02)),
                     alpine=((0.12, 0.12, 0.05), (0.07, 0.08, 0.04)),
                     sand=((0.03, 0.029, 0.028), (0.055, 0.052, 0.05)),
                     gravel=((0.03, 0.03, 0.03), (0.07, 0.068, 0.065)),
                     seabed=(0.03, 0.03, 0.03), splash=(0.02, 0.02, 0.02), lichen=(0.35, 0.33, 0.12)),
        rock=dict(light=(0.125, 0.12, 0.115), mid=(0.075, 0.073, 0.07), dark=(0.028, 0.027, 0.027),
                  accent=(0.17, 0.125, 0.085)),
        water=dict(absorb=(0.1, 0.45, 0.55), density=0.7, scatter=(0.1, 0.3, 0.35), sdensity=0.012),
        assets=dict(trees="none", trees_high="none", shrubs="moss", grass="iceland", rocks="column",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="chalk", name="Chalk Cliffs",
        ref="Etretat (Normandy), Dover & Seven Sisters (England), Ruegen (Germany)",
        gn=dict(style=STYLE_CHALK, feature=1.6, relief=0.9, big=3.6, notch=0.5, weather=-2,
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
                stalactites=0.0, cliffrocks=0.3, steep_veg=0.0, dryness=1.0, slab=1.8, micro=0.05, pavement=0.0, soft_tops=0.0, splash=1.2, shrub_scale=1.0, soft_coast=0.45, soft_inland=0.85, soft_radius=12.0, scree_off=-10, cliff_off=-16,
                macro=0.9, macro_r=15.0, macro_land=2.5, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=1000.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=4.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(splash_strength=0.45, grass=((0.08, 0.09, 0.035), (0.14, 0.13, 0.06), (0.22, 0.18, 0.09)),
                     floor=((0.22, 0.10, 0.045), (0.14, 0.12, 0.06)),
                     alpine=((0.2, 0.16, 0.08), (0.16, 0.13, 0.07)),
                     sand=((0.40, 0.19, 0.085), (0.52, 0.28, 0.13)),
                     gravel=((0.24, 0.12, 0.06), (0.42, 0.24, 0.13)),
                     seabed=(0.25, 0.14, 0.07), splash=(0.55, 0.52, 0.47), lichen=(0.2, 0.12, 0.06), moss=0.0),
        rock=dict(light=(0.66, 0.38, 0.19), mid=(0.52, 0.2, 0.08), dark=(0.30, 0.1, 0.04),
                  accent=(0.045, 0.03, 0.02), bleach=0.3),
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
        gn=dict(style=STYLE_BLOCKY, feature=5.0, relief=1.2, big=2.2, notch=0.4, weather=1,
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
        gn=dict(style=STYLE_BEDDED, feature=3.4, relief=0.8, big=3.2, notch=1.0, weather=-1,
                trees=0.0, trees_high=0.0, shrubs=1.3, grass=1.2, boulders=0.5, pebbles=0.5,
                stalactites=0.0, cliffrocks=0.0, steep_veg=0.0, dryness=0.3, slab=0.3, micro=0.05, pavement=0.0, soft_tops=0.0, splash=1.0, shrub_scale=0.6, soft_coast=0.0, soft_inland=0.6, soft_radius=14.0, scree_off=6, cliff_off=6,
                macro=0.9, macro_r=13.0, macro_land=3.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=10.0, cave_slot=6.0, cave_slot_gap=22.0, cave_round=3.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.06, 0.10, 0.03), (0.10, 0.13, 0.04), (0.17, 0.16, 0.07)),
                     floor=((0.06, 0.05, 0.025), (0.05, 0.07, 0.02)),
                     alpine=((0.12, 0.12, 0.06), (0.09, 0.1, 0.05)),
                     sand=((0.48, 0.32, 0.15), (0.60, 0.43, 0.22)),
                     gravel=((0.2, 0.13, 0.06), (0.36, 0.24, 0.12)),
                     seabed=(0.42, 0.31, 0.17), splash=(0.12, 0.1, 0.06), lichen=(0.45, 0.35, 0.15)),
        rock=dict(light=(0.52, 0.32, 0.135), mid=(0.41, 0.235, 0.09), dark=(0.27, 0.14, 0.055), accent=(0.58, 0.42, 0.22),
                  streak=0.45, bands=0.7, blocks=0.55),
        water=dict(absorb=(0.16, 0.62, 0.7), density=0.4, scatter=(0.3, 0.6, 0.6), sdensity=0.035),
        assets=dict(trees="none", trees_high="none", shrubs="heath", grass="lush", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="flagstone", name="Flagstone Cliffs",
        ref="Cliffs of Moher (Ireland), Kilkee (Ireland)",
        # Flat-lying dark sandstone, siltstone and shale in thin beds: sheer walls ribbed by ledges, green grass
        # to the very edge, boulder beaches at the foot, dark grey-green Atlantic water.
        gn=dict(style=STYLE_BEDDED, feature=1.7, relief=1.2, big=3.4, notch=0.5, weather=-2,
                trees=0.0, trees_high=0.0, shrubs=0.5, grass=1.5, boulders=1.0, pebbles=1.0,
                stalactites=0.0, cliffrocks=0.6, steep_veg=0.0, dryness=0.1, slab=0.6, micro=0.06, pavement=0.0, soft_tops=0.0, splash=1.2, shrub_scale=0.6, soft_coast=0.0, soft_inland=0.5, soft_radius=14.0, scree_off=8, cliff_off=4,
                macro=0.9, macro_r=16.0, macro_land=3.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0, macro_gap=5.0, cave_keep=8.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=2.0, tree_sea_gap=0.0, lichen_band=3.0, slope_rock=0.08, sea_show=1.0, talus_add=0, shore_boulders=0.0),
        palette=dict(grass=((0.04, 0.11, 0.02), (0.07, 0.14, 0.03), (0.12, 0.15, 0.05)),
                     floor=((0.04, 0.05, 0.02), (0.03, 0.06, 0.015)),
                     alpine=((0.1, 0.12, 0.05), (0.07, 0.09, 0.04)),
                     sand=((0.12, 0.11, 0.09), (0.2, 0.18, 0.15)),
                     gravel=((0.06, 0.055, 0.05), (0.16, 0.15, 0.13)),
                     seabed=(0.1, 0.1, 0.09), splash=(0.025, 0.025, 0.025), lichen=(0.4, 0.38, 0.2)),
        rock=dict(light=(0.17, 0.153, 0.128), mid=(0.105, 0.095, 0.08), dark=(0.045, 0.042, 0.038), accent=(0.21, 0.185, 0.145),
                  streak=0.6, bands=0.9),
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

# ------------------------------------------------------------------------------------------------------------
# 1.2.0: geologies 6 to 19 of the build order. `_gn` lists only what differs from this common base.
# ------------------------------------------------------------------------------------------------------------
def _gn(style, **kw):
    base = dict(style=style, feature=4.0, relief=1.0, big=3.0, notch=0.0, weather=-1,
                trees=0.0, trees_high=0.0, shrubs=0.6, grass=0.8, boulders=1.0, pebbles=0.5, stalactites=0.0,
                cliffrocks=0.4, steep_veg=0.0, dryness=0.3, slab=0.0, micro=0.06, pavement=0.0, soft_tops=0.0,
                splash=0.15, shrub_scale=0.8, soft_coast=0.0, soft_inland=0.0, soft_radius=6.0, scree_off=0, cliff_off=0,
                macro=1.0, macro_r=14.0, macro_land=1.0, macro_terrace=0.0, macro_towers=0.0, macro_tower_size=46.0,
                macro_gap=5.0, cave_keep=6.0, cave_slot=0.0, cave_slot_gap=20.0, cave_round=2.0, tree_sea_gap=0.0,
                lichen_band=0.0, slope_rock=0.15, sea_show=1.0, talus_add=0, shore_boulders=0.0)
    unknown = set(kw) - set(base) - set(GN_DEFAULTS)
    assert not unknown, unknown
    return {**base, **kw}


_MEADOW = dict(grass=((0.05, 0.10, 0.025), (0.09, 0.13, 0.035), (0.16, 0.15, 0.06)),
               floor=((0.05, 0.036, 0.02), (0.035, 0.05, 0.015)), alpine=((0.13, 0.125, 0.06), (0.09, 0.10, 0.045)),
               lichen=(0.2, 0.18, 0.1), lichen_strength=0.0)
_DESERT = dict(moss=0.0, lichen=(0.3, 0.2, 0.1), lichen_strength=0.0)
_LAKE = dict(absorb=(0.12, 0.6, 0.62), density=0.4, scatter=(0.15, 0.5, 0.5), sdensity=0.02)
_MILKY = dict(absorb=(0.15, 0.7, 0.75), density=0.5, scatter=(0.35, 0.8, 0.85), sdensity=0.12)

PRESETS += [
    dict(
        key="domes", name="Granite Domes",
        ref="Yosemite Valley (California): Half Dome, El Capitan",
        # Sheer pale granite walls and bald domes peeling in curved shells, dark water streaks, talus at the foot,
        # conifers on every ledge and flat, a clear lake below.
        gn=_gn(STYLE_SHEET, feature=7.0, relief=1.9, big=4.0, weather=3, trees=0.8, trees_high=0.8, shrubs=0.7,
               grass=0.9, boulders=1.6, slab=1.6, soft_tops=1.0, soft_inland=0.8, soft_coast=0.5, soft_radius=16.0,
               macro_r=16.0, gain=1.2, talus_add=10, cave_round=3.0, tree_off=14.0, snow_off=30.0, cliff_off=-3,
               slope_rock=0.5),
        palette=dict(_MEADOW, sand=((0.36, 0.33, 0.28), (0.48, 0.44, 0.38)), gravel=((0.2, 0.19, 0.175), (0.42, 0.4, 0.37)),
                     seabed=(0.2, 0.19, 0.15), splash=(0.12, 0.115, 0.105)),
        rock=dict(light=(0.245, 0.225, 0.198), mid=(0.16, 0.149, 0.134), dark=(0.04, 0.038, 0.036),
                  accent=(0.29, 0.25, 0.2), streak=0.85),
        water=_LAKE,
        assets=dict(trees="spruce", trees_high="fir", shrubs="heath", grass="temperate", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="fins", name="Sandstone Fins",
        ref="Arches National Park (Utah): Fiery Furnace, Devils Garden",
        # Entrada sandstone split by parallel joints into rows of rounded walls, some pierced by arches; red sand
        # between them, juniper and blackbrush. Sea Level is the desert floor.
        gn=_gn(STYLE_SANDSTONE, feature=4.5, relief=0.8, big=1.4, weather=0, trees=0.12, trees_high=0.12, shrubs=1.0,
               grass=0.3, boulders=0.7, cliffrocks=0.1, dryness=1.0, slab=1.4, sea_show=0.0, splash=0.0,
               macro_r=8.0, fin=1.0, fin_size=14.0, fin_gap=4.5, arch=0.45, spire_base=0.12, spire_min=4.0,
               snow_off=200.0, tree_off=200.0, cliff_off=-6, cave_round=2.5, talus_add=-12),
        palette=dict(_DESERT, grass=((0.26, 0.15, 0.075), (0.32, 0.18, 0.09), (0.38, 0.22, 0.11)),
                     floor=((0.32, 0.14, 0.06), (0.26, 0.14, 0.065)), alpine=((0.3, 0.18, 0.09), (0.26, 0.15, 0.08)),
                     sand=((0.46, 0.20, 0.085), (0.58, 0.28, 0.12)), gravel=((0.26, 0.11, 0.05), (0.42, 0.2, 0.095)),
                     seabed=(0.48, 0.21, 0.085), splash=(0.3, 0.12, 0.05)),
        rock=dict(light=(0.62, 0.29, 0.13), mid=(0.50, 0.19, 0.075), dark=(0.28, 0.095, 0.04), accent=(0.07, 0.035, 0.025),
                  bleach=0.12),
        water=dict(absorb=(0.3, 0.45, 0.4), density=0.5, scatter=(0.3, 0.3, 0.25), sdensity=0.02),
        assets=dict(trees="juniper", trees_high="pinyon", shrubs="sage", grass="dry", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="dolomite", name="Dolomite Spires",
        ref="Tre Cime di Lavaredo, Cadini di Misurina (Italy)",
        # Pale grey and ochre towers of level-bedded dolomite standing on long white scree cones over green alp.
        gn=_gn(STYLE_BEDDED, feature=2.8, relief=1.2, big=2.4, weather=-3, trees=0.35, trees_high=0.5, shrubs=0.7, grass=1.2,
               boulders=1.4, talus_add=4, macro_r=13.0, gain=1.45, spire=1.0, spire_size=27.0, spire_base=0.36,
               spire_gap=0.03, spire_edge=0.13, spire_pow=0.7, spire_vary=0.5, spire_min=13.0, tree_off=-22.0,
               snow_off=45.0, scree_off=-5),
        palette=dict(_MEADOW, sand=((0.5, 0.48, 0.44), (0.62, 0.6, 0.55)), gravel=((0.36, 0.345, 0.32), (0.62, 0.6, 0.56)),
                     seabed=(0.42, 0.42, 0.37), splash=(0.3, 0.29, 0.27)),
        rock=dict(light=(0.36, 0.335, 0.295), mid=(0.25, 0.236, 0.212), dark=(0.1, 0.095, 0.088), accent=(0.4, 0.25, 0.135),
                  streak=0.75, bands=0.55),
        water=_LAKE,
        assets=dict(trees="spruce", trees_high="fir", shrubs="heath", grass="lush", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="spires", name="Granite Spires",
        ref="Torres del Paine (Chile), Monte Fitz Roy (Argentina)",
        # Smooth vertical granite needles, dark slate caps, snow in the couloirs, milky glacial lake, wind-bent beech.
        gn=_gn(STYLE_SHEET, feature=5.5, relief=1.7, big=3.0, weather=-2, trees=0.25, trees_high=0.6, shrubs=0.9,
               boulders=1.5, talus_add=0, macro_r=17.0, gain=1.75, spire=1.0, spire_size=25.0, spire_base=0.34,
               spire_gap=0.0, spire_edge=0.26, spire_pow=1.1, spire_vary=0.55, spire_min=16.0, tree_off=-18.0,
               snow_off=-14.0, scree_off=-4, slope_rock=0.4),
        palette=dict(_MEADOW, sand=((0.3, 0.29, 0.27), (0.42, 0.4, 0.37)), gravel=((0.17, 0.16, 0.15), (0.36, 0.34, 0.315)),
                     seabed=(0.3, 0.32, 0.31), splash=(0.12, 0.115, 0.11)),
        rock=dict(light=(0.27, 0.225, 0.18), mid=(0.185, 0.157, 0.13), dark=(0.045, 0.042, 0.04), accent=(0.34, 0.25, 0.17),
                  streak=0.6, cap=0.9),
        water=_MILKY,
        assets=dict(trees="pinyon", trees_high="pinyon", shrubs="heath", grass="temperate", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="hoodoos", name="Hoodoos",
        ref="Bryce Canyon (Utah)",
        # A pine plateau breaking into an amphitheatre of knobbly pink, orange and white pinnacles.
        gn=_gn(STYLE_BEDDED, feature=2.1, relief=1.25, big=0.8, weather=-3, trees=0.35, trees_high=0.45, shrubs=0.6, grass=0.35,
               boulders=0.35, cliffrocks=0.0, dryness=0.9, sea_show=0.0, splash=0.0, macro_r=15.0, gain=1.1,
               use_slope=1.0, gully=0.35, gully_size=34.0, spire=1.0, spire_size=10.0, spire_base=0.2, spire_gap=0.1,
               spire_edge=0.12, spire_pow=0.6, spire_vary=0.45, spire_min=5.0, spire_slope=1.0, cap=0.26, cap_share=0.55,
               snow_off=200.0, tree_off=200.0, cliff_off=-8, scree_off=-8, talus_add=-12),
        palette=dict(_DESERT, grass=((0.3, 0.19, 0.1), (0.36, 0.23, 0.12), (0.42, 0.28, 0.15)),
                     floor=((0.28, 0.16, 0.08), (0.2, 0.14, 0.065)), alpine=((0.3, 0.2, 0.1), (0.26, 0.17, 0.09)),
                     sand=((0.55, 0.28, 0.14), (0.64, 0.38, 0.22)), gravel=((0.44, 0.2, 0.095), (0.62, 0.35, 0.2)),
                     seabed=(0.52, 0.26, 0.13), splash=(0.3, 0.12, 0.05)),
        rock=dict(light=(0.56, 0.27, 0.12), mid=(0.47, 0.165, 0.062), dark=(0.33, 0.09, 0.036), accent=(0.62, 0.46, 0.33),
                  streak=0.25, bands=1.0, blocks=0.2),
        water=_LAKE,
        assets=dict(trees="pinyon", trees_high="pinyon", shrubs="sage", grass="dry", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="tuff", name="Tuff Chimneys",
        ref="Göreme and Paşabağ, Cappadocia (Türkiye)",
        # Smooth cream cones of soft volcanic ash, many under a dark hard cap stone; dry valleys with orchards.
        gn=_gn(STYLE_CHALK, feature=5.0, relief=0.35, big=0.9, weather=-3, trees=0.03, trees_high=0.0, shrubs=0.7, grass=0.5,
               boulders=0.3, cliffrocks=0.0, dryness=0.8, sea_show=0.0, splash=0.0, macro_r=17.0, spire=1.0,
               spire_size=16.0, spire_base=0.22, spire_gap=0.0, spire_edge=0.46, spire_pow=1.15, spire_vary=0.5,
               spire_min=4.0, cap=0.37, cap_share=0.8, snow_off=200.0, tree_off=200.0, cliff_off=-6, scree_off=0,
               cave_round=1.5, talus_add=-8, spire_flat=0.15),
        palette=dict(_DESERT, grass=((0.24, 0.2, 0.11), (0.3, 0.25, 0.14), (0.36, 0.3, 0.18)),
                     floor=((0.3, 0.24, 0.15), (0.2, 0.18, 0.09)), alpine=((0.3, 0.25, 0.14), (0.26, 0.22, 0.12)),
                     sand=((0.41, 0.31, 0.205), (0.49, 0.385, 0.265)), gravel=((0.26, 0.2, 0.135), (0.37, 0.29, 0.2)),
                     seabed=(0.38, 0.285, 0.185), splash=(0.3, 0.25, 0.18)),
        rock=dict(light=(0.47, 0.37, 0.255), mid=(0.37, 0.275, 0.18), dark=(0.23, 0.16, 0.105), accent=(0.31, 0.225, 0.145),
                  cap_color=(0.13, 0.1, 0.085)),
        water=_LAKE,
        assets=dict(trees="pinyon", trees_high="none", shrubs="sage", grass="dry", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="canyon", name="Layered Canyon",
        ref="Grand Canyon (Arizona)",
        # A staircase of red and cream cliffs and rubble slopes cut by branching side canyons, muddy green river.
        gn=_gn(STYLE_BEDDED, feature=2.6, relief=0.9, big=2.0, weather=-3, trees=0.12, trees_high=0.25, shrubs=0.8, grass=0.3,
               boulders=0.8, dryness=1.0, macro_r=26.0, gain=1.35, use_slope=1.0, gully=0.6, gully_size=58.0,
               strata=11.0, strata_cliff=0.68, snow_off=200.0, tree_off=200.0, scree_off=-7, cliff_off=-4, talus_add=-8),
        palette=dict(_DESERT, grass=((0.25, 0.16, 0.09), (0.3, 0.2, 0.11), (0.34, 0.25, 0.14)),
                     floor=((0.26, 0.15, 0.08), (0.2, 0.14, 0.07)), alpine=((0.24, 0.18, 0.09), (0.2, 0.16, 0.08)),
                     sand=((0.42, 0.27, 0.16), (0.52, 0.36, 0.23)), gravel=((0.28, 0.14, 0.075), (0.44, 0.26, 0.15)),
                     seabed=(0.26, 0.17, 0.1), splash=(0.24, 0.15, 0.09)),
        rock=dict(light=(0.43, 0.25, 0.14), mid=(0.34, 0.125, 0.06), dark=(0.19, 0.06, 0.035), accent=(0.47, 0.37, 0.25),
                  streak=0.5, bands=1.0),
        water=dict(absorb=(0.35, 0.6, 0.4), density=0.8, scatter=(0.4, 0.5, 0.35), sdensity=0.1),
        assets=dict(trees="juniper", trees_high="pinyon", shrubs="sage", grass="dry", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="badlands", name="Badlands",
        ref="Badlands National Park (South Dakota), Zabriskie Point (Death Valley)",
        # Bare clay cut into knife ridges and endless rills, level bands of cream, pink, grey and gold.
        gn=_gn(STYLE_BEDDED, feature=3.4, relief=0.18, big=0.3, weather=-4, trees=0.0, trees_high=0.0, shrubs=0.12, grass=0.25,
               boulders=0.05, pebbles=0.1, cliffrocks=0.0, dryness=1.0, sea_show=0.0, splash=0.0, micro=0.03,
               macro_r=22.0, use_slope=1.0, gully=0.78, gully_size=15.0, snow_off=200.0, tree_off=200.0, cliff_off=-27,
               scree_off=-22, talus_add=-14, gully_fine=1.7),
        palette=dict(_DESERT, grass=((0.36, 0.3, 0.18), (0.42, 0.35, 0.21), (0.46, 0.4, 0.26)),
                     floor=((0.4, 0.33, 0.22), (0.36, 0.3, 0.19)), alpine=((0.42, 0.35, 0.22), (0.38, 0.31, 0.2)),
                     sand=((0.4, 0.31, 0.205), (0.47, 0.375, 0.255)), gravel=((0.34, 0.27, 0.18), (0.42, 0.34, 0.235)),
                     seabed=(0.37, 0.28, 0.18), splash=(0.3, 0.25, 0.18)),
        rock=dict(light=(0.46, 0.36, 0.23), mid=(0.36, 0.25, 0.155), dark=(0.27, 0.115, 0.08), accent=(0.5, 0.455, 0.37),
                  streak=0.0, bands=1.0, blocks=0.0),
        water=_LAKE,
        assets=dict(trees="none", trees_high="none", shrubs="sage", grass="dry", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="slate", name="Folded Slate Coast",
        ref="Tintagel and Hartland Quay (Cornwall and Devon)",
        # Dark slate and sandstone beds bent into zigzags across the sea cliffs, reefs of tilted ribs, green tops.
        gn=_gn(STYLE_FOLDED, feature=1.9, relief=1.5, big=2.6, notch=0.4, weather=-3, shrubs=0.9, grass=1.4, boulders=1.2,
               pebbles=1.0, splash=1.0, shrub_scale=0.6, soft_inland=0.6, soft_radius=14.0, macro=0.95, macro_r=20.0,
               macro_land=2.5, cave_keep=9.0, cave_slot=5.0, cave_slot_gap=18.0, lichen_band=3.0, tree_off=10.0,
               snow_off=60.0, talus_add=-6),
        palette=dict(grass=((0.045, 0.10, 0.022), (0.08, 0.13, 0.032), (0.14, 0.15, 0.055)),
                     floor=((0.04, 0.05, 0.02), (0.03, 0.06, 0.015)), alpine=((0.1, 0.12, 0.05), (0.08, 0.1, 0.04)),
                     sand=((0.2, 0.18, 0.15), (0.3, 0.27, 0.22)), gravel=((0.075, 0.075, 0.075), (0.19, 0.185, 0.175)),
                     seabed=(0.14, 0.14, 0.12), splash=(0.03, 0.03, 0.03), lichen=(0.42, 0.33, 0.1), lichen_strength=0.45),
        rock=dict(light=(0.24, 0.225, 0.2), mid=(0.135, 0.135, 0.135), dark=(0.05, 0.052, 0.056), accent=(0.33, 0.24, 0.15),
                  streak=0.4, bands=1.0, blocks=0.25),
        water=dict(absorb=(0.12, 0.55, 0.62), density=0.5, scatter=(0.2, 0.5, 0.5), sdensity=0.025),
        assets=dict(trees="none", trees_high="none", shrubs="gorse", grass="lush", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="fluted", name="Fluted Volcanic Cliffs",
        ref="Nā Pali Coast (Kauaʻi, Hawaiʻi)",
        # Knife ridges and deep vertical flutes in old lava, red-brown rock under a green velvet of plants.
        gn=_gn(STYLE_KARST, feature=3.6, relief=1.0, big=2.5, notch=0.4, weather=-4, trees=0.12, trees_high=0.05, shrubs=0.7,
               grass=1.2, boulders=0.6, cliffrocks=0.0, steep_veg=0.3, dryness=0.1, splash=1.0, macro_r=22.0, gain=1.8,
               use_slope=1.0, gully=0.9, gully_size=27.0, snow_off=300.0, tree_off=300.0, cave_keep=7.0, cave_round=2.5, talus_add=-8, gully_fine=1.4, flow=1.0, flow_gap=20.0, flow_width=1.4, spring_lo=0.3),
        palette=dict(wall_green=0.8, grass=((0.045, 0.11, 0.02), (0.08, 0.15, 0.03), (0.14, 0.16, 0.05)),
                     floor=((0.05, 0.05, 0.02), (0.035, 0.065, 0.015)), alpine=((0.07, 0.12, 0.03), (0.06, 0.1, 0.03)),
                     sand=((0.52, 0.42, 0.28), (0.64, 0.54, 0.38)), gravel=((0.09, 0.06, 0.045), (0.2, 0.13, 0.095)),
                     seabed=(0.3, 0.27, 0.2), splash=(0.03, 0.027, 0.025), lichen=(0.1, 0.08, 0.05), lichen_strength=0.0),
        rock=dict(light=(0.22, 0.13, 0.085), mid=(0.14, 0.08, 0.055), dark=(0.05, 0.032, 0.026), accent=(0.03, 0.022, 0.02),
                  calcite=0.0),
        water=dict(absorb=(0.06, 0.45, 0.72), density=0.5, scatter=(0.08, 0.35, 0.55), sdensity=0.02),
        assets=dict(trees="tropical", trees_high="tropical", shrubs="tropical_shrub", grass="tropical", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="lava", name="Lava Coast",
        ref="Hawaiʻi Volcanoes coast (Hawaiʻi), Timanfaya and Los Hervideros (Lanzarote)",
        # Young black lava: lobes and ropy skin over the whole land, low broken sea cliffs, black sand, first plants.
        gn=_gn(STYLE_LAVA, feature=2.4, relief=0.9, big=1.4, notch=0.8, weather=-2, trees=0.05, shrubs=0.1, grass=0.03,
               boulders=0.9, pebbles=0.8, cliffrocks=0.0, dryness=0.7, slab=0.0, splash=1.2, macro=1.0, macro_r=18.0,
               macro_terrace=0.0, macro_land=1.5, cave_keep=7.0, cave_round=2.6, snow_off=200.0, tree_off=100.0,
               cliff_off=-60, scree_off=-60, slope_rock=0.9, talus_add=-8, gain=0.62, flow=1.0, flow_gap=11.0, flow_width=3.0, flow_strand=0.5, flow_dt=0.42, flow_friction=0.86, flow_wander=2.5, spring_v=0.38, spring_lo=0.4, steam=0.1, use_slope=1.0, gully=0.3, gully_size=17.0, gully_fine=1.5, flow_n=26.0, flow_hold=0.4, flow_air=0.0),
        palette=dict(_DESERT, grass=((0.03, 0.03, 0.026), (0.045, 0.042, 0.035), (0.07, 0.06, 0.045)),
                     floor=((0.03, 0.028, 0.024), (0.04, 0.05, 0.02)), alpine=((0.06, 0.035, 0.025), (0.05, 0.04, 0.03)),
                     sand=((0.02, 0.02, 0.021), (0.036, 0.035, 0.035)), gravel=((0.018, 0.017, 0.017), (0.06, 0.05, 0.045)),
                     seabed=(0.03, 0.03, 0.03), splash=(0.012, 0.012, 0.012)),
        rock=dict(light=(0.085, 0.083, 0.085), mid=(0.042, 0.04, 0.04), dark=(0.017, 0.016, 0.016), accent=(0.15, 0.055, 0.03)),
        water=dict(absorb=(0.06, 0.5, 0.68), density=0.45, scatter=(0.1, 0.45, 0.55), sdensity=0.02),
        assets=dict(trees="palm", trees_high="none", shrubs="heath", grass="tropical", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="none"),
    ),
    dict(
        key="fjord", name="Glacial Fjord",
        ref="Geirangerfjord (Norway), Milford Sound (New Zealand)",
        # Ice-cut gneiss walls straight out of deep water, broad hanging valleys, waterfalls, birch and spruce, snow tops.
        gn=_gn(STYLE_SHEET, feature=6.0, relief=1.9, big=3.6, weather=0, trees=1.1, trees_high=0.9, shrubs=0.4, grass=1.1,
               boulders=1.0, steep_veg=0.1, dryness=0.0, macro_r=24.0, gain=2.0, use_slope=1.0, gully=0.55, gully_size=74.0,
               gully_u=1.0, falls=1.0, tree_off=12.0, snow_off=12.0, slope_rock=0.35, cave_keep=5.0, flow=1.0, flow_gap=15.0, spring_lo=0.27, flow_width=2.0),
        palette=dict(_MEADOW, wall_green=0.0, sand=((0.2, 0.19, 0.17), (0.3, 0.28, 0.25)), gravel=((0.1, 0.098, 0.094), (0.25, 0.24, 0.225)),
                     seabed=(0.07, 0.08, 0.07), splash=(0.05, 0.05, 0.047)),
        rock=dict(light=(0.125, 0.12, 0.112), mid=(0.075, 0.072, 0.069), dark=(0.022, 0.022, 0.022), accent=(0.17, 0.15, 0.125),
                  streak=0.8),
        water=dict(absorb=(0.08, 0.4, 0.42), density=0.8, scatter=(0.1, 0.35, 0.33), sdensity=0.02),
        assets=dict(trees="spruce", trees_high="fir", shrubs="heath", grass="lush", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="arctic", name="Arctic Layered Mountains",
        ref="Isfjorden and Templet (Svalbard)",
        # Flat-topped mountains of level beds above huge fans of scree, glaciers down the valleys, tundra, no trees.
        gn=_gn(STYLE_BEDDED, feature=3.0, relief=1.0, big=2.2, weather=-3, shrubs=0.15, grass=0.45, boulders=1.2, talus_add=-4,
               macro_r=24.0, gain=1.6, use_slope=1.0, gully=0.5, gully_size=46.0, gully_u=0.75, strata=15.0, strata_cliff=0.5,
               glacier=1.0, ice_min=1.0, snow_off=-28.0, tree_off=-22.0, scree_off=-6, cliff_off=-2, shrub_scale=0.4),
        palette=dict(grass=((0.13, 0.115, 0.055), (0.16, 0.13, 0.065), (0.19, 0.12, 0.06)),
                     floor=((0.08, 0.07, 0.04), (0.07, 0.075, 0.03)), alpine=((0.15, 0.13, 0.095), (0.12, 0.105, 0.08)),
                     sand=((0.17, 0.155, 0.135), (0.26, 0.24, 0.21)), gravel=((0.13, 0.115, 0.1), (0.29, 0.26, 0.225)),
                     seabed=(0.11, 0.12, 0.11), splash=(0.09, 0.085, 0.075), lichen=(0.2, 0.2, 0.1), lichen_strength=0.0, moss=0.1),
        rock=dict(light=(0.34, 0.29, 0.235), mid=(0.225, 0.19, 0.155), dark=(0.085, 0.074, 0.066), accent=(0.43, 0.37, 0.29),
                  streak=0.3, bands=0.9),
        water=dict(absorb=(0.1, 0.5, 0.58), density=0.55, scatter=(0.2, 0.55, 0.6), sdensity=0.05),
        assets=dict(trees="none", trees_high="none", shrubs="moss", grass="iceland", rocks="hull", pebbles="round",
                    stalactites="none", cliffrocks="slab"),
    ),
    dict(
        key="atoll", name="Coral Lagoon",
        ref="Bora Bora (French Polynesia); low blockouts give a Maldives-style atoll",
        # Whatever you pull up becomes a green volcanic island; around it the seabed becomes a white-sand lagoon with
        # coral heads, a ring reef at the surface and low palm islets on it, then deep blue ocean.
        gn=_gn(STYLE_KARST, feature=3.2, relief=1.0, big=2.5, notch=0.2, weather=0, trees=0.9, trees_high=0.6, shrubs=1.0,
               grass=0.9, boulders=0.4, pebbles=0.1, cliffrocks=0.0, steep_veg=0.6, dryness=0.0, splash=0.0, macro_r=20.0,
               gain=1.4, use_slope=1.0, gully=0.55, gully_size=36.0, reef=38.0, snow_off=300.0, tree_off=300.0, beach_off=16.0, scree_off=20),
        palette=dict(wall_green=1.0, grass=((0.045, 0.11, 0.02), (0.08, 0.15, 0.03), (0.14, 0.16, 0.05)),
                     floor=((0.06, 0.055, 0.025), (0.04, 0.07, 0.015)), alpine=((0.07, 0.12, 0.03), (0.06, 0.1, 0.03)),
                     sand=((0.76, 0.72, 0.63), (0.86, 0.83, 0.75)), gravel=((0.09, 0.07, 0.05), (0.2, 0.16, 0.12)),
                     seabed=(0.74, 0.72, 0.62), splash=(0.05, 0.045, 0.04), lichen=(0.1, 0.08, 0.05), lichen_strength=0.0),
        rock=dict(light=(0.17, 0.125, 0.095), mid=(0.11, 0.08, 0.062), dark=(0.04, 0.03, 0.026), accent=(0.028, 0.023, 0.02),
                  calcite=0.0),
        water=dict(absorb=(0.1, 0.85, 0.93), density=0.33, scatter=(0.15, 0.7, 0.8), sdensity=0.03),
        assets=dict(trees="palm", trees_high="tropical", shrubs="tropical_shrub", grass="tropical", rocks="hull",
                    pebbles="round", stalactites="none", cliffrocks="none"),
    ),
]

for _p in PRESETS:
    _p["gn"] = {**GN_DEFAULTS, **_p["gn"]}

# Close-up surfaces from texture-lab (textures/surfaces.json; brought in by texture_bridge.py).
# rock = (surface, strength), lichen and moss = share of the rock they cover, floor = what lies under the trees.
SURFACES = {
    "granite": dict(rock=("rock_bare", 0.9), lichen=0.45, moss=0.15, floor="soil_needles", tidal=1, orange=1, grass='turf'),
    "basalt": dict(rock=("rock_basalt", 0.8), lichen=0.2, moss=0.25, floor="soil", tidal=1, grass='turf', sand='sand_black'),
    "chalk": dict(rock=("rock_chalk", 0.7), floor="soil", grass='turf'),
    "sandstone": dict(rock=("rock_desert", 0.75), floor="soil"),
    "karst": dict(rock=("rock_karst", 0.85), lichen=0.15, moss=0.35, floor="soil_red", tidal=1),
    "lichen_granite": dict(rock=("rock_pink", 0.8), lichen=0.3, floor="soil", tidal=1, orange=1, grass='turf'),
    "mesa": dict(rock=("rock_desert", 0.7), floor="soil", scree='pavement'),
    "limestone": dict(rock=("rock_golden", 0.7), floor="soil", tidal=1, grass='turf'),
    "flagstone": dict(rock=("rock_flag", 0.8), lichen=0.2, moss=0.3, floor="soil", tidal=1, orange=1, grass='turf'),
    "boulders": dict(rock=("rock_pink", 0.8), lichen=0.1, floor="litter", tidal=1, shingle='coral'),
    "domes": dict(rock=("rock_bare", 0.9), lichen=0.3, moss=0.1, floor="soil_needles", snow="snow_old", alpine='tundra'),
    "fins": dict(rock=("rock_desert", 0.75), floor="soil", scree='pavement'),
    "dolomite": dict(rock=("rock_dolomite", 0.8), lichen=0.15, floor="soil_needles", snow="snow_old", grass='turf', alpine='tundra'),
    "spires": dict(rock=("rock_bare", 0.9), lichen=0.3, moss=0.1, floor="litter", snow="snow_old", alpine='tundra'),
    "hoodoos": dict(rock=("rock_hoodoo", 0.7), floor="soil_needles"),
    "tuff": dict(rock=("rock_tuff", 0.75), lichen=0.1, floor="soil"),
    "canyon": dict(rock=("rock_shale", 0.75), floor="soil", scree='pavement'),
    "badlands": dict(rock=("clay", 0.7), floor="soil", scree='pavement'),
    "slate": dict(rock=("rock_slate", 0.75), lichen=0.2, moss=0.2, floor="soil", follow=1, tidal=1, grass='turf'),
    "fluted": dict(rock=("rock_oldlava", 0.75), moss=0.25, floor="soil_red", tidal=1),
    "lava": dict(rock=("lava_ropes", 0.85), floor="soil", sand='sand_black', tidal=1),
    "fjord": dict(rock=("rock_gneiss", 0.8), lichen=0.25, moss=0.4, floor="soil_needles", snow="snow_old", tidal=1, grass='turf', alpine='tundra'),
    "arctic": dict(rock=("rock_shale", 0.6), lichen=0.25, moss=0.1, floor="soil", snow="snow_old", orange=1, grass='tundra', alpine='tundra'),
    "atoll": dict(rock=("rock_oldlava", 0.7), moss=0.4, floor="soil_red", shingle='coral', reef=1),
}
for _p in PRESETS:
    _p["surfaces"] = {"lichen": 0.0, "moss": 0.0, **SURFACES[_p["key"]]}

SLOTS = ["Trees Lowland", "Trees Highland", "Shrubs", "Grass", "Boulders", "Scree", "Pebbles",
         "Stalactites", "Cliff Rocks"]


def names():
    return [p["name"] for p in PRESETS]


def get(key):
    return next(p for p in PRESETS if p["key"] == key)
