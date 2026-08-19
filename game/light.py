"""One global light for the whole town.

Sun upper-left, so every shadow falls down-right: a soft ellipse in warm grey at
about 35% opacity. Warm grey rather than blue-black matters - a blue shadow is
what makes a scene read as dusk, and this town has to read as midday.
"""
import pygame

from . import config

_cache = {}


def ground_shadow(w, h, alpha=None):
    """A soft elliptical shadow `w` x `h` pixels. Softness is done with three
    nested ellipses rather than a blur, so the result stays flat-shaded and in
    keeping with the pixel art."""
    a = config.SHADOW_ALPHA if alpha is None else alpha
    key = (w, h, a)
    if key in _cache:
        return _cache[key]
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    r, g, b = config.SHADOW_COLOUR
    for i, k in enumerate((1.0, 0.72, 0.45)):
        ia = int(a * (0.42 + 0.29 * i))
        rw, rh = int(w * k), int(h * k)
        rect = pygame.Rect((w - rw) // 2, (h - rh) // 2, max(1, rw), max(1, rh))
        pygame.draw.ellipse(surf, (r, g, b, ia), rect)
    _cache[key] = surf
    return surf


def sprite_shadow(sprite_w, sprite_h):
    """The shadow for a sprite of this size, offset down-right of its baseline.
    Returns (surface, dx, dy) relative to the sprite's bottom-centre."""
    w = max(6, int(sprite_w * 0.82))
    h = max(4, int(w * 0.34))
    surf = ground_shadow(w, h)
    return surf, -w // 2 + max(2, sprite_w // 10), -h // 2 + 2


def warm_glow(radius, colour=(255, 214, 140), peak=110):
    """A soft radial glow, for the wizard's crystal, lanterns and the forge."""
    key = ("glow", radius, colour, peak)
    if key in _cache:
        return _cache[key]
    d = radius * 2
    surf = pygame.Surface((d, d), pygame.SRCALPHA)
    steps = 7
    for i in range(steps, 0, -1):
        k = i / float(steps)
        a = int(peak * (1.0 - k) ** 1.7)
        rr = int(radius * k)
        if rr < 1 or a <= 0:
            continue
        pygame.draw.circle(surf, colour + (a,), (radius, radius), rr)
    _cache[key] = surf
    return surf
