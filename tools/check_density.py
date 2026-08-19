"""Phase 9's density check: find any 8x8 tile region inside the settlement that
is bare grass, so it can be dressed.

"Inside the settlement" means clear of the forest frame - the region has to be
somewhere a player would actually walk. A region counts as bare if every tile is
a grass variant and nothing stands in it: no building footprint, no prop, no
animal, no tree, no pen.

Usage:  python tools/check_density.py [--list]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

GRASS = ("g1", "g2", "g3", "g4")


def main():
    show = "--list" in sys.argv
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.main import parse_args
    from game.app import App
    import pygame

    app = App(parse_args(["--headless"]))
    s = app.scene
    W, H = s.w, s.h

    occupied = set()
    for b in s.kind("building"):
        x0, y0, x1, y1 = b["footprint"]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                occupied.add((x, y))
    for p in s.kind("prop"):
        occupied.add((int(p["tile_x"]), int(p["tile_y"])))
    for f in s.kind("fauna"):
        occupied.add((int(f["tile_x"]), int(f["tile_y"])))
    for pen in s.kind("pen"):
        x0, y0, x1, y1 = pen["rect"]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                occupied.add((x, y))
    trees = 0
    for y in range(H):
        for x in range(W):
            if app.forest.choice(x, y):
                occupied.add((x, y))
                trees += 1
    # the ground detail Phase 9 scatters
    dressed = getattr(app, "dressing", None)
    n_dress = 0
    if dressed:
        for d in dressed.items():
            occupied.add((d["tile"][0], d["tile"][1]))
            n_dress += 1

    print("occupied tiles: %d (of %d), including %d canopy and %d dressing"
          % (len(occupied), W * H, trees, n_dress))

    # the settlement: inside the forest frame
    x0s, y0s, x1s, y1s = 5, 5, W - 6, H - 6
    bare = []
    for gy in range(y0s, y1s - 7):
        for gx in range(x0s, x1s - 7):
            all_grass = True
            for y in range(gy, gy + 8):
                for x in range(gx, gx + 8):
                    if (x, y) in occupied or s.surface(x, y) not in GRASS:
                        all_grass = False
                        break
                if not all_grass:
                    break
            if all_grass:
                bare.append((gx, gy))

    print("bare 8x8 grass regions inside the settlement: %d" % len(bare))

    # "zero bare regions" is easy to satisfy on a technicality - one prop in a
    # 64-tile region is enough - so report the sparsest regions too, and how many
    # sit below a quarter dressed. That is the number worth arguing about.
    scored = []
    for gy in range(y0s, y1s - 7):
        for gx in range(x0s, x1s - 7):
            n = 0
            for y in range(gy, gy + 8):
                for x in range(gx, gx + 8):
                    if (x, y) in occupied or s.surface(x, y) not in GRASS:
                        n += 1
            scored.append((n, gx, gy))
    scored.sort()
    thin = [t for t in scored if t[0] < 16]
    print("sparsest 8x8 regions (occupied or non-grass tiles out of 64):")
    for n, gx, gy in scored[:6]:
        print("   (%2d,%2d)-(%2d,%2d)  %2d/64" % (gx, gy, gx + 7, gy + 7, n))
    print("regions less than a quarter dressed: %d of %d"
          % (len(thin), len(scored)))
    if show:
        for b in bare[:40]:
            print("   (%d,%d)-(%d,%d)" % (b[0], b[1], b[0] + 7, b[1] + 7))
    pygame.quit()
    print("")
    print("check_density: %s" % ("PASS" if not bare else "FAIL"))
    return 0 if not bare else 1


if __name__ == "__main__":
    sys.exit(main())
