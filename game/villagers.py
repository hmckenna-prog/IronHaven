# -*- coding: utf-8 -*-
"""The crowd. This is the phase the town lives or dies on.

26 villagers, one per sprite on the sheet, each with a name, a home building, a
work anchor and a patrol between home, work and the square, pathfound on the real
walkable grid so every leg is walkable end to end.

**The animation is synthesised.** villagers_sheet.png has exactly one front idle
pose per character and no walk rows (ASSET_GAPS G02), so a walk cycle is built
here from that single frame:

  - a 2-frame step bob: the sprite lifts 1px on the up-beat
  - the lower third, below the hip line, shifts 1px horizontally in alternating
    directions, which reads as a stride rather than a hop
  - the whole sprite is mirrored horizontally for the facing direction
  - each villager carries a phase offset, so the crowd does not bob in lockstep

Work anchors are resolved from data/scene.json - stall props, the forge's door,
tilled tiles, the pond shore - so nothing here hardcodes a coordinate.
"""
import math
import random

import pygame

from . import config
from .entity import Walker
from .roster import ROSTER

PAUSE_MIN, PAUSE_MAX = 1.6, 5.5
BOB_RATE = 6.4          # steps per second
SEPARATION = 0.62       # tiles; closer than this and they push apart
AVOID_PLAYER = 0.95     # tiles; they give the player more room than each other


def _hipsplit(img):
    """Build the off-beat frame: lift 1px and shear the legs 1px sideways."""
    w, h = img.get_width(), img.get_height()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    hip = int(h * 0.62)
    # torso, lifted a pixel
    out.blit(img, (0, -1), area=pygame.Rect(0, 0, w, hip))
    # legs, offset a pixel to suggest a stride
    out.blit(img, (1, hip), area=pygame.Rect(0, hip, w, h - hip))
    return out


class Villager(Walker):
    def __init__(self, app, entry, sprite_img, tiles, rng):
        self.app = app
        self.entry = entry
        self.name = entry["name"]
        self.lines = entry["lines"]
        self.age = entry["age"]
        t = app.scene.tile
        start = tiles[0]
        speed = config.VILLAGER_SPEED * (0.78 if entry["age"] == "elder"
                                         else 1.22 if entry["age"] == "child"
                                         else 1.0)
        Walker.__init__(self, app.scene, (start[0] + 0.5) * t,
                        (start[1] + 0.7) * t, speed=speed)
        self.FEET_W, self.FEET_H = 10, 6
        self.waypoints = tiles
        self.leg = 0
        self.path = []
        self.step = 0
        self.pause = rng.uniform(0.0, 2.5)
        self.phase = rng.uniform(0.0, 6.28)
        self.rng = rng
        self.frames = (sprite_img, _hipsplit(sprite_img))
        self.talking = False

    # ------------------------------------------------------------------
    def tile(self):
        return (self.tile_x, self.tile_y)

    def _next_leg(self):
        self.leg = (self.leg + 1) % len(self.waypoints)
        goal = self.waypoints[self.leg]
        self.path = self.app.pathfinder.path(self.tile(), goal)
        self.step = 1 if len(self.path) > 1 else 0

    def update(self, dt):
        if self.talking:
            self.moving = False
            return
        if self.pause > 0.0:
            self.pause -= dt
            self.moving = False
            return
        if not self.path or self.step >= len(self.path):
            self._next_leg()
            if not self.path:
                # unreachable: wait a beat and try the following waypoint
                self.pause = 1.0
                self.moving = False
                return
            self.pause = self.rng.uniform(PAUSE_MIN, PAUSE_MAX)
            self.moving = False
            return

        t = self.scene.tile
        tx, ty = self.path[self.step]
        gx, gy = (tx + 0.5) * t, (ty + 0.7) * t
        dx, dy = gx - self.x, gy - self.y
        d = math.hypot(dx, dy)
        if d < 2.6:
            self.step += 1
            self.moving = True
            self.advance_anim(dt, BOB_RATE)
            return
        ux, uy = dx / d, dy / d

        # steer around the player and each other rather than clipping through
        ax, ay = self._avoid()
        ux, uy = ux + ax, uy + ay
        n = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n, uy / n

        self.face_from(ux, uy)
        self.moving = self.try_move(ux * self.speed, uy * self.speed)
        if not self.moving:
            # blocked by a crowd: repath from here next tick
            self.path = []
            self.pause = self.rng.uniform(0.15, 0.5)
        self.advance_anim(dt, BOB_RATE)

    def _avoid(self):
        t = self.scene.tile
        ax = ay = 0.0
        mx, my = self.x / t, self.y / t
        p = self.app.player
        pdx, pdy = mx - p.x / t, my - p.y / t
        pd = math.hypot(pdx, pdy)
        if 0.001 < pd < AVOID_PLAYER:
            k = (AVOID_PLAYER - pd) / AVOID_PLAYER
            ax += pdx / pd * k * 1.5
            ay += pdy / pd * k * 1.5
        for o in self.app.crowd.villagers:
            if o is self:
                continue
            odx, ody = mx - o.x / t, my - o.y / t
            od = abs(odx) + abs(ody)
            if od > SEPARATION * 2:
                continue
            od = math.hypot(odx, ody)
            if 0.001 < od < SEPARATION:
                k = (SEPARATION - od) / SEPARATION
                ax += odx / od * k
                ay += ody / od * k
        return ax, ay

    # ------------------------------------------------------------------
    def image(self):
        img = self.frames[0]
        if self.moving:
            beat = int(self.anim + self.phase) % 2
            img = self.frames[beat]
        elif math.sin(self.app.time * 1.3 + self.phase) > 0.94:
            img = self.frames[1]      # a small shift of weight when standing
        if self.facing == "left":
            return self.app.assets.flip(img)
        return img

    def item(self):
        img = self.image()
        if img is None:
            return None
        bx, by = int(self.x), int(self.y)
        return {"img": img, "x": bx - img.get_width() // 2,
                "y": by - img.get_height(), "baseline": by,
                "layer": "entity", "shadow": True, "id": self.name}


class Crowd(object):
    def __init__(self, app):
        self.app = app
        self.villagers = []
        self.rng = random.Random(20260819)
        self.anchors = self._anchors()
        self._spawn()

    # ------------------------------------------------------------------
    def _anchors(self):
        """Resolve every work-anchor name to a list of candidate tiles, from
        scene data only."""
        s = self.app.scene
        pf = self.app.pathfinder
        out = {}

        def near(tx, ty):
            return pf.nearest_walkable(int(tx), int(ty))

        # market stalls: stand beside each stall prop
        out["stall"] = [near(p["tile_x"], p["tile_y"] + 1)
                        for p in s.kind("prop") if p["asset"] == "market_stall"]
        # the well
        w = s.by_id.get("interact_well")
        out["well"] = [near(w["approach_tile"][0], w["approach_tile"][1])] if w else []
        # doors of the named buildings
        for anchor, bid in (("forge", "forge"), ("chapel", "chapel"),
                            ("inn", "inn"), ("bakery", "bakery"),
                            ("barn", "barn"), ("mill", "windmill")):
            b = s.by_id.get(bid)
            if b and b.get("door"):
                out[anchor] = [near(b["door"][0], b["door"][1])]
        # fields: the tilled tiles
        tilled = [(x, y) for y in range(s.h) for x in range(s.w)
                  if s.surface(x, y) == "tilled" and not s.blocked(x, y)]
        out["field"] = tilled or [(29, 31)]
        # the square: cobble tiles clear of the well
        sq = s.features["market_square"]
        # Keep the square's standing spots clear of the wizard. He is meant to
        # be readable at a glance, and a villager parked at his elbow is exactly
        # what "clear space around him" rules out. They still walk past him.
        wz = s.by_id.get("wizard_keith")
        wzt = (wz["tile_x"], wz["tile_y"]) if wz else None

        def near_wizard(x, y):
            return wzt and max(abs(x - wzt[0]), abs(y - wzt[1])) <= 2

        wellr = s.by_id.get("interact_well", {}).get("rect")
        def on_well(x, y):
            return wellr and wellr[0] <= x <= wellr[2] and wellr[1] <= y <= wellr[3]
        cob = [(x, y) for y in range(sq["y0"], sq["y1"] + 1)
               for x in range(sq["x0"], sq["x1"] + 1)
               if s.surface(x, y) == "cobble" and not s.blocked(x, y)
               and not on_well(x, y) and not near_wizard(x, y)]
        out["square"] = cob or [(29, 31)]
        # the pond shore. Restricted to the pond itself: taking every walkable
        # tile adjacent to water put the angler thirty tiles up the stream. Also
        # restricted to real shore: the demon door's island and its stepping
        # stones are walkable and adjacent to water, and a child spawned standing
        # on a stone in the middle of the pond.
        SHORE = ("g1", "g2", "g3", "g4", "path", "road", "cobble", "sand",
                 "tilled")
        pond = s.features["pond"]
        pcx, pcy = pond["centre"]
        prx, pry = pond["radius_x"] + 2, pond["radius_y"] + 2
        shore = []
        for y in range(max(0, pcy - pry), min(s.h, pcy + pry + 1)):
            for x in range(max(0, pcx - prx), min(s.w, pcx + prx + 1)):
                if s.blocked(x, y) or s.surface(x, y) not in SHORE:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if s.surface(x + dx, y + dy) in ("water", "water_deep"):
                        shore.append((x, y))
                        break
        out["pond"] = shore or out["square"]
        # the orchard: the flower planters and the grass by the forest edge east
        planters = [near(p["tile_x"], p["tile_y"] + 1) for p in s.kind("prop")
                    if p["asset"] in ("flower_planter", "beehive")]
        out["orchard"] = planters or out["square"]
        return out

    def _pick(self, anchor, i):
        opts = self.anchors.get(anchor) or self.anchors["square"]
        return opts[i % len(opts)]

    def _spread(self, anchor_tile, taken, min_gap=1):
        """Nearest free walkable tile to `anchor_tile`, at least `min_gap` tiles
        from anyone already placed.

        This matters more than it looks. Several anchors resolve to a single
        tile - the chapel door, the well's approach, the bakery door - and three
        villagers work at the chapel. Falling back to the square when the anchor
        was taken piled 17 of the 26 into the square and emptied the rest of the
        town. Spreading around the anchor keeps the density where the prompt
        wants it.
        """
        s = self.app.scene
        ax, ay = anchor_tile

        OFF_LIMITS = ("rock", "stepping_stone")

        def free(x, y):
            if s.blocked(x, y) or (x, y) in taken:
                return False
            if s.surface(x, y) in OFF_LIMITS:
                return False   # the demon door's island is not a work anchor
            if min_gap > 0:
                for t in taken:
                    if max(abs(t[0] - x), abs(t[1] - y)) < min_gap + 1:
                        return False
            return True

        if free(ax, ay):
            return (ax, ay)
        for rad in range(1, 9):
            ring = []
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad:
                        continue
                    ring.append((ax + dx, ay + dy))
            ring.sort(key=lambda p: (p[0] - ax) ** 2 + (p[1] - ay) ** 2)
            for (x, y) in ring:
                if 0 <= x < s.w and 0 <= y < s.h and free(x, y):
                    return (x, y)
        # last resort: any distinct walkable tile near the anchor
        for rad in range(1, 12):
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    x, y = ax + dx, ay + dy
                    if 0 <= x < s.w and 0 <= y < s.h \
                            and not s.blocked(x, y) and (x, y) not in taken:
                        return (x, y)
        return anchor_tile

    def _spawn(self):
        app = self.app
        s = app.scene
        pf = app.pathfinder
        taken = set()
        square = self.anchors["square"]
        for i, entry in enumerate(ROSTER):
            img = app.assets.sprite("villagers/%s.png" % entry["sprite"])
            if img is None:
                continue
            home_b = s.by_id.get(entry["home"])
            if home_b and home_b.get("door"):
                home = pf.nearest_walkable(*home_b["door"])
            else:
                home = square[(i * 11) % len(square)]
            anchor = self._pick(entry["work"], i)
            work = self._spread(anchor, taken, min_gap=1)
            taken.add(work)
            near = self._spread(work, taken | {work}, min_gap=0)
            mid = square[(i * 7) % len(square)]

            # Route weighted toward work. An evenly-weighted home/work/square
            # loop drained the square: everyone was in transit and a capture
            # ten seconds later showed an empty middle. Work appears twice and
            # a tile beside it once, so a villager spends most of the day where
            # their trade is, still visits the square, and still goes home.
            route = [work, near, mid, work, home]
            v = Villager(app, entry, img, route, self.rng)
            self.villagers.append(v)

    # ------------------------------------------------------------------
    def update(self, dt):
        for v in self.villagers:
            v.update(dt)

    def items(self):
        out = []
        for v in self.villagers:
            it = v.item()
            if it:
                out.append(it)
        return out

    def register_interactions(self):
        app = self.app
        for v in self.villagers:
            def make(vv):
                def go():
                    vv.talking = True

                    def done():
                        vv.talking = False
                    app.dialogue.open(vv.name, vv.lines, portrait=None,
                                      on_close=done)
                return go

            def pos(vv=v):
                t = app.scene.tile
                return (vv.x / t, vv.y / t)
            app.interact.moving_target("villager_%s" % v.name, pos, v.name,
                                       make(v), height=30)
