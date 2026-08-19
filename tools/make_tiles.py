"""Author the ground tiles. The pack ships none - nine sheets of sprites and no
terrain - so every tile the town stands on is generated here with Pillow.

House style, matched to the sheets: dithered clusters, 3-4 value steps per
surface, no gradients, no anti-aliasing, every colour derived from
style/palette_day.json and the daylight legend in data/terrain.json.

Also generates the three 12-piece autotile sets the prompt asks for -
grass<->dirt, grass<->cobble, grass<->water - as RGBA overlays: 4 edges,
4 outer corners, 4 inner corners each. The renderer blits the lower-priority
surface over the higher-priority tile at every boundary, so a path edge is
grass encroaching on dirt rather than a straight cut, and a shoreline is land
feathering into water. game/autotile.py holds the bitmask resolver.

Usage:  python tools/make_tiles.py [--report]
"""
import json
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tiles")
T = 32

# Which surface bleeds over which. Lower number is "softer" and gets drawn on
# top of anything with a higher number, so grass creeps over a path and land
# feathers into water rather than either meeting in a straight line.
PRIORITY = {
    "g1": 0, "g2": 0, "g3": 0, "g4": 0, "forest": 0, "forest2": 0,
    "tilled": 1, "sand": 2, "rock": 2, "path": 3, "road": 4, "stair": 5,
    "cobble": 5, "bridge": 6, "water": 7,
    # A stepping stone shares deep water's priority so neither overlays the
    # other: the tile already contains its own water, and shallow water lapping
    # over its edge (priority 7, so it does overlay) is exactly what we want.
    "water_deep": 8, "stepping_stone": 8,
}

# The autotile sets the prompt names. (outer surface that bleeds in, inner tile)
AUTOTILE_PAIRS = [
    ("grass_dirt", "g1", ["path", "road", "tilled"], 0.55),
    ("grass_cobble", "g1", ["cobble", "stair"], 0.40),
    ("grass_water", "g1", ["water", "water_deep"], 0.80),
]

# Three variants of every piece. With one variant per piece every tile along a
# boundary shows the identical scallop and the edge reads as a repeating rhythm,
# which is its own kind of hard seam. The resolver picks a variant from the tile
# position so the boundary never repeats.
VARIANTS = 3

EDGES = ["n", "e", "s", "w"]
OUTER = ["ne", "se", "sw", "nw"]
INNER = ["i_ne", "i_se", "i_sw", "i_nw"]
PIECES = EDGES + OUTER + INNER


# --------------------------------------------------------------------------
# deterministic noise - no random module, so the town looks identical each run
# --------------------------------------------------------------------------
def h2(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / float(0xFFFFFFFF)


def value_noise(x, y, seed, cell):
    """Blocky value noise: one random value per `cell`-sized block, which is
    what gives the dithered *clusters* the style calls for instead of per-pixel
    static."""
    return h2(x // cell, y // cell, seed)


TAU = 2.0 * math.pi


def wave(i, cycles, phase=0.0):
    """A sine whose period divides the tile exactly, so the pattern is
    seamless when the tile repeats. Any other frequency leaves a visible
    discontinuity at the tile edge - which the phase check calls a hard seam."""
    return math.sin(TAU * cycles * i / float(T) + phase)


def clustered(x, y, seed, steps, cell=4, jitter=0.28):
    """Pick one of `steps` value steps for this pixel: a blocky base plus a
    little per-pixel jitter so cluster borders break up."""
    base = value_noise(x, y, seed, cell)
    base = base * 0.72 + value_noise(x, y, seed + 7, cell * 2) * 0.28
    base += (h2(x, y, seed + 99) - 0.5) * jitter
    i = int(base * steps)
    return max(0, min(steps - 1, i))


# --------------------------------------------------------------------------
def hex_rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb, k):
    """Multiply value by k, keeping it in gamut. Used to build the 3-4 step
    ramps; the steps are discrete so nothing reads as a gradient."""
    return tuple(max(0, min(255, int(round(c * k)))) for c in rgb)


def ramp(base, steps=4, lo=0.80, hi=1.13):
    out = []
    for i in range(steps):
        k = lo + (hi - lo) * (i / float(max(1, steps - 1)))
        out.append(shade(base, k))
    return out


# --------------------------------------------------------------------------
# per-surface tile painters
# --------------------------------------------------------------------------
def paint_grass(img, base, seed):
    r = ramp(base, 4, 0.88, 1.09)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[clustered(x, y, seed, 4, cell=3, jitter=0.42)]
    # blades: two-pixel vertical ticks in the lightest step, so the grass reads
    # as grass and not as noise
    for i in range(14):
        bx = int(h2(i, 0, seed + 31) * T) % T
        by = int(h2(i, 1, seed + 32) * T) % T
        px[bx, by] = r[3]
        px[bx, (by + 1) % T] = r[2]
    return img


def paint_dirt(img, base, seed, furrows=False):
    r = ramp(base, 4, 0.84, 1.10)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[clustered(x, y, seed, 4, cell=3, jitter=0.34)]
    if furrows:
        # tilled soil: horizontal furrow rows, 4px pitch
        for y in range(0, T, 4):
            for x in range(T):
                px[x, y] = r[0]
                if y + 1 < T:
                    px[x, y + 1] = r[3] if h2(x, y, seed + 5) > 0.4 else r[2]
    else:
        # pebbles
        for i in range(9):
            bx = int(h2(i, 2, seed + 41) * (T - 1))
            by = int(h2(i, 3, seed + 42) * (T - 1))
            px[bx, by] = r[3]
            if bx + 1 < T:
                px[bx + 1, by] = r[1]
    return img


def paint_cobble(img, base, seed):
    r = ramp(base, 4, 0.72, 1.14)
    px = img.load()
    mortar = shade(base, 0.60)
    for y in range(T):
        for x in range(T):
            px[x, y] = mortar
    # offset brick courses, 8x6 stones with a 1px mortar joint
    ch = 6
    for row, y0 in enumerate(range(0, T, ch)):
        off = (row % 2) * 4
        for x0 in range(-off, T, 8):
            tone = r[1 + int(h2(x0, y0, seed) * 3)]
            hi = shade(tone, 1.10)
            lo = shade(tone, 0.86)
            for y in range(y0, min(T, y0 + ch - 1)):
                for x in range(max(0, x0), min(T, x0 + 7)):
                    px[x, y] = tone
            # top-left lit, bottom-right shaded: sun is upper-left
            for x in range(max(0, x0), min(T, x0 + 7)):
                if y0 < T:
                    px[x, y0] = hi
            for y in range(y0, min(T, y0 + ch - 1)):
                if x0 + 6 < T and x0 + 6 >= 0:
                    px[x0 + 6, y] = lo
    return img


def paint_sand(img, base, seed):
    r = ramp(base, 4, 0.88, 1.08)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[clustered(x, y, seed, 4, cell=5, jitter=0.22)]
    # raked lines, the dojo yard reading
    for y in range(2, T, 6):
        for x in range(T):
            yy = y + (1 if wave(x, 2) > 0.3 else 0)
            if 0 <= yy < T:
                px[x, yy] = r[0]
    return img


def paint_water(img, base, seed, deep=False, phase=0):
    r = ramp(base, 4, 0.80, 1.18)
    px = img.load()
    for y in range(T):
        for x in range(T):
            # horizontal banding plus a travelling ripple: the shimmer frames
            # differ only by `phase`, so the water animates without the tile
            # boundaries popping
            w = wave(y, 2, wave(x, 3, phase * 1.6) * 1.1 + phase * 1.55)
            i = 1 + int((w + 1.0) * 1.4)
            i = max(0, min(3, i))
            if h2(x, y, seed + phase * 13) > 0.93:
                i = 3
            px[x, y] = r[i]
    if not deep:
        # sparkle highlights on the shallow water only
        for i in range(4):
            bx = int(h2(i, phase, seed + 61) * (T - 2))
            by = int(h2(i, phase + 1, seed + 62) * (T - 2))
            px[bx, by] = shade(base, 1.35)
    return img


def paint_bridge(img, base, seed, part="deck"):
    """The arched stone bridge over the stream. Three parts, because a top-down
    bridge is a deck with a parapet along each side: `rail_n`, `deck`,
    `rail_s`. The B tiles in terrain.json are a 6x3 span, so terrain.py picks
    the part from whether a tile has bridge above and below it.

    Stone, not planks - the prompt says arched stone bridge, and the wooden
    plank version read as a jetty.
    """
    stone = (0x9C, 0xA3, 0xAA)
    r = ramp(stone, 4, 0.66, 1.16)
    px = img.load()
    mortar = shade(stone, 0.52)

    # voussoir courses: stone blocks running across the span
    for y in range(T):
        for x in range(T):
            px[x, y] = mortar
    bh = 8
    for row, y0 in enumerate(range(0, T, bh)):
        off = (row % 2) * 5
        for x0 in range(-off, T, 10):
            tone = r[1 + int(h2(x0, y0, seed) * 3)]
            for y in range(y0, min(T, y0 + bh - 1)):
                for x in range(max(0, x0), min(T, x0 + 9)):
                    px[x, y] = tone
            for x in range(max(0, x0), min(T, x0 + 9)):
                px[x, y0] = shade(tone, 1.12)      # lit top, sun upper-left
            if 0 <= x0 + 8 < T:
                for y in range(y0, min(T, y0 + bh - 1)):
                    px[x0 + 8, y] = shade(tone, 0.84)

    if part in ("rail_n", "rail_s"):
        # a parapet wall along the outer edge, capped and casting a thin shadow
        cap = shade(stone, 1.20)
        body = shade(stone, 0.92)
        dark = shade(stone, 0.58)
        rows = range(0, 11) if part == "rail_n" else range(T - 11, T)
        for y in rows:
            for x in range(T):
                px[x, y] = body if (h2(x, y, seed + 9) > 0.35) else shade(body, 0.94)
        if part == "rail_n":
            for x in range(T):
                px[x, 0] = dark
                px[x, 1] = cap
                px[x, 2] = cap
                px[x, 10] = dark          # shadow the parapet throws onto the deck
        else:
            for x in range(T):
                px[x, T - 1] = dark
                px[x, T - 2] = cap
                px[x, T - 3] = cap
                px[x, T - 11] = dark
        # joints in the parapet
        for x in range(0, T, 9):
            for y in rows:
                px[x, y] = mortar
    return img


def paint_stair(img, base, seed):
    r = ramp(base, 4, 0.70, 1.16)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[2]
    for y in range(0, T, 8):
        for x in range(T):
            for yy in range(y, min(T, y + 7)):
                px[x, yy] = r[1 + int(h2(x // 4, y, seed) * 2)]
            px[x, y] = r[3]          # lit nosing
            if y + 6 < T:
                px[x, y + 6] = r[0]  # shadowed riser
    return img


def paint_rock(img, base, seed):
    """The island the demon door stands on: wet mossy rock. Bigger, flatter
    clusters than grass, a few darker cracks, and green moss caught in them -
    the door itself is mossy stone, so the rock it stands on should match."""
    r = ramp(base, 4, 0.70, 1.14)
    moss = (0x4C, 0x7A, 0x3E)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[clustered(x, y, seed, 4, cell=6, jitter=0.26)]
    # cracks: short dark runs, following the cluster grain
    for i in range(5):
        cx = int(h2(i, 0, seed + 21) * T)
        cy = int(h2(i, 1, seed + 22) * T)
        for k in range(int(3 + h2(i, 2, seed + 23) * 5)):
            xx = (cx + k) % T
            yy = (cy + (1 if h2(i, k, seed + 24) > 0.6 else 0)) % T
            px[xx, yy] = r[0]
    # moss in the low ground
    for y in range(T):
        for x in range(T):
            if h2(x, y, seed + 31) > 0.90 and clustered(x, y, seed, 4, cell=6) == 0:
                px[x, y] = moss
    return img


def paint_stepping_stone(img, base, seed, deep=True, phase=0):
    """A stone standing in the water. The tile is the water it displaces plus a
    rounded stone disc, so it drops straight into the pond with no transition
    piece needed - which is why it shares deep water's autotile priority."""
    water_base = (0x2F, 0x6F, 0xA8) if deep else (0x4A, 0x9B, 0xD4)
    paint_water(img, water_base, seed=seed + 5, deep=deep, phase=phase)
    px = img.load()
    r = ramp(base, 4, 0.66, 1.16)
    cx, cy = T / 2.0, T / 2.0 + 1.0
    rx, ry = T * 0.40, T * 0.31
    for y in range(T):
        for x in range(T):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = dx * dx + dy * dy
            # wobble the outline so the stone is not a clean ellipse
            edge = 1.0 + (h2(x // 2, y // 2, seed + 41) - 0.5) * 0.22
            if d > edge:
                continue
            # lit from the upper left, darker toward the waterline
            v = 2 - int((dx * 0.6 + dy * 0.9) * 1.6)
            if d > edge * 0.82:
                v = 0                       # wet rim at the waterline
            px[x, y] = r[max(0, min(3, v))]
    # a highlight on the dry crown, and a couple of specks of moss
    for i in range(5):
        hx = int(cx + (h2(i, 0, seed + 51) - 0.5) * rx * 0.9)
        hy = int(cy - ry * 0.35 + (h2(i, 1, seed + 52) - 0.5) * ry * 0.5)
        if 0 <= hx < T and 0 <= hy < T:
            px[hx, hy] = r[3]
    return img


def paint_forest(img, base, seed, dark=False):
    """The F tiles are canopy. This is the *ground* under it - a dark leafy
    floor - because Phase 2 draws the actual tree sprites on top."""
    r = ramp(base, 4, 0.72 if dark else 0.86, 1.06 if dark else 1.20)
    px = img.load()
    for y in range(T):
        for x in range(T):
            px[x, y] = r[clustered(x, y, seed, 4, cell=6, jitter=0.30)]
    return img


# --------------------------------------------------------------------------
def surfaces(legend):
    """(filename, painter, base colour, kwargs) for every tile to generate."""
    C = dict((k, hex_rgb(v["color"])) for k, v in legend.items())
    out = []
    # grass x4, the weights the prompt gives are applied by the renderer when it
    # picks a variant; here they are just four distinct looks
    for i, key in enumerate(("g1", "g2", "g3", "g4")):
        out.append(("grass_%d.png" % (i + 1), paint_grass, C[key], {"seed": 101 + i * 7}))
    out.append(("dirt_1.png", paint_dirt, C["path"], {"seed": 211}))
    out.append(("dirt_2.png", paint_dirt, C["road"], {"seed": 223}))
    out.append(("road_1.png", paint_dirt, C["road"], {"seed": 231}))
    out.append(("road_2.png", paint_dirt, C["road"], {"seed": 239}))
    out.append(("path_1.png", paint_dirt, C["path"], {"seed": 241}))
    out.append(("path_2.png", paint_dirt, C["path"], {"seed": 251}))
    out.append(("cobble_1.png", paint_cobble, C["cobble"], {"seed": 311}))
    out.append(("cobble_2.png", paint_cobble, C["cobble"], {"seed": 317}))
    out.append(("tilled_1.png", paint_dirt, C["tilled"], {"seed": 401, "furrows": True}))
    out.append(("sand_1.png", paint_sand, C["sand"], {"seed": 501}))
    out.append(("stair_1.png", paint_stair, C["stair"], {"seed": 601}))
    out.append(("bridge_deck.png", paint_bridge, C["bridge"], {"seed": 701}))
    out.append(("bridge_rail_n.png", paint_bridge, C["bridge"],
                {"seed": 703, "part": "rail_n"}))
    out.append(("bridge_rail_s.png", paint_bridge, C["bridge"],
                {"seed": 705, "part": "rail_s"}))
    out.append(("rock_1.png", paint_rock, C["rock"], {"seed": 721}))
    out.append(("rock_2.png", paint_rock, C["rock"], {"seed": 727}))
    # two stepping-stone variants, and a shallow-water version for the one stone
    # that stands in shallow water rather than deep
    for f in range(4):
        out.append(("stepping_stone_1_f%d.png" % f, paint_stepping_stone,
                    C["stepping_stone"], {"seed": 731, "phase": f}))
        out.append(("stepping_stone_2_f%d.png" % f, paint_stepping_stone,
                    C["stepping_stone"], {"seed": 737, "phase": f}))
        out.append(("stepping_stone_shallow_f%d.png" % f, paint_stepping_stone,
                    C["stepping_stone"],
                    {"seed": 743, "deep": False, "phase": f}))
    out.append(("forest_1.png", paint_forest, C["forest"], {"seed": 801}))
    out.append(("forest2_1.png", paint_forest, C["forest2"], {"seed": 811, "dark": True}))
    for f in range(4):
        out.append(("water_1_f%d.png" % f, paint_water, C["water"],
                    {"seed": 901, "phase": f}))
        out.append(("water_2_f%d.png" % f, paint_water, C["water"],
                    {"seed": 907, "phase": f}))
        out.append(("water_deep_f%d.png" % f, paint_water, C["water_deep"],
                    {"seed": 911, "deep": True, "phase": f}))
    return out


# --------------------------------------------------------------------------
# autotile overlays
# --------------------------------------------------------------------------
def edge_depth(u, seed, rough, base=9.0):
    """Depth in pixels that the outer surface bleeds in, at position u along the
    edge. Wobbly on purpose - a constant depth is a straight seam, which is the
    one thing the phase check forbids."""
    w = (wave(u, 1, seed * 0.7) * 0.5
         + wave(u, 2, seed * 1.9) * 0.3
         + wave(u, 4, seed * 0.3) * 0.2)
    return base + w * base * rough


def dither_keep(x, y, t, seed):
    """Probabilistic keep with a stable per-pixel threshold, so the boundary
    breaks into clusters rather than a clean line. t is 1 well inside the
    bleed, 0 well outside."""
    if t >= 1.0:
        return True
    if t <= 0.0:
        return False
    return h2(x, y, seed + 1301) < t


def make_overlay(piece, tile, seed, rough):
    """One 12-piece member: `tile` is the outer surface's texture, masked to the
    shape of the piece with a dithered boundary."""
    ov = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    src = tile.convert("RGB").load()
    dst = ov.load()
    soft = 3.0     # pixels of dithered fade at the boundary

    for y in range(T):
        for x in range(T):
            if piece in EDGES:
                if piece == "n":
                    u, d = x, y
                elif piece == "s":
                    u, d = x, T - 1 - y
                elif piece == "w":
                    u, d = y, x
                else:
                    u, d = y, T - 1 - x
                depth = edge_depth(u, seed, rough)
                t = (depth - d) / soft
            elif piece in OUTER:
                cx, cy = {"ne": (T, 0), "se": (T, T), "sw": (0, T), "nw": (0, 0)}[piece]
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                dist = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                rad = edge_depth(ang * 9.0, seed + 3, rough, base=10.0)
                t = (rad - dist) / soft
            else:
                # inner corner: both cardinals are the outer surface, so the
                # corner is mostly covered and only the far diagonal survives
                cx, cy = {"i_ne": (0, T), "i_se": (0, 0),
                          "i_sw": (T, 0), "i_nw": (T, T)}[piece]
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                dist = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                rad = edge_depth(ang * 9.0, seed + 5, rough, base=T - 9.0)
                t = (dist - rad) / soft
            if dither_keep(x, y, t, seed):
                dst[x, y] = src[x, y] + (255,)
    return ov


def main():
    report = "--report" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    legend = json.load(open(os.path.join(ROOT, "data", "terrain.json")))["legend"]

    made = {}
    for name, painter, base, kw in surfaces(legend):
        img = Image.new("RGB", (T, T), base)
        painter(img, base, **kw)
        img.convert("RGBA").save(os.path.join(OUT, name))
        made[name] = img
        if report:
            print("  tile %s" % name)

    # autotile sets: the outer surface's own texture, masked per piece
    n_ov = 0
    for set_name, inner, outers, rough in AUTOTILE_PAIRS:
        for outer in outers:
            src_name = {"path": "path_1.png", "road": "road_1.png",
                        "tilled": "tilled_1.png", "cobble": "cobble_1.png",
                        "stair": "stair_1.png", "water": "water_1_f0.png",
                        "water_deep": "water_deep_f0.png"}[outer]
            tile = made[src_name]
            for i, piece in enumerate(PIECES):
                for v in range(VARIANTS):
                    ov = make_overlay(piece, tile,
                                      seed=(hash(outer) % 997) + i * 17 + v * 211,
                                      rough=rough)
                    ov.save(os.path.join(OUT, "at_%s_%s_v%d.png" % (outer, piece, v)))
                    n_ov += 1

    # sand and bridge also need to bleed over anything harder than them
    for outer, src_name, rough in (("sand", "sand_1.png", 0.50),
                                   ("bridge", "bridge_deck.png", 0.15),
                                   ("rock", "rock_1.png", 0.62)):
        tile = made[src_name]
        for i, piece in enumerate(PIECES):
            for v in range(VARIANTS):
                ov = make_overlay(piece, tile, seed=700 + i * 13 + v * 307,
                                  rough=rough)
                ov.save(os.path.join(OUT, "at_%s_%s_v%d.png" % (outer, piece, v)))
                n_ov += 1

    # grass overlays, for grass creeping over every harder surface
    for gi in range(1, 5):
        tile = made["grass_%d.png" % gi]
        for i, piece in enumerate(PIECES):
            for v in range(VARIANTS):
                ov = make_overlay(piece, tile, seed=400 + gi * 31 + i * 19 + v * 401,
                                  rough=0.62)
                ov.save(os.path.join(OUT, "at_grass%d_%s_v%d.png" % (gi, piece, v)))
                n_ov += 1

    meta = {
        "tile": T, "pieces": PIECES, "variants": VARIANTS,
        "priority": PRIORITY,
        "sets": [{"name": n, "inner": i, "outer": o, "roughness": r}
                 for n, i, o, r in AUTOTILE_PAIRS],
        "note": ("Overlays are drawn by the lower-priority surface on top of the "
                 "higher-priority tile, so a boundary is grass encroaching on a "
                 "path rather than a straight cut. Resolver: game/autotile.py."),
        "water_frames": 4,
    }
    with open(os.path.join(OUT, "tiles.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("made %d ground tiles + %d autotile overlays -> tiles/"
          % (len(made), n_ov))
    return 0


if __name__ == "__main__":
    sys.exit(main())
