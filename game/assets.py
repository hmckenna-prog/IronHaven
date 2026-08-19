"""Sprite loading and caching.

The game loads from sliced_day/ - the daylight-graded, pre-resized sprites that
tools/daylight.py writes. It falls back to sliced/ so the game still runs before
Phase 1 has been generated, which is what makes the Phase 0 window possible.

No runtime scaling: everything is stored at the size it will be drawn (Ground
Rule 6, DECISIONS D10). Nearest-neighbour is pygame's default for plain blits
and nothing here enables smoothing.
"""
import os

import pygame

from . import config


class Assets(object):
    def __init__(self):
        self._cache = {}
        self._missing = set()
        self.day = os.path.isdir(config.SLICED_DAY) and bool(
            os.listdir(config.SLICED_DAY))

    def _resolve(self, rel):
        """Prefer the graded sprite, fall back to the raw slice."""
        for base in ((config.SLICED_DAY,) if self.day else ()) + (config.SLICED_RAW,):
            p = os.path.join(base, rel)
            if os.path.isfile(p):
                return p
        return None

    def sprite(self, rel, size=None):
        """Load `rel` (e.g. 'buildings/chapel.png'). `size` is the target pixel
        size; the graded sprites are already at their target size, so a resize
        only happens on the raw fallback path."""
        key = (rel, tuple(size) if size else None)
        if key in self._cache:
            return self._cache[key]
        path = self._resolve(rel)
        if path is None:
            if rel not in self._missing:
                self._missing.add(rel)
            self._cache[key] = None
            return None
        img = pygame.image.load(path).convert_alpha()
        if size and (img.get_width(), img.get_height()) != tuple(size):
            # nearest-neighbour only - pygame.transform.scale does not smooth
            img = pygame.transform.scale(img, (max(1, size[0]), max(1, size[1])))
        self._cache[key] = img
        return img

    def tile(self, name):
        """Load a generated ground tile from tiles/ (authored in Phase 1)."""
        key = ("tile:" + name, None)
        if key in self._cache:
            return self._cache[key]
        p = os.path.join(config.TILES_DIR, name)
        img = pygame.image.load(p).convert_alpha() if os.path.isfile(p) else None
        self._cache[key] = img
        return img

    def flip(self, img):
        if img is None:
            return None
        key = ("flip", id(img))
        if key not in self._cache:
            self._cache[key] = pygame.transform.flip(img, True, False)
        return self._cache[key]

    def missing(self):
        return sorted(self._missing)
