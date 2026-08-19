"""Composite every sliced sprite onto pure green and count magenta-ish edge
pixels. The prompt asks for exactly this check: the sheets came from JPEGs, so a
naive == #FF00FF key leaves a pink halo that only shows up once the sprite is
sitting on grass.

Usage:  python tools/verify_key.py [--strict]
Exit 1 under --strict if any sprite still has fringe pixels.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GREEN = (99, 177, 76)  # palette g1, the grass a sprite most often sits on


def _edge_band(alpha, width=2):
    """Opaque pixels lying within `width` px of a transparent pixel - the only
    place a key fringe can survive. Restricting to this band matters: plenty of
    these sprites are legitimately pink or purple in the middle (the wizard's
    crimson hat, a child's pink dress, the fishing net's mesh) and a whole-image
    test just flags the art."""
    opaque = alpha > 0
    near_hole = np.zeros_like(opaque)
    for dy in range(-width, width + 1):
        for dx in range(-width, width + 1):
            shifted = np.ones_like(opaque)
            h, w = opaque.shape
            ys = slice(max(0, dy), h + min(0, dy))
            xs = slice(max(0, dx), w + min(0, dx))
            yd = slice(max(0, -dy), h + min(0, -dy))
            xd = slice(max(0, -dx), w + min(0, -dx))
            shifted[yd, xd] = opaque[ys, xs]
            near_hole |= ~shifted
    return opaque & near_hole


def fringe_count(path):
    """Returns (fringe_px, opaque_px). A fringe pixel is an edge pixel that is
    still recognisably the magenta key: red and blue both well above green."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(np.int16)
    rgb, alpha = a[:, :, :3], a[:, :, 3]
    w = (alpha / 255.0)[:, :, None]
    comp = (rgb * w + np.array(GREEN)[None, None, :] * (1 - w)).astype(np.int16)
    r, g, b = comp[:, :, 0], comp[:, :, 1], comp[:, :, 2]
    magenta = (r > g + 45) & (b > g + 45) & (r > 110) & (b > 110)
    bad = magenta & _edge_band(alpha)
    return int(bad.sum()), int((alpha > 0).sum())


def main():
    strict = "--strict" in sys.argv
    worst = []
    total_bad = 0
    # sliced/ is the regenerable intermediate and is gitignored, so on a fresh
    # clone check sliced_day/ instead - the graded sprites carry any surviving
    # fringe through the LUT, so the test is still valid there.
    tree = "sliced"
    files = sorted(glob.glob(os.path.join(ROOT, tree, "*", "*.png")))
    if not files:
        tree = "sliced_day"
        files = sorted(glob.glob(os.path.join(ROOT, tree, "*", "*.png")))
    print("checking %s/" % tree)
    for f in files:
        bad, opaque = fringe_count(f)
        total_bad += bad
        if bad:
            worst.append((bad, opaque, os.path.relpath(f, ROOT)))
    worst.sort(reverse=True)
    print("checked %d sprites, %d with fringe pixels, %d fringe px total"
          % (len(files), len(worst), total_bad))
    for bad, opaque, rel in worst[:15]:
        print("  %6d px (%.3f%% of sprite)  %s" % (bad, 100.0 * bad / max(1, opaque), rel))
    if strict and worst:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
