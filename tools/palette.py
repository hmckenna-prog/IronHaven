"""The dusk -> bright midday colour transform, and palette snapping.

The pack is lit for dusk: across all 229 sliced sprites the median HSV value is
0.44 and the greens sit around #2E3329 to #5B876F. The town has to read as
midday sun, so this raises value, warms hue toward yellow, pushes saturation on
the greens and the thatch, and leaves the outline ink dark near #0E0D14.

The lift is deliberately not uniform. A flat multiply either washes the outlines
out or clips the highlights, so it is applied to the midtones, tapered under a
soft ceiling near the top, and outline pixels are excluded and snapped to the
target ink instead. Roofs and grass gain; the ink stays ink.
"""
import colorsys

INK = (0x0E, 0x0D, 0x14)

VALUE_LIFT = 1.16        # 16%, inside the prompt's 12-18% band
CEILING = 0.82           # above this the lift tapers so highlights do not clip
CEILING_SLOPE = 0.30
INK_V = 0.155            # at or below this a pixel is treated as outline ink
INK_S = 0.55             # ...unless it is strongly coloured, e.g. deep crimson
WARM_HUE_TARGET = 50.0 / 360.0   # yellow
WARM_PULL = 0.10
GREEN_LO, GREEN_HI = 70.0 / 360.0, 165.0 / 360.0
THATCH_LO, THATCH_HI = 25.0 / 360.0, 62.0 / 360.0
SAT_BOOST_TARGET = 1.20
SAT_BOOST_OTHER = 1.05
WARM_TINT = (6, 2, -7)   # final RGB nudge: a touch more red, a touch less blue


def _lift(v):
    v2 = v * VALUE_LIFT
    if v2 > CEILING:
        v2 = CEILING + (v2 - CEILING) * CEILING_SLOPE
    return min(1.0, v2)


def day(rgb):
    """Map one source colour to its bright-midday equivalent."""
    r, g, b = (c / 255.0 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)

    # outline ink: keep it dark and near-neutral, snap toward #0E0D14
    if v <= INK_V and s <= INK_S:
        t = 0.75
        return (int(round(rgb[0] * (1 - t) + INK[0] * t)),
                int(round(rgb[1] * (1 - t) + INK[1] * t)),
                int(round(rgb[2] * (1 - t) + INK[2] * t)))

    v = _lift(v)

    # warm the hue slightly toward yellow, on the short way round the wheel
    d = WARM_HUE_TARGET - h
    if d > 0.5:
        d -= 1.0
    elif d < -0.5:
        d += 1.0
    h = (h + d * WARM_PULL) % 1.0

    if GREEN_LO <= h <= GREEN_HI or THATCH_LO <= h <= THATCH_HI:
        s = min(1.0, s * SAT_BOOST_TARGET)
    else:
        s = min(1.0, s * SAT_BOOST_OTHER)

    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    out = []
    for c, t in zip((r, g, b), WARM_TINT):
        out.append(max(0, min(255, int(round(c * 255)) + t)))
    return tuple(out)


class Lut(object):
    """Memoised colour map. Pixel art has few unique colours per sprite, so an
    exact per-colour cache is a true lookup table with no interpolation - and
    interpolation is what would invent colours that are not in the palette."""

    def __init__(self):
        self._m = {}

    def __call__(self, rgb):
        v = self._m.get(rgb)
        if v is None:
            v = day(rgb)
            self._m[rgb] = v
        return v

    def size(self):
        return len(self._m)
