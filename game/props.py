"""The 96 props and the 4 fenced pens, all at the tiles placements.json gives.

Nothing here chooses a position. A prop with a note belongs to its structure and
is not relocated; the pens are fenced from their supplied rects with the fence
type the prompt specifies - split-rail for the fields and paddocks, picket for
gardens, stone for the chapel and forge yards.
"""
import pygame

from . import config

FENCE_SPRITE = {
    "fence_rail": "props/fence_rail.png",
    "fence_picket": "props/fence_picket.png",
    "stone_wall": "props/stone_wall.png",
}
GATE_SPRITE = "props/garden_gate.png"


class Props(object):
    def __init__(self, app):
        self.app = app
        self.scene = app.scene
        self.assets = app.assets

    # ------------------------------------------------------------------
    def items(self):
        out = []
        t = self.scene.tile
        for p in self.scene.kind("prop"):
            if not p.get("path"):
                continue
            if p["asset"] == "brazier":
                # game/demondoor.py draws these, swapping cold for lit with the
                # door's own state
                continue
            img = self.assets.sprite(p["path"], p.get("size"))
            if img is None:
                continue
            # planted by baseline: bottom-centre on the prop's own tile, so it
            # sits on the ground and y-sorts against the crowd
            bx = int((p["tile_x"] + 0.5) * t)
            by = int((p["tile_y"] + 1) * t)
            wide = p.get("size") and p["size"][0] > t * 1.6
            out.append({
                "img": img,
                "x": bx - img.get_width() // 2,
                "y": by - img.get_height(),
                "baseline": by,
                "layer": "decor",
                # ground dressing casts no shadow of its own; anything with
                # height does
                "shadow": p["asset"] not in FLAT,
                "shadow_w": max(8, int(img.get_width() * (0.9 if wide else 0.75))),
                "id": p["id"],
            })
        out.extend(self._pens())
        return out

    # ------------------------------------------------------------------
    def _pens(self):
        """Fence each supplied pen rect, leaving a gate so the livestock has a
        way in and the player can follow."""
        out = []
        t = self.scene.tile
        for pen in self.scene.kind("pen"):
            x0, y0, x1, y1 = pen["rect"]
            kind = pen.get("fence", "fence_picket")
            path = FENCE_SPRITE.get(kind, FENCE_SPRITE["fence_picket"])
            run_h = int(t * 0.66)
            horiz = self.assets.sprite(path, [t, run_h])
            if horiz is None:
                continue
            # A fence running north-south does have its rails running
            # north-south, so the vertical sides are the rotated sprite - but
            # rotated at full width a two-rail fence reads as a ladder. Slimmed
            # to half a tile it reads as a fence line seen along its length.
            vert = pygame.transform.rotate(horiz, 90)
            vert = pygame.transform.scale(
                vert, (max(4, int(t * 0.5)), int(t * 1.02)))
            gate = self.assets.sprite(GATE_SPRITE, [int(t * 0.92), int(t * 0.95)])
            gate_x = (x0 + x1) // 2

            def seg(x, y, img, tag):
                out.append({
                    "img": img,
                    "x": x * t + (t - img.get_width()) // 2,
                    "y": (y + 1) * t - img.get_height(),
                    "baseline": (y + 1) * t,
                    "layer": "decor", "shadow": False,
                    "id": "%s_%s_%d_%d" % (pen["id"], tag, x, y),
                })

            for x in range(x0, x1 + 1):
                seg(x, y0, horiz, "n")
                if x == gate_x and gate is not None:
                    seg(x, y1, gate, "gate")
                else:
                    seg(x, y1, horiz, "s")
            for y in range(y0 + 1, y1):
                seg(x0, y, vert, "w")
                seg(x1, y, vert, "e")
        return out


# props flat enough on the ground that a cast shadow would look wrong
FLAT = {
    "wildflowers", "mushrooms", "pebbles", "grass_tuft", "training_mat",
    "koi_pond", "cabbage_plot", "carrot_plot", "footbridge",
}
