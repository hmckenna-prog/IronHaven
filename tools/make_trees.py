"""Author the forest canopy sprites. The pack has no trees at all - its only
foliage is a bonsai pine, a bamboo clump and two bushes - so Phase 2's
"mix oak, pine and birch, vary the scale" needs sprites that do not exist.
Generated here in the same style as the ground tiles: dithered clusters, 3-4
discrete value steps, no gradients, no anti-aliasing, a hard #0E0D14 outline,
and the light coming from the upper left.

Three species x three scales, so the renderer can vary the size and never place
two identical trees side by side.

Usage:  python tools/make_trees.py [--report]
"""
import json
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tiles")
INK = (0x0E, 0x0D, 0x14)

SPECIES = {
    # name: (canopy base, trunk base, scales in px width)
    "oak": ((0x4F, 0x9E, 0x38), (0x6E, 0x4A, 0x2C), (56, 68, 82)),
    "pine": ((0x2F, 0x74, 0x45), (0x5A, 0x3E, 0x28), (48, 58, 70)),
    "birch": ((0x74, 0xB8, 0x4A), (0xC6, 0xC2, 0xAE), (44, 54, 64)),
}


def h2(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / float(0xFFFFFFFF)


def shade(rgb, k):
    return tuple(max(0, min(255, int(round(c * k)))) for c in rgb)


def ramp(base, steps=4, lo=0.62, hi=1.16):
    return [shade(base, lo + (hi - lo) * (i / float(steps - 1)))
            for i in range(steps)]


def canopy_mask_oak(w, h, seed):
    """Broad lumpy round crown, built from a few overlapping lobes so the
    silhouette is not a clean ellipse."""
    m = [[False] * w for _ in range(h)]
    lobes = []
    n = 5
    for i in range(n):
        a = math.pi * 2 * i / n + h2(i, 0, seed) * 0.6
        rr = 0.30 + 0.10 * h2(i, 1, seed)
        lobes.append((w * 0.5 + math.cos(a) * w * 0.20,
                      h * 0.40 + math.sin(a) * h * 0.16,
                      w * rr, h * rr * 1.05))
    lobes.append((w * 0.5, h * 0.38, w * 0.40, h * 0.36))
    for y in range(h):
        for x in range(w):
            for (cx, cy, rx, ry) in lobes:
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    m[y][x] = True
                    break
    return m


def canopy_mask_pine(w, h, seed):
    """Three stacked triangular tiers."""
    m = [[False] * w for _ in range(h)]
    tiers = [(0.02, 0.42, 0.30), (0.30, 0.68, 0.42), (0.55, 0.90, 0.52)]
    for (ty0, ty1, half) in tiers:
        y0, y1 = int(h * ty0), int(h * ty1)
        for y in range(y0, min(h, y1)):
            t = (y - y0) / float(max(1, y1 - y0))
            hw = half * w * t
            jitter = (h2(y, 3, seed) - 0.5) * 2.0
            for x in range(w):
                if abs(x - w * 0.5) <= hw + jitter:
                    m[y][x] = True
    return m


def canopy_mask_birch(w, h, seed):
    """Narrow upright oval, slightly leaning."""
    m = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            lean = (1.0 - y / float(h)) * w * 0.06
            if ((x - (w * 0.5 + lean)) / (w * 0.42)) ** 2 \
                    + ((y - h * 0.36) / (h * 0.36)) ** 2 <= 1.0:
                m[y][x] = True
    return m


MASKS = {"oak": canopy_mask_oak, "pine": canopy_mask_pine,
         "birch": canopy_mask_birch}


def make_tree(species, width, seed):
    canopy_base, trunk_base, _ = SPECIES[species]
    w = width
    h = int(width * (1.55 if species == "pine" else 1.30))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    cr = ramp(canopy_base, 4, 0.58, 1.18)
    tr = ramp(trunk_base, 3, 0.70, 1.12)

    mask = MASKS[species](w, int(h * 0.80), seed)
    mh = len(mask)

    # trunk first, so the canopy draws over its top
    tw = max(3, int(w * (0.11 if species != "pine" else 0.09)))
    tx0 = (w - tw) // 2
    ty0 = int(mh * 0.72)
    for y in range(ty0, h):
        for x in range(tx0, tx0 + tw):
            k = 0 if x >= tx0 + tw - 1 else (2 if x == tx0 else 1)
            px[x, y] = tr[k] + (255,)
    if species == "birch":
        # dark ticks on the pale bark
        for i in range(6):
            by = ty0 + int(h2(i, 9, seed) * (h - ty0 - 1))
            bx = tx0 + int(h2(i, 10, seed) * tw)
            px[bx, by] = INK + (255,)

    # canopy: clustered value steps
    for y in range(mh):
        for x in range(w):
            if not mask[y][x]:
                continue
            v = h2(x // 3, y // 3, seed) * 0.7 + h2(x // 6, y // 6, seed + 5) * 0.3
            v += (h2(x, y, seed + 17) - 0.5) * 0.30
            # light from the upper left: lift the top-left, drop bottom-right
            v += (0.5 - (x / float(w)) * 0.5 - (y / float(mh)) * 0.5) * 0.55
            i = max(0, min(3, int(v * 4)))
            px[x, y] = cr[i] + (255,)

    # hard outline: any transparent pixel orthogonally touching canopy or trunk
    solid = [[px[x, y][3] > 0 for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            if solid[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and solid[ny][nx]:
                    px[x, y] = INK + (255,)
                    break
    return img


def main():
    report = "--report" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    made = []
    for species, (_, _, widths) in sorted(SPECIES.items()):
        for si, width in enumerate(widths):
            for v in range(2):      # two shapes per species per scale
                seed = hash(species) % 991 + si * 37 + v * 113
                img = make_tree(species, width, seed)
                name = "tree_%s_s%d_v%d.png" % (species, si, v)
                img.save(os.path.join(OUT, name))
                made.append({"name": name, "species": species, "scale": si,
                             "variant": v, "w": img.width, "h": img.height})
                if report:
                    print("  %s %dx%d" % (name, img.width, img.height))
    with open(os.path.join(OUT, "trees.json"), "w") as f:
        json.dump({"trees": made,
                   "note": ("Authored by tools/make_trees.py - the pack ships no "
                            "trees. Three species x three scales x two shapes, "
                            "so the forest renderer can vary scale and never "
                            "place two identical trees adjacent.")}, f, indent=1)
    print("made %d tree sprites -> tiles/" % len(made))
    return 0


if __name__ == "__main__":
    sys.exit(main())
