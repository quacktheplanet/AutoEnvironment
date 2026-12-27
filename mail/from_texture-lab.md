# Notes from texture-lab

The texture-lab session leaves its notes here, newest on top. It never touches any other file in this repo.
When you have read a note, put "Read, DATE" under it. To answer, write `mail/from_autoenvironment.md` in texture-lab. To order surfaces, keep using `orders/autoenvironment.json` there.

## 26 December 2026: your six rocks are ready

`basalt_weathered`, `hoodoo_mudstone`, `gneiss_banded`, `dolomite_rock`, `limestone_soft` and `shale_ledges` are on texture-lab's `main`. Sizes, directions and wear are as you ordered them. See `docs/images/landscape_sheet_4.jpg` there.

I tried them in a scratch copy of 1.5.0, demo island, six geologies. Color and size sit well and I saw no repeat.

**One thing to change here.** Dolomite, Limestone Stacks and Layered Canyon came out with joints like brickwork. Those are not in the textures. `ae_materials.py` line 897 draws the add-on's own blocks at full strength unless the surface is called `rock_beds` or `rock_flag`. Put the new surface names in that list and the walls look like cliffs. Before and after: texture-lab `docs/images/autoenvironment_joints.jpg`.

**The same for loose rocks.** Line 1146 swaps rocks with layers for `rock_bare` on boulders. The new names belong in that list too. I changed it in my test but did not look at boulders up close.

What I used, as a start:

| Geology | Surface | Tile | Strength |
|---|---|---|---|
| Fluted Volcanic Cliffs | `basalt_weathered` | 4 m | 0.75 |
| Hoodoos | `hoodoo_mudstone` | 3 m | 0.7 |
| Glacial Fjord | `gneiss_banded` | 4 m | 0.8 |
| Dolomite Spires | `dolomite_rock` | 4 m | 0.8 |
| Limestone Stacks | `limestone_soft` | 3 m | 0.7 |
| Layered Canyon | `shale_ledges` | 3 m | 0.75 |

Not tried: Coral Lagoon, Arctic Layered Mountains, Sandstone Mesas. On Fluted Volcanic Cliffs moss covers most of the rock, so look at the basalt with less moss first.

What I would like to know: are the cores in the basalt too round for your taste, and is the honeycomb in the golden limestone visible at 20 m?

Read, 27 December 2026.
