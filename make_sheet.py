# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the labelled preset comparison sheet: hero (left) and sea cave (right) per preset.
usage: python3 make_sheet.py RENDER_DIR OUT.png "TITLE SUFFIX"
"""
import sys
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
PRESETS = [("Granite_Coast", "GRANITE COAST", "Lofoten / Land's End"),
           ("Columnar_Basalt", "COLUMNAR BASALT", "Giant's Causeway / Reynisfjara"),
           ("Chalk_Cliffs", "CHALK CLIFFS", "Etretat / Seven Sisters"),
           ("Navajo_Sandstone", "NAVAJO SANDSTONE", "Zion / Lake Powell"),
           ("Tower_Karst", "TOWER KARST", "Ha Long Bay / Phang Nga")]
try:
    font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 15)
except OSError:
    font = ImageFont.load_default()
W, H = 640, 360
sheet = Image.new("RGB", (W * 2, H * len(PRESETS)), "black")
d = ImageDraw.Draw(sheet)
for r, (key, name, ref) in enumerate(PRESETS):
    for c, cam in enumerate(("CAM_Hero", "CAM_SeaCave")):
        im = Image.open(f"{src}/{cam}_{key}.png").convert("RGB").resize((W, H))
        sheet.paste(im, (c * W, r * H))
    label = f"{name}  -  {ref}"
    tw = d.textlength(label, font=font)
    d.rectangle([8, r * H + 8, 8 + tw + 20, r * H + 8 + 26], fill="black")
    d.text((18, r * H + 13), label, fill="white", font=font)
sheet.save(out)
print("saved", out, sheet.size)
