# SPDX-License-Identifier: GPL-3.0-or-later
"""Bring surfaces from quacktheplanet/texture-lab into AutoEnvironment.

usage: python texture_bridge.py PATH_TO_TEXTURE_LAB [name,name...] [--bakes DIR]
Needs node, Chrome, numpy and Pillow (see texture-lab's README). About a minute per texture.

textures/surfaces.json lists what we use: the recipe, its sliders, and `use`:
  detail   only the variation is kept (colour divided by its own average), so each geology keeps its own palette
  colour   the real colour is kept (things that grow or lie on the rock: lichen, moss, fallen leaves)
`size` lays a surface larger than life, for patterns that must read from afar. `highlights` below 1 calms pale layers.
Writes textures/NAME.webp (colour, with height in the alpha channel), and textures/NAME_w.jpg (wear: where it grows)
if the surface has `wear_map`. `turn` turns the picture a quarter. For `detail` surfaces a colour
value of 0.25 (linear) means "same as the palette".
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 1024


def convert(raw, recipe, name, use, highlights=1.0, turn=False, wear_map=False):
    c = np.asarray(Image.open(f"{raw}/{recipe}_c.png").convert("RGBA")).astype("f4") / 255.0
    n = np.asarray(Image.open(f"{raw}/{recipe}_n.png").convert("RGBA")).astype("f4") / 255.0
    lin, wear, h = c[..., :3] ** 2.2, c[..., 3], n[..., 3]
    k = lin.shape[0] // SIZE
    box = lambda a: a.reshape(SIZE, k, SIZE, k, -1).mean((1, 3))
    lin, wear, h = box(lin), box(wear)[..., 0], box(h)[..., 0]
    if use == "detail":
        lin = lin / lin.mean((0, 1))
        lum = lin.mean(2, keepdims=True)                    # highlights < 1 calms layers much paler than the rest
        k2 = np.where(lum > 1, (1 + (lum - 1) * highlights) / lum, 1.0)
        lin = lin * k2
        lin = np.where(lum > 1, lin + (lin.mean(2, keepdims=True) - lin) * (1 - highlights), lin)
        lin = lin / lin.mean((0, 1)) * 0.25
    h = (h - h.mean()) / (4.0 * h.std() + 1e-6) + 0.5            # same strength for every surface, 0.5 = middle
    to8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype("u1")
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.clip(lin, 1e-6, 1) ** (1 / 2.4) - 0.055)
    a, w = np.dstack([to8(srgb), to8(h)]), to8(wear)
    if turn:                                                     # a quarter turn: "up the picture" becomes sideways
        a, w = np.rot90(a).copy(), np.rot90(w).copy()
    Image.fromarray(a, "RGBA").save(f"{HERE}/textures/{name}.webp", quality=78, alpha_quality=80, method=6, exact=True)
    if wear_map:
        Image.fromarray(w).save(f"{HERE}/textures/{name}_w.jpg", quality=86)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    bakes = sys.argv[sys.argv.index("--bakes") + 1] if "--bakes" in sys.argv else os.path.join(HERE, "build", "lab")
    args = [a for a in args if a != bakes]
    lab = os.path.abspath(args[0])
    spec = json.load(open(f"{HERE}/textures/surfaces.json"))
    pick = args[1].split(",") if len(args) > 1 else list(spec["surfaces"])
    for name in pick:
        s = spec["surfaces"][name]
        raw = os.path.join(bakes, name)
        if not os.path.exists(f"{raw}/{s['recipe']}_n.png"):
            subprocess.run(["node", "bench/run.mjs", "bake", os.path.abspath(raw), s["recipe"],
                            *[f"{k}={v}" for k, v in s.get("set", {}).items()]], cwd=lab, check=True)
        info = json.load(open(f"{raw}/{s['recipe']}.json"))
        s["tile"] = info["tile_metres"]
        convert(raw, s["recipe"], name, s["use"], s.get("highlights", 1.0),
                s.get("turn", False), s.get("wear_map", False))
        print("OK", name, s["tile"], "m")
    spec["texture_lab_commit"] = subprocess.run(["git", "-C", lab, "rev-parse", "--short", "HEAD"], capture_output=True,
                                                text=True).stdout.strip()
    json.dump(spec, open(f"{HERE}/textures/surfaces.json", "w"), indent=1)


if __name__ == "__main__":
    main()
