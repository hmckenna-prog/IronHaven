"""Shared movement and animation for anything that walks around the town.

Positions are pixels, not tiles, so movement is smooth; collision is tested
against the tile grid using a small feet box rather than the whole sprite, so a
character's head can overlap a wall it is standing in front of without being
blocked by it.
"""
import math

from . import config

DIRS = ("down", "up", "left", "right")


class Walker(object):
    # feet box, in pixels, centred on the entity's position
    FEET_W = 12
    FEET_H = 8

    def __init__(self, scene, px, py, speed=1.0):
        self.scene = scene
        self.x = float(px)
        self.y = float(py)
        self.speed = speed
        self.facing = "down"
        self.moving = False
        self.anim = 0.0
        self.vx = 0.0
        self.vy = 0.0

    # ------------------------------------------------------------------
    @property
    def tile_x(self):
        return int(self.x // self.scene.tile)

    @property
    def tile_y(self):
        return int(self.y // self.scene.tile)

    def feet_clear(self, px, py):
        """True if the feet box at (px, py) is entirely on walkable tiles."""
        t = self.scene.tile
        hw, hh = self.FEET_W / 2.0, self.FEET_H / 2.0
        for cx in (px - hw, px + hw - 1):
            for cy in (py - hh, py + hh - 1):
                if self.scene.blocked(int(cx // t), int(cy // t)):
                    return False
        return True

    def try_move(self, dx, dy):
        """Move by (dx, dy) with axis separation, so sliding along a wall works
        instead of stopping dead at the first contact."""
        moved = False
        if dx:
            nx = self.x + dx
            if self.feet_clear(nx, self.y):
                self.x = nx
                moved = True
        if dy:
            ny = self.y + dy
            if self.feet_clear(self.x, ny):
                self.y = ny
                moved = True
        return moved

    def face_from(self, dx, dy):
        if dx == 0 and dy == 0:
            return
        if abs(dx) >= abs(dy):
            self.facing = "right" if dx > 0 else "left"
        else:
            self.facing = "down" if dy > 0 else "up"

    def advance_anim(self, dt, rate=9.0):
        if self.moving:
            self.anim += dt * rate
        else:
            # settle onto the neutral frame rather than freezing mid-stride
            self.anim = 0.0


class SpriteSet(object):
    """The frames one character walks on.

    The player, the wizard and the four masters have real authored frames. The
    26 villagers have a single front idle each, so their motion is synthesised -
    see game/villagers.py and ASSET_GAPS G02.
    """

    def __init__(self, assets, sheet, size=None,
                 idle=("idle_front_0",), walk=(), back=(), portraits=()):
        self.assets = assets
        self.sheet = sheet
        self.size = size
        self.idle = list(idle)
        self.walk = list(walk)
        self.back = list(back)
        self.portraits = list(portraits)

    def _get(self, name, flip=False):
        img = self.assets.sprite("%s/%s.png" % (self.sheet, name), self.size)
        if img is None:
            return None
        return self.assets.flip(img) if flip else img

    def frame(self, facing, moving, anim, idle_phase=0.0):
        if moving and self.walk:
            i = int(anim) % len(self.walk)
            if facing == "left":
                return self._get(self.walk[i], flip=True)
            if facing == "right":
                return self._get(self.walk[i])
            if facing == "up" and self.back:
                return self._get(self.back[i % len(self.back)])
            # walking toward the camera: the side walk reads better than a
            # static front idle, so alternate the mirror to suggest a stride
            return self._get(self.walk[i], flip=(i % 2 == 1))
        if facing == "up" and self.back:
            return self._get(self.back[0])
        if not self.idle:
            return None
        i = int(idle_phase) % len(self.idle)
        return self._get(self.idle[i])

    def portrait(self, which=0):
        if not self.portraits:
            return None
        return self._get(self.portraits[min(which, len(self.portraits) - 1)])
