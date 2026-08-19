"""Place the 20 structures exactly where placements.json puts them.

Every footprint, door tile and collider comes from data/scene.json, which
tools/build_scene.py derived from the supplied layout. Nothing here chooses a
position. A building's sprite is planted by its baseline - bottom-centre on the
front edge of its footprint - so the walls line up with the inset collider and
the roof rises above it, and it y-sorts against the crowd by that same baseline.

Two things are not plain buildings:
  - the graveyard has no sprite at all. It is a fenced yard, so it is drawn as a
    stone wall around its rect with a gate facing the chapel.
  - the demon door is state-driven; game/demondoor.py owns it from Phase 6, and
    until then it draws its dormant state.
"""
from . import config

FENCE_STONE = "props/stone_wall.png"
FENCE_GATE = "props/garden_gate.png"


class Buildings(object):
    def __init__(self, app):
        self.app = app
        self.scene = app.scene
        self.assets = app.assets

    # ------------------------------------------------------------------
    def items(self):
        out = []
        t = self.scene.tile
        for b in self.scene.kind("building"):
            if b["id"] == "graveyard":
                out.extend(self._graveyard(b))
                continue
            if not b.get("path"):
                continue
            img = self.assets.sprite(b["path"], b.get("size"))
            if img is None:
                continue
            # bottom-centre of the sprite on the footprint's front edge
            bx = int(b["tile_x"] * t)
            by = int(b["tile_y"] * t)
            out.append({
                "img": img,
                "x": bx - img.get_width() // 2,
                "y": by - img.get_height(),
                "baseline": by,
                "layer": b.get("layer", "building"),
                "shadow": True,
                "shadow_w": max(12, int((b["footprint"][2] - b["footprint"][0] + 1)
                                        * t * 0.88)),
                "id": b["id"],
            })
        return out

    # ------------------------------------------------------------------
    def _graveyard(self, b):
        """A fenced yard rather than a structure - it has no sprite on the sheet.
        Drawn as a low stone wall around its rect with a gate on the south side
        facing the chapel door. The interior stays walkable, which is what the
        prompt means by 'a fenced yard, not a collider'.

        The wall sprite is a horizontal run, so the east and west sides use a
        rotated copy; using the horizontal art on all four sides reads as a row
        of loose grey dashes rather than an enclosure.
        """
        out = []
        t = self.scene.tile
        x0, y0, x1, y1 = b["footprint"]
        run_h = int(t * 0.60)
        wall_h = self.assets.sprite(FENCE_STONE, [t, run_h])
        gate = self.assets.sprite(FENCE_GATE, [int(t * 0.9), int(t * 0.95)])
        if wall_h is None:
            return out
        import pygame
        # slimmed, for the same reason as the pen fences in game/props.py: a
        # rotated wall run at full width reads as a ladder rather than a wall
        wall_v = pygame.transform.rotate(wall_h, 90)
        wall_v = pygame.transform.scale(
            wall_v, (max(4, int(t * 0.55)), int(t * 1.02)))
        gate_x = (x0 + x1) // 2

        def seg(x, y, img, tag):
            out.append({
                "img": img,
                "x": x * t + (t - img.get_width()) // 2,
                "y": (y + 1) * t - img.get_height(),
                "baseline": (y + 1) * t,
                "layer": "decor", "shadow": False,
                "id": "graveyard_%s_%d_%d" % (tag, x, y),
            })

        for x in range(x0, x1 + 1):
            seg(x, y0, wall_h, "n")
            if x == gate_x and gate is not None:
                seg(x, y1, gate, "gate")
            else:
                seg(x, y1, wall_h, "s")
        for y in range(y0 + 1, y1):
            seg(x0, y, wall_v, "w")
            seg(x1, y, wall_v, "e")
        return out
