"""The layered renderer.

Ground Rule 8's layer order, low to high:
    ground < ground_overlay < decor < building < entity < overhang

ground and ground_overlay are the tile pass (game/terrain.py). decor, building
and entity are a single y-sorted pass so a player can walk behind a cottage and
in front of the next one - sorting by sprite baseline, which the slicer recorded
for every sprite. overhang draws last, unsorted, for anything that must sit over
everything (roof eaves, canopy tops).

Static items are built once. Dynamic items - the player, the crowd, the animals -
are collected each frame from whatever systems provide them.
"""
from . import config
from .light import ground_shadow

SORTED_LAYERS = ("decor", "building", "entity")
LAYER_RANK = dict((n, i) for i, n in enumerate(config.LAYERS))

# decor, building and entity share one rank so that BASELINE decides their order,
# not the layer name. Ranking them separately means every entity draws above
# every building, so the player can never walk behind a cottage - and Phase 3
# asks explicitly for y-sorting by sprite baseline. Ground and ground_overlay
# still sit below the band and overhang still sits above it, which is what
# Ground Rule 8's ordering is for. See DECISIONS D13.
BAND_RANK = LAYER_RANK["decor"]


def _rank(layer):
    if layer in SORTED_LAYERS:
        return BAND_RANK
    return LAYER_RANK.get(layer, BAND_RANK)


class Renderer(object):
    def __init__(self, app):
        self.app = app
        self.static = []
        self.providers = []     # callables returning iterables of items
        self.overlays = []      # callables drawing straight to the screen, last
        self.debug_collision = getattr(app.args, "debug_collision", False)

    # ------------------------------------------------------------------
    def add_static(self, items):
        self.static.extend(items)
        self.static.sort(key=self._sort_key)

    def add_provider(self, fn):
        self.providers.append(fn)

    def add_overlay(self, fn):
        self.overlays.append(fn)

    @staticmethod
    def _sort_key(it):
        return (_rank(it.get("layer", "decor")),
                it.get("baseline", it.get("y", 0)),
                it.get("x", 0))

    # ------------------------------------------------------------------
    def draw(self, surf):
        app = self.app
        cam = app.camera
        ox, oy = cam.ox, cam.oy
        vx0, vy0 = ox - 96, oy - 160
        vx1, vy1 = ox + config.SCREEN_W + 96, oy + config.SCREEN_H + 96

        # ground + ground_overlay
        app.terrain.draw(surf)

        if self.debug_collision:
            self._draw_collision(surf)

        # gather the y-sorted pass
        items = []
        for it in self.static:
            if it["x"] > vx1 or it["y"] > vy1:
                continue
            if it["x"] + it["img"].get_width() < vx0:
                continue
            if it["y"] + it["img"].get_height() < vy0:
                continue
            items.append(it)
        for fn in self.providers:
            for it in fn():
                if it is None or it.get("img") is None:
                    continue
                if it["x"] > vx1 or it["y"] > vy1:
                    continue
                if it["x"] + it["img"].get_width() < vx0:
                    continue
                if it["y"] + it["img"].get_height() < vy0:
                    continue
                items.append(it)
        items.sort(key=self._sort_key)

        blit = surf.blit
        # shadows first, all of them, so no sprite casts a shadow over another
        # sprite that is meant to be in front of it
        for it in items:
            if not it.get("shadow"):
                continue
            img = it["img"]
            w = it.get("shadow_w") or max(6, int(img.get_width() * 0.78))
            hh = max(4, int(w * 0.32))
            sh = ground_shadow(w, hh)
            cx = it["x"] + img.get_width() // 2
            by = it.get("baseline", it["y"] + img.get_height())
            # Sun upper-left, so the shadow is offset down-right. The offset is a
            # fifth of the shadow's width: at the 2px it started as, the
            # direction was undetectable and tools/check_palette.py could not
            # measure it either side of a lantern post.
            dx = max(3, int(w * 0.20))
            dy = max(2, int(hh * 0.35))
            blit(sh, (cx - w // 2 + dx - ox, by - hh // 2 + dy - oy))

        for it in items:
            if it.get("glow"):
                g, gr = it["glow"]
                cx = it["x"] + it["img"].get_width() // 2 + it.get("glow_dx", 0)
                cy = it.get("glow_y", it["y"] + it["img"].get_height() // 3)
                blit(g, (cx - gr - ox, cy - gr - oy), special_flags=0)
            blit(it["img"], (it["x"] - ox, it["y"] - oy))
            if it.get("after"):
                it["after"](surf, it, ox, oy)

        for fn in self.overlays:
            fn(surf)

    # ------------------------------------------------------------------
    def _draw_collision(self, surf):
        import pygame
        cam = self.app.camera
        t = self.app.scene.tile
        x0, y0, x1, y1 = cam.visible_tiles(0)
        tint = pygame.Surface((t, t), pygame.SRCALPHA)
        tint.fill((220, 40, 40, 70))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if self.app.scene.blocked(x, y):
                    surf.blit(tint, (x * t - cam.ox, y * t - cam.oy))
