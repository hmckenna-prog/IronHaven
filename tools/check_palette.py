"""Phase 9: confirm the rendered frame reads as bright midday, and report any
pixel that is not in style/palette_day.json.

Three things get measured:

  midday    mean HSV value and saturation of the frame, and the hue balance.
            A dusk-lit frame skews blue; a midday one skews warm. Reported as a
            warm/cool pixel ratio with the blue-cast test called out explicitly.
  shadows   the shadow ellipses must be warm grey and fall down-right, so the
            check samples the ground either side of a building and confirms the
            right-hand side is darker.
  outliers  every distinct colour in the frame, and how far the worst ones sit
            from the nearest entry in the day palette. Generated ground tiles and
            authored trees derive from the same palette, so a large outlier means
            something has crept in from outside it.

Usage:  python tools/check_palette.py [--top N]
"""
import colorsys
import json
import os
import sys
from collections import Counter

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load_day_palette():
    p = json.load(open(os.path.join(ROOT, "style", "palette_day.json")))
    cols = set()
    for h in p.get("flat_list", []):
        cols.add(h.upper())
    for ramp in p.get("ramps", {}).values():
        for h in ramp:
            cols.add(h.upper())
    for h in p.get("ground", {}).values():
        cols.add(h.upper())
    cols.add(p.get("outline_ink", "#0E0D14").upper())
    out = []
    for h in cols:
        h = h.lstrip("#")
        out.append([int(h[i:i + 2], 16) for i in (0, 2, 4)])
    return np.array(out, dtype=np.int16), p


def render_frame(at=None, warmup=3.0):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from game.main import parse_args
    from game.app import App
    argv = ["--headless", "--warmup", str(warmup)]
    if at:
        argv += ["--at", at]
    app = App(parse_args(argv))
    dt = 1.0 / 60
    for _ in range(int(warmup * 60)):
        app.update(dt)
    app.draw()
    raw = pygame.image.tostring(app.screen, "RGB")
    from game import config
    img = Image.frombytes("RGB", (config.SCREEN_W, config.SCREEN_H), raw)
    scene = app.scene
    ox, oy = app.camera.ox, app.camera.oy
    pygame.quit()
    return img, scene, ox, oy


def main():
    top = 12
    if "--top" in sys.argv:
        top = int(sys.argv[sys.argv.index("--top") + 1])
    pal, meta = load_day_palette()
    print("day palette holds %d distinct colours" % len(pal))

    frames = [("the square", "30,29"), ("the dojo", "37,14"),
              ("the west trail", "8,23"), ("the pens", "12,48")]
    all_fail = []
    for name, at in frames:
        img, scene, _ox, _oy = render_frame(at)
        a = np.asarray(img).astype(np.int16)
        flat = a.reshape(-1, 3)

        hsv = np.array([colorsys.rgb_to_hsv(*(c / 255.0)) for c in flat[::97]])
        v, sat, hue = hsv[:, 2], hsv[:, 1], hsv[:, 0]
        # warm is red through yellow-green; cool is cyan through violet
        warm = ((hue < 0.20) | (hue > 0.92)) | ((hue >= 0.20) & (hue < 0.42))
        cool = (hue >= 0.45) & (hue <= 0.78)
        warm_ratio = float(warm.mean())
        cool_ratio = float(cool.mean())
        print("")
        print("--- %s ---" % name)
        print("  mean value %.3f   mean saturation %.3f" % (v.mean(), sat.mean()))
        print("  warm pixels %.1f%%   cool pixels %.1f%%   ratio %.2f"
              % (100 * warm_ratio, 100 * cool_ratio,
                 warm_ratio / max(1e-6, cool_ratio)))
        bright = v.mean() >= 0.42
        no_blue_cast = warm_ratio > cool_ratio
        print("  reads as bright: %s (mean value >= 0.42)"
              % ("yes" if bright else "NO"))
        print("  no dusk-blue cast: %s (more warm than cool)"
              % ("yes" if no_blue_cast else "NO"))
        if not bright:
            all_fail.append("%s: mean value %.3f is too dark" % (name, v.mean()))
        if not no_blue_cast:
            all_fail.append("%s: cool pixels outnumber warm - blue cast" % name)

        # palette outliers
        uniq, counts = np.unique(flat, axis=0, return_counts=True)
        d = ((uniq[:, None, :].astype(np.int32)
              - pal[None, :, :].astype(np.int32)) ** 2).sum(axis=2)
        nearest = np.sqrt(d.min(axis=1))
        order = np.argsort(-nearest)
        n_far = int((nearest > 60).sum())
        px_far = int(counts[nearest > 60].sum())
        print("  %d distinct colours, %d further than 60 from the palette "
              "(%.2f%% of pixels)"
              % (len(uniq), n_far, 100.0 * px_far / flat.shape[0]))
        for i in order[:top // 4]:
            c = uniq[i]
            print("     #%02X%02X%02X  distance %5.1f  %6d px"
                  % (c[0], c[1], c[2], nearest[i], counts[i]))

    # ---- shadow direction --------------------------------------------------
    print("")
    print("--- shadow direction ---")
    img, scene, ox, oy = render_frame("30,29")
    a = np.asarray(img).astype(np.int16)
    from game import config
    t = scene.tile
    H, W = a.shape[0], a.shape[1]

    # Sample the ground either side of narrow, upright props - lantern posts and
    # signposts - just below their baseline, using the camera's real offset.
    # Wide props like market stalls are no good for this: at +/-16px you are
    # still inside the sprite, not on the ground beside it.
    lefts, rights = [], []
    sampled = 0
    for p in scene.kind("prop"):
        if p["asset"] not in ("lantern_post", "signpost", "torch_post",
                              "practice_dummy", "scarecrow"):
            continue
        cx = int((p["tile_x"] + 0.5) * t) - ox
        by = int((p["tile_y"] + 1) * t) - oy
        # sample inside the shadow's own footprint: a fifth of the shadow width
        # right of centre, and its mirror on the left
        for dy in (0, 3):
            sy = by + dy
            lx, rx = cx - 7, cx + 7
            if not (0 <= sy < H and 0 <= lx and rx < W):
                continue
            lefts.append(float(a[sy, lx].mean()))
            rights.append(float(a[sy, rx].mean()))
            sampled += 1
    if lefts:
        l, r = float(np.mean(lefts)), float(np.mean(rights))
        print("  sampled %d points beside %d upright props"
              % (sampled, sampled // 2))
        print("  ground brightness left of a post %.1f, right of it %.1f" % (l, r))
        print("  shadows fall down-right: %s" % ("yes" if r < l else "NO"))
        if r >= l:
            all_fail.append("shadows do not fall to the right (left %.1f, "
                            "right %.1f)" % (l, r))
    else:
        print("  no upright prop in frame to sample")

    print("")
    print("check_palette: %s" % ("PASS" if not all_fail else "FAIL"))
    for f in all_fail:
        print("  FAIL %s" % f)
    return 0 if not all_fail else 1


if __name__ == "__main__":
    sys.exit(main())
