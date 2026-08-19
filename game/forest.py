"""The forest canopy.

The F tiles in terrain.json are the canopy; the tree sprites that stand on them
are authored by tools/make_trees.py because the pack has none. Choice of
species, scale and shape is a deterministic hash of the tile position, so the
forest is identical every run, and each tile's choice is forced to differ from
its west and north neighbours - the prompt's "never two identical trees
adjacent".

Scale grows with depth into the canopy, which is what makes the supplied
five-tile frame read as thinning inward.
"""
import json
import math
import os

import pygame

from . import config

SPECIES = ["oak", "pine", "birch"]
DENSITY = 0.80      # fraction of F tiles that carry a trunk


def _h(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / float(0xFFFFFFFF)


class Forest(object):
    def __init__(self, scene, assets):
        self.scene = scene
        self.assets = assets
        p = os.path.join(config.TILES_DIR, "trees.json")
        self.have = os.path.isfile(p)
        self.trees = json.load(open(p))["trees"] if self.have else []
        self._choice = {}
        self._sway = {}
        self._built = None

    def depth(self, x, y):
        """How many rings of canopy surround this tile, capped at 3. Cheap
        proxy for distance to the forest edge."""
        d = 0
        for r in (1, 2, 3):
            ring_all_forest = True
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    if not self.scene.is_forest(x + dx, y + dy):
                        ring_all_forest = False
                        break
                if not ring_all_forest:
                    break
            if ring_all_forest:
                d = r
            else:
                break
        return d

    def choice(self, x, y):
        """(species, scale, variant) for this tile, or None for a gap."""
        key = (x, y)
        if key in self._choice:
            return self._choice[key]
        if not self.scene.is_forest(x, y) or _h(x, y, 11) > DENSITY:
            self._choice[key] = None
            return None
        d = self.depth(x, y)
        sp = SPECIES[int(_h(x, y, 23) * 3) % 3]
        # deeper in the canopy the trees are bigger, so the frame thins outward
        scale = min(2, int(_h(x, y, 29) * 2) + (1 if d >= 2 else 0))
        var = int(_h(x, y, 31) * 2) % 2
        pick = (sp, scale, var)
        # never identical to the neighbour already decided to the west or north
        for nb in ((x - 1, y), (x, y - 1)):
            if self._choice.get(nb) == pick:
                var = 1 - var
                pick = (sp, scale, var)
                if self._choice.get(nb) == pick:
                    sp = SPECIES[(SPECIES.index(sp) + 1) % 3]
                    pick = (sp, scale, var)
        self._choice[key] = pick
        return pick

    def sway_frame(self, img, direction):
        """A 1px shear of the canopy's upper half - the 2-frame sway. Cached, so
        each sprite is only sheared twice for the whole run."""
        key = (id(img), direction)
        hit = self._sway.get(key)
        if hit is not None:
            return hit
        if direction == 0:
            self._sway[key] = img
            return img
        w, h = img.get_width(), img.get_height()
        out = pygame.Surface((w + 2, h), pygame.SRCALPHA)
        crown = int(h * 0.62)
        # the trunk stays put; the crown leans a pixel
        out.blit(img, (1, crown), area=pygame.Rect(0, crown, w, h - crown))
        out.blit(img, (1 + direction, 0), area=pygame.Rect(0, 0, w, crown))
        self._sway[key] = out
        return out

    def build(self):
        """Precompute every tree once: position, baseline and sprite."""
        if self._built is not None:
            return self._built
        out = []
        t = self.scene.tile
        for y in range(self.scene.h):
            for x in range(self.scene.w):
                pick = self.choice(x, y)
                if not pick:
                    continue
                sp, scale, var = pick
                img = self.assets.tile("tree_%s_s%d_v%d.png" % (sp, scale, var))
                if img is None:
                    continue
                jx = int((_h(x, y, 41) - 0.5) * 9)
                jy = int((_h(x, y, 43) - 0.5) * 7)
                bx = x * t + t // 2 + jx
                by = y * t + t + jy
                out.append({
                    "img": img,
                    "x": bx - img.get_width() // 2,
                    "y": by - img.get_height(),
                    "baseline": by,
                    "layer": "building",
                    "shadow": True,
                    "phase": _h(x, y, 47) * 6.283,
                    "id": "tree_%d_%d" % (x, y),
                })
        self._built = out
        return out

    def provider(self, app):
        """Yield the visible trees with their sway frame. Culled here rather than
        in the renderer, because there are ~600 of them and building an item dict
        per tree per frame for the whole map is wasted work."""
        trees = self.build()

        def gen():
            cam = app.camera
            ox, oy = cam.ox, cam.oy
            x0, x1 = ox - 110, ox + config.SCREEN_W + 110
            y0, y1 = oy - 190, oy + config.SCREEN_H + 110
            out = []
            for tr in trees:
                if tr["x"] > x1 or tr["y"] > y1:
                    continue
                if tr["x"] + tr["img"].get_width() < x0:
                    continue
                if tr["y"] + tr["img"].get_height() < y0:
                    continue
                # slow 2-frame sway: about one lean every two seconds, each tree
                # on its own phase so the canopy is not a marching band
                d = 1 if math.sin(app.time * 1.15 + tr["phase"]) > 0.0 else -1
                img = self.sway_frame(tr["img"], d)
                out.append({
                    "img": img,
                    "x": tr["x"] - 1,
                    "y": tr["y"],
                    "baseline": tr["baseline"],
                    "layer": "building",
                    "shadow": True,
                    "shadow_w": max(10, int(tr["img"].get_width() * 0.6)),
                    "id": tr["id"],
                })
            return out
        return gen

    def items(self):
        """Yield render items for every tree, for the y-sorted draw list."""
        if not self.have:
            return
        t = self.scene.tile
        for y in range(self.scene.h):
            for x in range(self.scene.w):
                pick = self.choice(x, y)
                if not pick:
                    continue
                sp, scale, var = pick
                name = "tree_%s_s%d_v%d.png" % (sp, scale, var)
                img = self.assets.tile(name)
                if img is None:
                    continue
                jx = int((_h(x, y, 41) - 0.5) * 9)
                jy = int((_h(x, y, 43) - 0.5) * 7)
                # baseline sits at the bottom of the tile, sprite centred on it
                bx = x * t + t // 2 + jx
                by = y * t + t + jy
                yield {
                    "img": img,
                    "x": bx - img.get_width() // 2,
                    "y": by - img.get_height(),
                    "baseline": by,
                    "layer": "building",
                    "shadow": True,
                    "sway": ((x * 7 + y * 13) % 8) / 8.0,
                    "id": "tree_%d_%d" % (x, y),
                }
