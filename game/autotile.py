"""Bitmask resolver for the 12-piece autotile sets.

The generated sets are overlays, not full tiles, and they are drawn by the
*lower-priority* surface on top of the higher-priority one. So a road tile with
grass to the north gets a grass edge overlay along its top: the boundary is grass
encroaching on the road, with a dithered wobbling edge, rather than the two
surfaces meeting in a straight line.

For a tile of surface S, looking at its eight neighbours:
  - a cardinal neighbour of lower priority contributes its EDGE piece
  - a diagonal neighbour of lower priority, whose two flanking cardinals are
    both NOT lower priority, contributes its OUTER CORNER piece
  - two adjacent cardinals both of lower priority contribute the INNER CORNER
    piece that fills the wedge between them

That is 4 + 4 + 4 = 12 pieces, which is exactly what tools/make_tiles.py emits.
"""
import json
import os

from . import config

CARDINALS = [("n", 0, -1), ("e", 1, 0), ("s", 0, 1), ("w", -1, 0)]
DIAGONALS = [("ne", 1, -1, "n", "e"), ("se", 1, 1, "s", "e"),
             ("sw", -1, 1, "s", "w"), ("nw", -1, -1, "n", "w")]
# which inner-corner piece fills the wedge between two cardinals
INNER_FOR = {("n", "e"): "i_ne", ("s", "e"): "i_se",
             ("s", "w"): "i_sw", ("n", "w"): "i_nw"}

# surface name -> overlay file prefix. Surfaces with no set never overlay
# anything (they are either the softest thing around or have no set generated).
OVERLAY_PREFIX = {
    "g1": "grass1", "g2": "grass2", "g3": "grass3", "g4": "grass4",
    "tilled": "tilled", "sand": "sand", "path": "path", "road": "road",
    "cobble": "cobble", "stair": "stair", "bridge": "bridge",
    "water": "water", "water_deep": "water_deep",
    # rock overlays into the water around the island, giving it a soft rocky
    # shoreline. stepping_stone has no set: it shares deep water's priority so it
    # never overlays anything, and its own tile already contains its water.
    "rock": "rock",
}


class Autotiler(object):
    def __init__(self, scene, assets):
        self.scene = scene
        self.assets = assets
        meta_p = os.path.join(config.TILES_DIR, "tiles.json")
        self.meta = json.load(open(meta_p)) if os.path.isfile(meta_p) else {}
        self.priority = self.meta.get("priority", {})
        self.variants = self.meta.get("variants", 1)
        self._cache = {}

    def pri(self, surf):
        return self.priority.get(surf, 0)

    def overlay(self, surf, piece, x=0, y=0):
        """One overlay piece. The variant is chosen from the tile position so a
        long boundary does not repeat the same scallop tile after tile."""
        pref = OVERLAY_PREFIX.get(surf)
        if not pref:
            return None
        v = (x * 7 + y * 13 + hash(piece) % 5) % self.variants
        return self.assets.tile("at_%s_%s_v%d.png" % (pref, piece, v))

    def pieces_for(self, x, y):
        """List of (surface, piece) overlays to draw on the tile at (x, y),
        in draw order. Cached: the terrain never changes at runtime."""
        key = (x, y)
        hit = self._cache.get(key)
        if hit is not None:
            return hit

        s = self.scene.surface_for_render(x, y)
        out = []
        if s is None:
            self._cache[key] = out
            return out
        mine = self.pri(s)

        def neighbour(dx, dy):
            n = self.scene.surface_for_render(x + dx, y + dy)
            # off-map reads as the same surface, so the map border does not
            # sprout a spurious edge all the way round
            return s if n is None else n

        lower_card = {}
        for name, dx, dy in CARDINALS:
            n = neighbour(dx, dy)
            if self.pri(n) < mine:
                lower_card[name] = n
                out.append((n, name))

        # inner corners where two adjacent cardinals are both softer
        for (a, b), piece in INNER_FOR.items():
            if a in lower_card and b in lower_card:
                # both sides bleed in, so fill the wedge with whichever of the
                # two is softer (lower priority wins the corner)
                na, nb = lower_card[a], lower_card[b]
                n = na if self.pri(na) <= self.pri(nb) else nb
                out.append((n, piece))

        # outer corners for diagonal-only neighbours
        for name, dx, dy, ca, cb in DIAGONALS:
            if ca in lower_card or cb in lower_card:
                continue
            n = neighbour(dx, dy)
            if self.pri(n) < mine:
                out.append((n, name))

        self._cache[key] = out
        return out
