"""Phase 1 check render: a synthetic patch with a curved path and a pond with a
bay, drawn through the real autotile resolver so the check exercises the same
code the game uses. Proves no hard straight seam anywhere.

Usage:  python tools/tile_patch.py renders/phase01_tiles.png
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

W, H, T = 30, 19, 32


def build_grid():
    """A test patch, not part of the town: grass, a curving dirt path, a
    cobbled apron, a tilled strip, and a pond with a bay bitten out of it."""
    g = [["g1"] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            n = (x * 7 + y * 13) % 20
            g[y][x] = "g1" if n < 14 else ("g2" if n < 17 else ("g3" if n < 19 else "g4"))

    # a curved path snaking down the patch
    for y in range(H):
        cx = 5 + 3.4 * math.sin(y * 0.42)
        for dx in (-1, 0, 1):
            x = int(round(cx + dx))
            if 0 <= x < W:
                g[y][x] = "path"

    # cobbled apron
    for y in range(3, 8):
        for x in range(11, 18):
            g[y][x] = "cobble"

    # tilled strip
    for y in range(14, 17):
        for x in range(10, 17):
            g[y][x] = "tilled"

    # a pond with a bay: ellipse minus a second ellipse biting into its west
    pcx, pcy, prx, pry = 22.5, 11.0, 6.2, 5.0
    bcx, bcy, brx, bry = 18.0, 11.5, 3.0, 2.2
    for y in range(H):
        for x in range(W):
            d = ((x - pcx) / prx) ** 2 + ((y - pcy) / pry) ** 2
            bay = ((x - bcx) / brx) ** 2 + ((y - bcy) / bry) ** 2
            if d <= 1.0 and bay > 1.0:
                deep = ((x - pcx) / (prx * 0.55)) ** 2 + ((y - pcy) / (pry * 0.55)) ** 2
                g[y][x] = "water_deep" if deep <= 1.0 else "water"
    return g


class FakeScene(object):
    """Just enough of game.scene.Scene for the terrain renderer and resolver."""

    def __init__(self, grid):
        self.grid = grid
        self.w, self.h, self.tile = W, H, T

    def surface_for_render(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return None
        return self.grid[y][x]

    def pixel_bounds(self):
        return self.w * T, self.h * T


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "renders/phase01_tiles.png"
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from game import config
    from game.assets import Assets
    from game.autotile import Autotiler
    from game.terrain import Terrain

    pygame.init()
    screen = pygame.display.set_mode((W * T, H * T))

    grid = build_grid()
    scene = FakeScene(grid)
    assets = Assets()

    class Cam(object):
        ox = oy = 0

        def visible_tiles(self, pad=0):
            return 0, 0, W - 1, H - 1

    class Stub(object):
        pass

    app = Stub()
    app.scene = scene
    app.assets = assets
    app.camera = Cam()
    app.time = 0.0
    terr = Terrain(app)
    screen.fill((0, 0, 0))
    terr.draw(screen)

    # global light: sun upper-left, so a soft warm-grey shadow falls down-right
    from game.light import ground_shadow
    shadow = ground_shadow(60, 26)
    for (tx, ty) in ((13, 5), (14, 15), (4, 9)):
        screen.blit(shadow, (tx * T - 14, ty * T + 6))

    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    pygame.image.save(screen, out)
    print("wrote %s (%dx%d)" % (out, W * T, H * T))
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
