"""Ground renderer: the 60 supplied strings, one tile each, plus autotiled
boundaries and the animated water.

The grass variants 1-4 come straight from the grid characters, so the noise is
exactly what terrain.json says and is stable between runs (Phase 2's check is
char-for-char). The renderer never invents terrain.
"""
from . import config
from .autotile import Autotiler

# surface -> the base tile file drawn for it
BASE_TILE = {
    "g1": "grass_1.png", "g2": "grass_2.png", "g3": "grass_3.png",
    "g4": "grass_4.png",
    "forest": "forest_1.png", "forest2": "forest2_1.png",
    "road": "road_1.png", "path": "path_1.png",
    "cobble": "cobble_1.png", "stair": "stair_1.png",
    "sand": "sand_1.png", "tilled": "tilled_1.png",
    "bridge": "bridge_deck.png",
    "rock": "rock_1.png",
}
WATER_FRAMES = 4
WATER_FPS = 4.0

# Surfaces whose base tile animates. Everything else is static and can be baked
# into one big surface once, at load.
ANIMATED = ("water", "water_deep", "stepping_stone")


class Terrain(object):
    def __init__(self, app):
        self.app = app
        self.scene = app.scene
        self.assets = app.assets
        self.auto = Autotiler(app.scene, app.assets)
        self._cobble_alt = {}
        self.baked = None

    def water_tile(self, surf, x, y, frame):
        if surf == "water_deep":
            return self.assets.tile("water_deep_f%d.png" % frame)
        # two shallow variants, chosen by position so the surface is not uniform
        v = 1 if ((x * 7 + y * 13) % 5) < 3 else 2
        return self.assets.tile("water_%d_f%d.png" % (v, frame))

    def stepping_stone_tile(self, x, y, frame):
        """A stone standing in water. The stone that sits in shallow water gets
        the shallow variant, so its surroundings match the pond around it."""
        shallow = False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if self.scene.surface(x + dx, y + dy) == "water":
                shallow = True
                break
        if shallow:
            return self.assets.tile("stepping_stone_shallow_f%d.png" % frame)
        v = 1 if ((x * 5 + y * 7) % 4) < 2 else 2
        return self.assets.tile("stepping_stone_%d_f%d.png" % (v, frame))

    def bridge_tile(self, x, y):
        """A top-down bridge is a deck with a parapet down each side, so the
        part depends on whether this B tile has bridge above and below it."""
        above = self.scene.surface(x, y - 1) == "bridge"
        below = self.scene.surface(x, y + 1) == "bridge"
        if not above and below:
            return self.assets.tile("bridge_rail_n.png")
        if above and not below:
            return self.assets.tile("bridge_rail_s.png")
        return self.assets.tile("bridge_deck.png")

    def base_for(self, surf, x, y, frame):
        if surf == "bridge":
            return self.bridge_tile(x, y)
        if surf == "stepping_stone":
            return self.stepping_stone_tile(x, y, frame)
        if surf == "rock":
            v = 1 if ((x * 3 + y * 5) % 5) < 3 else 2
            return self.assets.tile("rock_%d.png" % v)
        if surf in ("water", "water_deep"):
            return self.water_tile(surf, x, y, frame)
        if surf == "cobble":
            v = 1 if ((x * 5 + y * 3) % 7) < 4 else 2
            return self.assets.tile("cobble_%d.png" % v)
        if surf in ("road", "path"):
            v = 1 if ((x * 3 + y * 11) % 6) < 4 else 2
            return self.assets.tile("%s_%d.png" % (surf, v))
        name = BASE_TILE.get(surf)
        return self.assets.tile(name) if name else None

    # ------------------------------------------------------------------
    def bake(self):
        """Compose every static ground tile and autotile overlay into one
        full-map surface, once.

        A frame was issuing ~627 base-tile blits plus ~218 overlay blits, none of
        which ever change. Baking them leaves one clipped blit per frame, which is
        what makes a WebAssembly build viable - per-blit overhead through Python
        is the thing that would sink it - and it costs nothing on the desktop
        either.

        Tiles whose base animates (water, deep water, stepping stones) are left
        transparent here and drawn per frame *underneath* this surface, so their
        static overlays - the grass shoreline creeping over the water - still come
        from the bake and land on top of the moving water.
        """
        import pygame
        t = self.scene.tile
        w, h = self.scene.pixel_bounds()
        baked = pygame.Surface((w, h), pygame.SRCALPHA)
        blit = baked.blit
        n_base = n_ov = 0
        for y in range(self.scene.h):
            for x in range(self.scene.w):
                s = self.scene.surface_for_render(x, y)
                px, py = x * t, y * t
                if s not in ANIMATED:
                    base = self.base_for(s, x, y, 0)
                    if base is not None:
                        blit(base, (px, py))
                        n_base += 1
                for nsurf, piece in self.auto.pieces_for(x, y):
                    ov = self.auto.overlay(nsurf, piece, x, y)
                    if ov is not None:
                        blit(ov, (px, py))
                        n_ov += 1
        self.baked = baked
        return n_base, n_ov

    # ------------------------------------------------------------------
    def draw(self, surf_target):
        cam = self.app.camera
        t = self.scene.tile
        frame = int(self.app.time * WATER_FPS) % WATER_FRAMES
        x0, y0, x1, y1 = cam.visible_tiles()
        ox, oy = cam.ox, cam.oy
        blit = surf_target.blit

        if self.baked is None:
            # unbaked path, kept so the tile pipeline stays testable per tile
            for y in range(y0, y1 + 1):
                sy = y * t - oy
                for x in range(x0, x1 + 1):
                    sx = x * t - ox
                    s = self.scene.surface_for_render(x, y)
                    base = self.base_for(s, x, y, frame)
                    if base is not None:
                        blit(base, (sx, sy))
                    for nsurf, piece in self.auto.pieces_for(x, y):
                        ov = self.auto.overlay(nsurf, piece, x, y)
                        if ov is not None:
                            blit(ov, (sx, sy))
            return

        # animated bases first, only where the map actually has them
        for y in range(y0, y1 + 1):
            sy = y * t - oy
            for x in range(x0, x1 + 1):
                s = self.scene.surface_for_render(x, y)
                if s not in ANIMATED:
                    continue
                base = self.base_for(s, x, y, frame)
                if base is not None:
                    blit(base, (x * t - ox, sy))

        # then the whole static ground in one clipped blit
        import pygame
        blit(self.baked, (0, 0),
             area=pygame.Rect(ox, oy, config.SCREEN_W, config.SCREEN_H))
