"""Grade every sliced sprite from dusk to bright midday, and resize it to the
size it will actually be drawn at.

Two jobs in one pass, because the order matters:

1. Apply the colour LUT from tools/palette.py at full resolution, preserving
   alpha and leaving outline pixels dark.
2. Resize to the target size from tools/scaling.py with a box filter, then snap
   every pixel back to that sprite's own graded palette and binarise the alpha.

Step 2 is the part worth explaining. The sheets are drawn far larger than 32px
per tile - the player is 224px tall for a character that should stand 51px - so
a resize is unavoidable. A nearest-neighbour downscale at 0.23x drops three
pixels in four and shreds every outline. A box filter keeps the shapes but
invents in-between tones, which is what makes a resample look like a blurred
photo instead of pixel art. Snapping the result back to the sprite's own palette
removes exactly those invented tones, so the output is flat-shaded pixel art at
its final size, with hard edges. The game then blits it 1:1 and never scales
anything at runtime. See DECISIONS D10.

Usage:  python tools/daylight.py [--report]
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palette as pal
import scaling

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "sliced")
DST = os.path.join(ROOT, "sliced_day")
ALPHA_CUT = 128

# Sheets that were authored here rather than supplied, already drawn at final
# size in midday colours. Running the dusk->midday LUT over them would brighten
# colours that were picked for midday in the first place, so they are copied
# through verbatim. tools/make_gorilla.py writes this one.
AUTHORED_SHEETS = {"gorilla"}
MAX_PALETTE = 384      # snap against at most this many colours per sprite


def write_palette_day():
    """Derive style/palette_day.json from the pack's sampled source palette."""
    src_p = os.path.join(ROOT, "village_assets", "style", "palette.json")
    with open(src_p) as f:
        src = json.load(f)

    def conv(hexs):
        rgb = tuple(int(hexs[i:i + 2], 16) for i in (1, 3, 5))
        d = pal.day(rgb)
        return "#%02X%02X%02X" % d

    out = {
        "name": "ironhaven_day",
        "note": ("Derived from village_assets/style/palette.json by "
                 "tools/daylight.py. Value raised %d%%, hue warmed %d%% toward "
                 "yellow, saturation +%d%% on greens and thatch, outline ink "
                 "held at %s. See tools/palette.py."
                 % (round((pal.VALUE_LIFT - 1) * 100), round(pal.WARM_PULL * 100),
                    round((pal.SAT_BOOST_TARGET - 1) * 100),
                    "#%02X%02X%02X" % pal.INK)),
        "derived_from": "village_assets/style/palette.json",
        "outline_ink": "#%02X%02X%02X" % pal.INK,
        "transform": {
            "value_lift": pal.VALUE_LIFT, "soft_ceiling": pal.CEILING,
            "warm_pull_toward": "#%02X%02X%02X" % pal.day((200, 170, 90)),
            "sat_boost_greens_and_thatch": pal.SAT_BOOST_TARGET,
            "sat_boost_other": pal.SAT_BOOST_OTHER,
        },
        "ramps": dict((k, [conv(c["hex"]) for c in v])
                      for k, v in src["ramps"].items()),
        "flat_list": [conv(h) for h in src["flat_list"]],
    }
    # the ground tile colours the supplied legend already specifies in daylight
    terr = json.load(open(os.path.join(ROOT, "data", "terrain.json")))
    out["ground"] = dict((k, v["color"]) for k, v in terr["legend"].items())
    p = os.path.join(ROOT, "style", "palette_day.json")
    with open(p, "w") as f:
        json.dump(out, f, indent=1)
    return out


def degrade_edge_magenta(rgba):
    """Pull any alpha-edge pixel that has landed in the magenta key range back
    out of it.

    The raw slices contain zero magenta-ish edge pixels - tools/verify_key.py
    proves it - but the daylight transform raises value and pushes saturation, so
    a handful of dark violet edge pixels cross the threshold on the way through:
    22 pixels across four sprites, six of them on the anvil where they are almost
    certainly a trace of the baked purple shadow rather than art.

    Rather than loosen the test, this preserves the invariant end to end: nothing
    the game loads has a magenta edge pixel. The correction lifts green until the
    pixel is clear of the predicate, which desaturates it slightly and is
    imperceptible at this count.
    """
    a = rgba
    alpha = a[:, :, 3]
    opaque = alpha > 0
    if not opaque.any():
        return a
    # The edge band must match tools/verify_key.py exactly - a 2px box over all
    # eight directions, not just the four cardinals. Checking only 4-neighbours
    # left the pixels on diagonal edges uncorrected.
    edge = np.zeros_like(opaque)
    h, w = opaque.shape
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dy == 0 and dx == 0:
                continue
            shifted = np.ones_like(opaque)
            ys = slice(max(0, dy), h + min(0, dy))
            xs = slice(max(0, dx), w + min(0, dx))
            yd = slice(max(0, -dy), h + min(0, -dy))
            xd = slice(max(0, -dx), w + min(0, -dx))
            shifted[yd, xd] = opaque[ys, xs]
            edge |= ~shifted
    edge &= opaque

    r = a[:, :, 0].astype(np.int16)
    g = a[:, :, 1].astype(np.int16)
    b = a[:, :, 2].astype(np.int16)
    # the same predicate tools/verify_key.py asserts against, with a margin
    bad = edge & (r > g + 40) & (b > g + 40) & (r > 105) & (b > 105)
    if bad.any():
        lift = np.minimum(r, b) - 38
        g = np.where(bad, np.maximum(g, lift), g)
        a[:, :, 1] = np.clip(g, 0, 255).astype(np.uint8)
    return a


def snap(arr, day_pal):
    """Snap each RGB row in `arr` (N x 3) to the nearest colour in `day_pal`."""
    if len(day_pal) == 0 or len(arr) == 0:
        return arr
    p = day_pal.astype(np.int32)
    best = None
    best_d = None
    # chunked so a big sprite against a big palette does not allocate a
    # gigantic distance matrix
    step = max(1, 4_000_000 // max(1, len(p)))
    out = np.empty_like(arr)
    for i in range(0, len(arr), step):
        chunk = arr[i:i + step].astype(np.int32)
        d = ((chunk[:, None, :] - p[None, :, :]) ** 2).sum(axis=2)
        out[i:i + step] = p[d.argmin(axis=1)]
    return out


def build_palette(rgba, lut):
    """The sprite's own graded palette: every source colour, mapped."""
    m = rgba[:, :, 3] > 0
    if not m.any():
        return np.zeros((0, 3), dtype=np.uint8)
    cols = np.unique(rgba[:, :, :3][m].reshape(-1, 3), axis=0)
    if len(cols) > MAX_PALETTE:
        # keep the most common ones; the tail is JPEG noise, not design intent
        flat = rgba[:, :, :3][m].reshape(-1, 3)
        keys = (flat[:, 0].astype(np.int32) << 16 | flat[:, 1].astype(np.int32) << 8
                | flat[:, 2].astype(np.int32))
        uniq, counts = np.unique(keys, return_counts=True)
        keep = uniq[np.argsort(-counts)[:MAX_PALETTE]]
        cols = np.stack([(keep >> 16) & 255, (keep >> 8) & 255, keep & 255], axis=1)
    return np.array([lut(tuple(int(v) for v in c)) for c in cols], dtype=np.uint8)


def process(rel, lut, sizes, report):
    src = os.path.join(SRC, rel)
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im)
    sheet = rel.split(os.sep)[0]
    name = os.path.splitext(os.path.basename(rel))[0]

    if sheet in AUTHORED_SHEETS:
        dst = os.path.join(DST, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(src, dst)
        if report:
            print("  %-34s %4dx%-4d authored, copied verbatim"
                  % ("%s/%s" % (sheet, name), im.width, im.height))
        return

    day_pal = build_palette(a, lut)

    # 1. grade at full resolution
    out = a.copy()
    m = out[:, :, 3] > 0
    flat = out[:, :, :3][m]
    if len(flat):
        uniq, inv = np.unique(flat.reshape(-1, 3), axis=0, return_inverse=True)
        mapped = np.array([lut(tuple(int(v) for v in c)) for c in uniq],
                          dtype=np.uint8)
        out[:, :, :3][m] = mapped[inv]
    graded = Image.fromarray(out)

    # 2. resize to target, then snap back to the graded palette
    key = "%s/%s" % (sheet, name)
    target = sizes.get(key)
    if target and target != (im.width, im.height):
        graded = graded.resize(target, Image.BOX)
    b = np.asarray(graded).copy()
    alpha = b[:, :, 3]
    keep = alpha >= ALPHA_CUT
    b[:, :, 3] = np.where(keep, 255, 0).astype(np.uint8)
    if keep.any() and len(day_pal):
        b[:, :, :3][keep] = snap(b[:, :, :3][keep], day_pal)
    b[:, :, :3][~keep] = 0

    b = degrade_edge_magenta(b)

    dst = os.path.join(DST, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.fromarray(b).save(dst)
    if report:
        print("  %-34s %4dx%-4d -> %3dx%-3d  pal %d"
              % (key, im.width, im.height, b.shape[1], b.shape[0], len(day_pal)))


def target_sizes():
    """sprite key -> (w, h). Placed sprites take their size from scene.json so
    buildings match their footprints; everything else follows asset_scales."""
    scales = scaling.load_scales()
    sizes = {}
    scene_p = os.path.join(ROOT, "data", "scene.json")
    footprint_w = {}
    if os.path.isfile(scene_p):
        scene = json.load(open(scene_p))
        for p in scene["placements"]:
            if p.get("sprite") and p.get("size"):
                sizes[p["sprite"]] = tuple(p["size"])
            if p["kind"] == "building" and p.get("sprite") and p.get("footprint"):
                f = p["footprint"]
                footprint_w[p["sprite"]] = max(
                    footprint_w.get(p["sprite"], 0), f[2] - f[0] + 1)

    for sheet in sorted(os.listdir(SRC)):
        idx = os.path.join(SRC, sheet, "index.json")
        if not os.path.isfile(idx):
            continue
        for c in json.load(open(idx))["cells"]:
            key = "%s/%s" % (sheet, c["name"])
            if key in sizes:
                continue
            rule = scaling.rule_for(sheet, c["name"], scales,
                                    footprint_w.get(key))
            sizes[key] = scaling.size_for(c["crop"][2], c["crop"][3], rule)

    # every frame of a character has to be the same height as its idle, or the
    # sprite changes size mid-stride
    for sheet, anchor in (("player", "idle_front_0"), ("wizard", "idle_front_0")):
        a = sizes.get("%s/%s" % (sheet, anchor))
        if not a:
            continue
        for k in list(sizes):
            if k.startswith(sheet + "/") and "portrait" not in k \
                    and not k.endswith("/hero"):
                sw, sh = sizes[k]
                sizes[k] = (max(1, int(round(sw * a[1] / float(sh)))), a[1])
    for who in ("abbot", "scribe", "wild_one", "chef"):
        a = sizes.get("dojo_masters/%s_idle" % who)
        if not a:
            continue
        for k in list(sizes):
            if k.startswith("dojo_masters/%s_" % who) and "portrait" not in k:
                sw, sh = sizes[k]
                sizes[k] = (max(1, int(round(sw * a[1] / float(sh)))), a[1])
    return sizes


def main():
    report = "--report" in sys.argv
    write_palette_day()
    lut = pal.Lut()
    sizes = target_sizes()
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    n = 0
    for sheet in sorted(os.listdir(SRC)):
        d = os.path.join(SRC, sheet)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".png"):
                continue
            process(os.path.join(sheet, f), lut, sizes, report)
            n += 1
        # carry the index across so the game can read baselines from either tree
        shutil.copy(os.path.join(d, "index.json"),
                    os.path.join(DST, sheet, "index.json"))
    print("graded %d sprites -> sliced_day/  (LUT holds %d colours)"
          % (n, lut.size()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
