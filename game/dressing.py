"""Phase 9 ground dressing: scattered detail on the grass that nothing else uses.

The density check found no *bare* 8x8 region, but 67 regions out of 1764 were less
than a quarter dressed and the sparsest held a single feature in 64 tiles - the
grass south-east of the pond and the strip north-west of the windmill. This
scatters wildflowers, tufts, mushrooms, pebbles, bushes and stumps across those.

It is dressing, not layout: nothing supplied is moved or duplicated, every piece
is derived deterministically from its tile position so the town looks identical
every run, and none of it takes a collider - you walk straight over all of it.

Two rules from the Phase 7 brief carry over: heavier at the forest edge, sparse
on the roads.
"""
from . import config

# (sprite, weight) - the ground detail already sliced from the props sheet
DETAIL = [
    ("props/grass_tuft.png", 26), ("props/grass_tuft_b.png", 20),
    ("props/grass_tuft_c.png", 20), ("props/wildflowers.png", 12),
    ("props/mushrooms.png", 5), ("props/mushrooms_b.png", 4),
    ("props/pebbles.png", 5), ("props/pebbles_b.png", 4),
    ("props/bush.png", 3), ("props/bush_flowering.png", 2),
    ("props/tree_stump.png", 1), ("props/boulder_b.png", 1),
]
_TOTAL = sum(w for _, w in DETAIL)

GRASS = ("g1", "g2", "g3", "g4")
NEAR_ROAD = ("road", "path", "cobble", "stair", "bridge", "sand")

BASE_CHANCE = 0.17          # on open grass
FOREST_EDGE_CHANCE = 0.38   # within 2 tiles of the canopy
ROAD_CHANCE = 0.02          # within 1 tile of a road or path


def _h(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / float(0xFFFFFFFF)


class Dressing(object):
    def __init__(self, app):
        self.app = app
        self.scene = app.scene
        self._items = None

    def _occupied(self):
        s = self.scene
        occ = set()
        for b in s.kind("building"):
            x0, y0, x1, y1 = b["footprint"]
            for y in range(y0 - 1, y1 + 2):
                for x in range(x0 - 1, x1 + 2):
                    occ.add((x, y))
        for p in s.kind("prop"):
            occ.add((int(p["tile_x"]), int(p["tile_y"])))
        for f in s.kind("fauna"):
            occ.add((int(f["tile_x"]), int(f["tile_y"])))
        for pen in s.kind("pen"):
            x0, y0, x1, y1 = pen["rect"]
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    occ.add((x, y))
        for c in s.kind("character"):
            occ.add((int(c["tile_x"]), int(c["tile_y"])))
        return occ

    def _near(self, x, y, surfaces, rad):
        s = self.scene
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if s.surface(x + dx, y + dy) in surfaces:
                    return True
        return False

    def build(self):
        if self._items is not None:
            return self._items
        s = self.scene
        occ = self._occupied()
        out = []
        t = s.tile
        for y in range(4, s.h - 4):
            for x in range(4, s.w - 4):
                if (x, y) in occ or s.blocked(x, y):
                    continue
                if s.surface(x, y) not in GRASS:
                    continue
                if self.app.forest.choice(x, y):
                    continue
                if self._near(x, y, NEAR_ROAD, 1):
                    chance = ROAD_CHANCE
                elif self._near(x, y, ("forest", "forest2"), 2):
                    chance = FOREST_EDGE_CHANCE
                else:
                    chance = BASE_CHANCE
                if _h(x, y, 77) > chance:
                    continue
                pick = _h(x, y, 91) * _TOTAL
                name = DETAIL[-1][0]
                acc = 0.0
                for n, w in DETAIL:
                    acc += w
                    if pick < acc:
                        name = n
                        break
                img = self.app.assets.sprite(name)
                if img is None:
                    continue
                jx = int((_h(x, y, 101) - 0.5) * 14)
                jy = int((_h(x, y, 103) - 0.5) * 10)
                bx = int((x + 0.5) * t) + jx
                by = int((y + 1) * t) + jy
                out.append({
                    "img": img,
                    "x": bx - img.get_width() // 2,
                    "y": by - img.get_height(),
                    "baseline": by,
                    "layer": "decor",
                    # tufts and flowers sit flat; bushes, stumps and boulders
                    # have enough height to earn a shadow
                    "shadow": name.split("/")[1].startswith(
                        ("bush", "tree_stump", "boulder")),
                    "id": "dress_%d_%d" % (x, y),
                    "tile": (x, y),
                })
        self._items = out
        return out

    def items(self):
        return self.build()
