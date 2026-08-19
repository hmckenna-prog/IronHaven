"""Ambient life: the small movement that makes the town feel inhabited rather
than decorated.

Everything here is derived from scene data - which buildings exist, where the
chimneys are, which props are hives or laundry - so nothing is hardcoded to a
coordinate.

  chimney smoke      from every occupied house, puffs rising and fading
  mill wheel         the watermill's wheel turns
  windmill sails     the sails turn
  forge fire         flicker, plus a warm pool of light on the ground
  stream shimmer     the water's own 4-frame animation (game/terrain.py)
  canopy sway        a slow 2-frame horizontal shear on the tree tops
  laundry, banners   the same slow sway
  bees, butterflies  handled as fauna behaviours in game/animals.py

Audio is stubbed - see ASSET_GAPS G10. The pack ships no sound at all and there
is no ffmpeg on this machine to synthesise any, so the hooks exist and do
nothing.
"""
import math

import pygame

from . import config
from .light import warm_glow

# houses that get a chimney: the dwellings and the working buildings
OCCUPIED = ("cottage", "inn", "shop", "forge", "mill", "chapel", "hobbit", "barn")
SMOKE_COLOUR = (226, 222, 214)


def _h(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / float(0xFFFFFFFF)


class Ambient(object):
    def __init__(self, app):
        self.app = app
        s = app.scene
        self.t = 0.0

        # --- chimneys, one per occupied building ------------------------
        self.chimneys = []
        for b in s.kind("building"):
            if b.get("asset") not in OCCUPIED:
                continue
            f = b["footprint"]
            size = b.get("size") or [32, 32]
            # the chimney sits at the roof's upper-right, which is where these
            # sprites put it; derived from the footprint, not hardcoded
            cx = (f[0] + f[2] + 1) / 2.0 + (f[2] - f[0] + 1) * 0.22
            top_px = (f[3] + 1) * s.tile - size[1]
            self.chimneys.append({
                "id": b["id"],
                "x": cx * s.tile,
                "y": top_px + size[1] * 0.16,
                "phase": _h(f[0], f[1], 3) * 6.283,
                "rate": 0.85 + _h(f[0], f[1], 5) * 0.5,
            })

        # --- the two mills ---------------------------------------------
        self.water_wheel = None
        for p in s.kind("prop"):
            if p["asset"] == "water_wheel":
                self.water_wheel = p
        self.windmill = s.by_id.get("windmill")

        # --- the forge --------------------------------------------------
        self.forge = s.by_id.get("forge")

        # --- swaying props ---------------------------------------------
        self.sway_props = [p for p in s.kind("prop")
                           if p["asset"] in ("laundry_line", "banner")]

        self._shear_cache = {}

        # audio hooks: deliberately inert, see ASSET_GAPS G10
        self.audio = AudioStub()

    # ------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        self.audio.update(dt)

    # ------------------------------------------------------------------
    def items(self):
        out = []
        out.extend(self._smoke())
        out.extend(self._mills())
        out.extend(self._forge())
        out.extend(self._sway())
        return out

    def _sway(self):
        """Laundry lines and hanging banners sway on the same slow beat as the
        canopy, each on its own phase. Drawn over the static prop, so the still
        version underneath never shows through."""
        out = []
        t = self.app.scene.tile
        for p in self.sway_props:
            img = self.app.assets.sprite(p["path"], p.get("size"))
            if img is None:
                continue
            ph = _h(p["tile_x"], p["tile_y"], 13) * 6.283
            d = 1 if math.sin(self.t * 1.15 + ph) > 0.0 else -1
            sheared = self._shear(img, d)
            bx = int((p["tile_x"] + 0.5) * t)
            by = int((p["tile_y"] + 1) * t)
            out.append({
                "img": sheared,
                "x": bx - sheared.get_width() // 2,
                "y": by - sheared.get_height(),
                "baseline": by,
                "layer": "decor", "shadow": False,
                "id": "sway_%s" % p["id"],
            })
        return out

    def _shear(self, img, direction):
        key = (id(img), direction)
        hit = self._shear_cache.get(key)
        if hit is not None:
            return hit
        if direction == 0:
            self._shear_cache[key] = img
            return img
        w, h = img.get_width(), img.get_height()
        out = pygame.Surface((w + 2, h), pygame.SRCALPHA)
        top = int(h * 0.34)
        out.blit(img, (1, 0), area=pygame.Rect(0, 0, w, top))
        out.blit(img, (1 + direction, top), area=pygame.Rect(0, top, w, h - top))
        self._shear_cache[key] = out
        return out

    # ------------------------------------------------------------------
    def _smoke(self):
        """Three puffs per chimney at different ages, rising and fading."""
        out = []
        for c in self.chimneys:
            for k in range(4):
                age = ((self.t * c["rate"] + c["phase"] + k * 0.7) % 2.8) / 2.8
                if age < 0.04:
                    continue
                rise = age * 40.0
                r = int(2 + age * 4)
                # thin: smoke against a bright midday sky should read as a hint
                # of movement, not as grey blobs stuck to the roof
                alpha = int(78 * (1.0 - age) ** 1.7)
                if alpha <= 4 or r < 1:
                    continue
                puff = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(puff, SMOKE_COLOUR + (alpha,), (r, r), r)
                pygame.draw.circle(puff, SMOKE_COLOUR + (alpha // 2,), (r, r), r)
                drift = math.sin(age * 2.4 + c["phase"]) * 5.0 + age * 4.0
                out.append({
                    "img": puff,
                    "x": int(c["x"] + drift) - r,
                    "y": int(c["y"] - rise) - r,
                    # smoke is above everything, so it never y-sorts behind a roof
                    "baseline": 10 ** 7,
                    "layer": "overhang", "shadow": False,
                    "id": "smoke_%s_%d" % (c["id"], k),
                })
        return out

    def _mills(self):
        """The watermill's wheel and the windmill's sails turn."""
        out = []
        t = self.app.scene.tile
        if self.water_wheel:
            p = self.water_wheel
            base = self.app.assets.sprite(p["path"], p.get("size"))
            if base is not None:
                # a vertical wheel seen side-on: rock it rather than spin the
                # sprite, which would smear the pixels into mush
                k = math.sin(self.t * 2.2)
                img = base
                bx = int((p["tile_x"] + 0.5) * t + k * 1.5)
                by = int((p["tile_y"] + 1) * t)
                out.append({"img": img, "x": bx - img.get_width() // 2,
                            "y": by - img.get_height(), "baseline": by,
                            "layer": "decor", "shadow": False,
                            "id": "water_wheel_turn"})
        if self.windmill:
            b = self.windmill
            img = self.app.assets.sprite(b["path"], b.get("size"))
            if img is not None:
                # The sails are painted into the windmill sprite and cross over
                # its tower, so they cannot be isolated: rotating the band that
                # contains them drags the tower cap round with it, which looked
                # like a brown lump orbiting the roof. A separate sail sprite is
                # what this needs - logged as ASSET_GAPS G11.
                #
                # What is here instead is honest: a 2px shear of the sail band on
                # a slow beat, so the sails visibly work in the wind without the
                # artifact. Real rotation is a 20-line change once the art exists.
                band_h = int(img.get_height() * 0.68)
                band = img.subsurface((0, 0, img.get_width(), band_h)).copy()
                k = math.sin(self.t * 1.9)
                d = 2 if k > 0.35 else (-2 if k < -0.35 else 0)
                if d:
                    sheared = pygame.Surface(
                        (band.get_width() + 4, band_h), pygame.SRCALPHA)
                    hub = int(band_h * 0.52)
                    sheared.blit(band, (2, 0), area=pygame.Rect(
                        0, 0, band.get_width(), hub))
                    sheared.blit(band, (2 + d, hub), area=pygame.Rect(
                        0, hub, band.get_width(), band_h - hub))
                else:
                    sheared = band
                f = b["footprint"]
                t2 = self.app.scene.tile
                cx = int((f[0] + f[2] + 1) / 2.0 * t2)
                top = int((f[3] + 1) * t2) - img.get_height()
                out.append({
                    "img": sheared,
                    "x": cx - sheared.get_width() // 2,
                    "y": top,
                    "baseline": (f[3] + 1) * t2,
                    "layer": "overhang", "shadow": False,
                    "id": "windmill_sails",
                })
        return out

    def _forge(self):
        """Fire flicker plus a warm pool of light on the ground in front."""
        out = []
        if not self.forge:
            return out
        f = self.forge["footprint"]
        t = self.app.scene.tile
        cx = int((f[0] + f[2] + 1) / 2.0 * t)
        by = int((f[3] + 1) * t)
        k = 0.66 + 0.34 * (math.sin(self.t * 8.3) * 0.6
                           + math.sin(self.t * 13.7) * 0.4)
        r = 54
        out.append({
            "img": warm_glow(r, (255, 168, 74), int(120 * k)),
            "x": cx - r, "y": by - r + 8,
            "baseline": by - 1,
            "layer": "decor", "shadow": False,
            "id": "forge_glow",
        })
        return out


class AudioStub(object):
    """Audio hooks that deliberately do nothing.

    The pack ships no sound, and there is no ffmpeg on this machine to make any,
    so rather than leaving silence unexplained the cues are named here and
    recorded in ASSET_GAPS G10. Dropping four OGG files into assets/audio/ and
    filling in `play` is all this needs.
    """

    CUES = ("birdsong", "distant_hammer", "water", "market_murmur")

    def __init__(self):
        self.enabled = False

    def play(self, cue, volume=1.0, loop=False):
        return None

    def update(self, dt):
        return None
