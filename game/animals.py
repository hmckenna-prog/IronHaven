"""The 40 animals, each with the behaviour placements.json gives it.

  bounded_random_walk   livestock; stays strictly inside its pen's rect
  roam_paths            dogs and cats; wander the paths and the square
  swim                  ducks and fish; stay in the pond
  perch                 birds; hold their roof ridge, with a hop
  flit                  butterflies; drift over the flower beds

Livestock are clamped to their pen rect every frame, not merely steered, so no
animal can ever be outside its pen - which is what Phase 7's check tests.
"""
import math
import random

from . import config

PEN_BEHAVIOURS = ("bounded_random_walk",)


class Animal(object):
    def __init__(self, app, p, rng):
        self.app = app
        self.scene = app.scene
        self.p = p
        self.id = p["id"]
        self.asset = p["asset"]
        self.behavior = p.get("behavior", "roam_paths")
        t = self.scene.tile
        sx, sy = p.get("spawn", [p["tile_x"], p["tile_y"]])
        self.x = (sx + 0.5) * t
        self.y = (sy + 0.7) * t
        self.home = (self.x, self.y)
        self.rng = rng
        self.facing = 1 if rng.random() < 0.5 else -1
        self.t = rng.uniform(0.0, 10.0)
        self.frames = [f for f in p.get("frames") or [p["path"]] if f]
        self.size = p.get("size")
        self.speed = {"bounded_random_walk": 0.22, "roam_paths": 0.55,
                      "swim": 0.30, "perch": 0.0, "flit": 0.75}.get(
                          self.behavior, 0.3)
        self.target = None
        self.pause = rng.uniform(0.0, 3.0)
        self.pen = None
        if p.get("pen") and p["pen"] != "pond":
            self.pen = self.scene.pens.get(p["pen"])
        self.pond = self.scene.features.get("pond")
        self.bob = 0.0

    # ------------------------------------------------------------------
    def _pick_target(self):
        t = self.scene.tile
        r = self.rng
        if self.pen:
            x0, y0, x1, y1 = self.pen
            # keep half a tile inside the fence line
            tx = r.uniform(x0 + 0.7, x1 + 0.3)
            ty = r.uniform(y0 + 0.7, y1 + 0.3)
            return (tx * t, ty * t)
        if self.behavior == "swim" and self.pond:
            cx, cy = self.pond["centre"]
            rx, ry = self.pond["radius_x"] - 1, self.pond["radius_y"] - 1
            # The pond is no longer a plain ellipse: the demon door's rock island
            # and its stepping stones stand in the middle of it. Reject targets
            # that are not actually water, or a duck paddles across the island.
            for _ in range(20):
                a = r.uniform(0, 6.2832)
                k = math.sqrt(r.random())
                gx = cx + math.cos(a) * rx * k
                gy = cy + math.sin(a) * ry * k
                if self.scene.surface(int(gx), int(gy)) in ("water", "water_deep"):
                    return ((gx + 0.5) * t, (gy + 0.5) * t)
            return self.home
        if self.behavior == "flit":
            hx, hy = self.home
            return (hx + r.uniform(-2.4, 2.4) * t, hy + r.uniform(-2.0, 2.0) * t)
        # roam_paths: pick a walkable path/road/cobble tile within a few tiles
        for _ in range(24):
            hx, hy = self.home
            tx = int(hx // t) + r.randint(-6, 6)
            ty = int(hy // t) + r.randint(-6, 6)
            if self.scene.blocked(tx, ty):
                continue
            if self.scene.surface(tx, ty) in ("road", "path", "cobble", "g1",
                                              "g2", "g3", "g4", "sand"):
                return ((tx + 0.5) * t, (ty + 0.7) * t)
        return self.home

    def update(self, dt):
        self.t += dt
        if self.behavior == "perch":
            self.bob = math.sin(self.t * 1.7) * 1.4
            return
        if self.pause > 0:
            self.pause -= dt
            return
        if self.target is None:
            self.target = self._pick_target()
        tx, ty = self.target
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 3.0:
            self.target = None
            self.pause = self.rng.uniform(0.8, 4.5)
            return
        nx = self.x + dx / d * self.speed
        ny = self.y + dy / d * self.speed
        t = self.scene.tile
        if self.behavior == "swim":
            # stay on water: the island and the stones are in the pond now
            if self.scene.surface(int(nx // t), int(ny // t)) in ("water",
                                                                 "water_deep"):
                self.x, self.y = nx, ny
            else:
                self.target = None
                self.pause = self.rng.uniform(0.3, 1.2)
        elif self.behavior == "flit":
            self.x, self.y = nx, ny
        else:
            # land animals respect the collision grid
            if not self.scene.blocked(int(nx // t), int(ny // t)):
                self.x, self.y = nx, ny
            else:
                self.target = None
                self.pause = self.rng.uniform(0.3, 1.2)
        if abs(dx) > 0.4:
            self.facing = 1 if dx > 0 else -1
        self._clamp()

    def _clamp(self):
        """Hard containment. Steering alone lets an animal drift a pixel outside
        its pen on a diagonal, and Phase 7's check is absolute: no livestock
        outside its pen."""
        t = self.scene.tile
        if self.pen:
            x0, y0, x1, y1 = self.pen
            self.x = max((x0 + 0.6) * t, min(self.x, (x1 + 0.4) * t))
            self.y = max((y0 + 0.6) * t, min(self.y, (y1 + 0.4) * t))
        elif self.behavior == "swim" and self.pond:
            cx, cy = self.pond["centre"]
            rx, ry = self.pond["radius_x"] - 0.6, self.pond["radius_y"] - 0.6
            ox, oy = (self.x / t - cx - 0.5) / rx, (self.y / t - cy - 0.5) / ry
            m = math.hypot(ox, oy)
            if m > 1.0:
                ox, oy = ox / m, oy / m
                self.x = (cx + 0.5 + ox * rx) * t
                self.y = (cy + 0.5 + oy * ry) * t

    # ------------------------------------------------------------------
    def tile(self):
        t = self.scene.tile
        return (int(self.x // t), int(self.y // t))

    def image(self):
        if len(self.frames) > 1:
            # 2-frame pairs the sheet supplies outright: sheep graze, hens peck,
            # dogs sit and stand
            i = int(self.t * 1.6) % len(self.frames)
        else:
            i = 0
        img = self.app.assets.sprite(self.frames[i], self.size)
        if img is not None and self.facing < 0:
            return self.app.assets.flip(img)
        return img

    def item(self):
        img = self.image()
        if img is None:
            return None
        bx, by = int(self.x), int(self.y + self.bob)
        return {"img": img, "x": bx - img.get_width() // 2,
                "y": by - img.get_height(), "baseline": by,
                "layer": "entity",
                "shadow": self.behavior not in ("swim", "perch", "flit"),
                "id": self.id}


class Menagerie(object):
    def __init__(self, app):
        self.app = app
        self.rng = random.Random(4471)
        self.animals = [Animal(app, p, self.rng) for p in app.scene.kind("fauna")]

    def update(self, dt):
        for a in self.animals:
            a.update(dt)

    def items(self):
        out = []
        for a in self.animals:
            it = a.item()
            if it:
                out.append(it)
        return out
