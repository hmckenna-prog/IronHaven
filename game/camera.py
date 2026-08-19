"""Camera that follows a target and clamps to the map bounds."""
from . import config


class Camera(object):
    def __init__(self, scene):
        self.scene = scene
        self.x = 0.0
        self.y = 0.0
        self.world_w, self.world_h = scene.pixel_bounds()

    def centre_on(self, px, py, snap=True):
        self.x = px - config.SCREEN_W / 2.0
        self.y = py - config.SCREEN_H / 2.0
        self._clamp()
        if snap:
            self.x = float(int(self.x))
            self.y = float(int(self.y))

    def follow(self, px, py, lerp=0.16):
        tx = px - config.SCREEN_W / 2.0
        ty = py - config.SCREEN_H / 2.0
        self.x += (tx - self.x) * lerp
        self.y += (ty - self.y) * lerp
        self._clamp()

    def _clamp(self):
        # If the map is smaller than the view, centre it rather than showing
        # off-map black.
        if self.world_w <= config.SCREEN_W:
            self.x = (self.world_w - config.SCREEN_W) / 2.0
        else:
            self.x = max(0.0, min(self.x, self.world_w - config.SCREEN_W))
        if self.world_h <= config.SCREEN_H:
            self.y = (self.world_h - config.SCREEN_H) / 2.0
        else:
            self.y = max(0.0, min(self.y, self.world_h - config.SCREEN_H))

    @property
    def ox(self):
        """Integer blit offset. Kept whole-pixel so nothing ever lands on a
        half pixel and shimmers."""
        return int(round(self.x))

    @property
    def oy(self):
        return int(round(self.y))

    def visible_tiles(self, pad=3):
        t = self.scene.tile
        x0 = max(0, self.ox // t - pad)
        y0 = max(0, self.oy // t - pad)
        x1 = min(self.scene.w - 1, (self.ox + config.SCREEN_W) // t + pad)
        y1 = min(self.scene.h - 1, (self.oy + config.SCREEN_H) // t + pad)
        return x0, y0, x1, y1
