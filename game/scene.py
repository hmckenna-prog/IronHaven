"""Load data/scene.json and answer questions about the world.

Nothing here invents geometry. Every position, footprint and collider comes from
the scene file, which tools/build_scene.py derives from the two supplied layout
files. Ground Rule 5: never hardcode a position.
"""
import json

from . import config


class Scene(object):
    def __init__(self, path=None):
        with open(path or config.SCENE) as f:
            self.raw = json.load(f)
        m = self.raw["metadata"]
        self.tile = m["tile_size"]
        self.w = m["map_w"]
        self.h = m["map_h"]
        self.char_map = m["char_map"]
        self.legend = self.raw["legend"]
        self.features = self.raw["features"]
        self.ground = self.raw["ground"]
        self.placements = self.raw["placements"]
        self._blocked = [[c == "1" for c in row] for row in self.raw["blocked"]]
        self.by_kind = {}
        for p in self.placements:
            self.by_kind.setdefault(p["kind"], []).append(p)
        self.by_id = {p["id"]: p for p in self.placements}
        self.pens = {p["id"]: p["rect"] for p in self.by_kind.get("pen", [])}

    # --- terrain ---------------------------------------------------------
    def surface(self, x, y):
        """Legend surface name at a tile, or None off-map."""
        if not (0 <= x < self.w and 0 <= y < self.h):
            return None
        return self.char_map[self.ground[y][x]]

    def is_forest(self, x, y):
        return self.surface(x, y) == "forest"

    def forest_is_interior(self, x, y):
        """True when all four orthogonal neighbours are also canopy. Used to
        pick the darker forest2 tile so the frame reads as thinning inward
        (DECISIONS D04)."""
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if not self.is_forest(x + dx, y + dy):
                return False
        return True

    def surface_for_render(self, x, y):
        s = self.surface(x, y)
        if s == "forest" and self.forest_is_interior(x, y):
            return "forest2"
        return s

    # --- collision -------------------------------------------------------
    def blocked(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return True
        return self._blocked[y][x]

    def walkable(self, x, y):
        return not self.blocked(x, y)

    def blocked_px(self, px, py):
        return self.blocked(int(px // self.tile), int(py // self.tile))

    def set_blocked(self, x, y, value=True):
        """Used by later phases to add fence and prop colliders on top of the
        terrain ones."""
        if 0 <= x < self.w and 0 <= y < self.h:
            self._blocked[y][x] = value

    # --- lookups ---------------------------------------------------------
    def kind(self, name):
        return self.by_kind.get(name, [])

    def spawn_of(self, pid):
        p = self.by_id.get(pid)
        if not p:
            return None
        if "spawn" in p:
            return tuple(p["spawn"])
        return (int(p["tile_x"]), int(p["tile_y"]))

    def pixel_bounds(self):
        return self.w * self.tile, self.h * self.tile
