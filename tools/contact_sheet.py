"""Render a labelled contact sheet of a sliced sheet so cells can be identified
by eye and named. Diagnostic tool - not used by the game."""
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(sheet_id, cell=132, cols=8, src="sliced", out=None):
    d = os.path.join(ROOT, src, sheet_id)
    idx = json.load(open(os.path.join(d, "index.json")))
    cells = idx["cells"]
    rows = (len(cells) + cols - 1) // cols
    pad = 20
    W, H = cols * (cell + pad), rows * (cell + pad + 14)
    img = Image.new("RGB", (W, H), (34, 38, 46))
    dr = ImageDraw.Draw(img)
    for i, c in enumerate(cells):
        cx, cy = i % cols, i // cols
        ox, oy = cx * (cell + pad) + pad // 2, cy * (cell + pad + 14) + pad // 2
        dr.rectangle([ox - 2, oy - 2, ox + cell + 2, oy + cell + 2], fill=(58, 92, 58))
        sp = Image.open(os.path.join(ROOT, src, c["file"])).convert("RGBA")
        sc = min(cell / sp.width, cell / sp.height, 3.0)
        sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.NEAREST)
        img.paste(sp, (ox + (cell - sp.width) // 2, oy + (cell - sp.height) // 2), sp)
        label = "%d/%d %s %dx%d" % (c["row"], c["col"], c["name"], c["crop"][2], c["crop"][3])
        dr.text((ox, oy + cell + 3), label, fill=(235, 235, 235))
    out = out or os.path.join(ROOT, "renders", "_contact_%s.png" % sheet_id)
    img.save(out)
    print(out, img.size, len(cells), "cells")


if __name__ == "__main__":
    for sid in sys.argv[1:]:
        build(sid)
