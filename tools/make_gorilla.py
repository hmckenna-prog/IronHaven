# -*- coding: utf-8 -*-
"""Author the business gorilla. There is no gorilla anywhere in the pack - the
fauna sheet is livestock, pets, birds and critters - so he is drawn from scratch
here, the same way tools/make_trees.py authors the forest.

Same house rules as the ground tiles and the trees: flat fills in discrete value
steps, no gradients, no anti-aliasing, a hard #0E0D14 outline, and the light
coming from the upper left. Drawn at final size (50px tall, a head over the
villagers' 43) so nothing ever resamples him - tools/daylight.py copies authored
sheets through verbatim rather than running the dusk->midday LUT over colours
that are already picked for midday.

Three idle poses and a portrait bust:
  idle_0  at rest, briefcase down
  idle_1  a breath - head and shoulders settle a pixel
  idle_2  adjusts his tie, because he is that sort of gorilla

Usage:  python tools/make_gorilla.py [--report]
"""
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sliced", "gorilla")

INK = (0x0E, 0x0D, 0x14)
# fur: near-black with a warm grey sheen, three steps
FUR_D = (46, 42, 48)
FUR_M = (68, 62, 70)
FUR_H = (94, 88, 96)
# the silverback saddle, which is what makes him read as a gorilla and not a bear
SADDLE = (126, 122, 128)
MUZZLE = (98, 84, 80)
MUZZLE_D = (74, 62, 60)
BROW = (34, 30, 36)
EYE_W = (226, 220, 206)
EYE_P = (22, 18, 24)
# a good suit: charcoal with a blue cast
SUIT_D = (42, 46, 66)
SUIT_M = (56, 62, 88)
SUIT_L = (76, 84, 114)
SHIRT = (238, 236, 226)
SHIRT_D = (200, 198, 186)
TIE = (166, 44, 48)
TIE_D = (118, 28, 32)
CASE = (112, 74, 44)
CASE_D = (74, 48, 28)
BRASS = (214, 176, 84)


def outline(img):
    """Hard 1px ink outline: any transparent pixel orthogonally touching a solid
    one. Same pass the trees use."""
    w, h = img.size
    px = img.load()
    solid = [[px[x, y][3] > 0 for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            if solid[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and solid[ny][nx]:
                    px[x, y] = INK + (255,)
                    break
    return img


def draw_body(d, ox, oy, scale, pose):
    """Torso, sleeves, legs and the briefcase.

    Draw order matters and got this wrong first time: the arms were drawn before
    the torso, so the jacket polygon covered them and he had no arms at all. The
    fix is also the better costume - he is wearing a suit, so the arms are
    *sleeves* over the torso with fur hands at the ends, not bare fur.
    """
    s = scale
    drop = 1 if pose == 1 else 0          # the breath

    def R(x0, y0, x1, y1, c):
        d.rectangle([ox + x0 * s, oy + (y0 + drop) * s,
                     ox + x1 * s + s - 1, oy + (y1 + drop) * s + s - 1], fill=c)

    def E(x0, y0, x1, y1, c):
        d.ellipse([ox + x0 * s, oy + (y0 + drop) * s,
                   ox + x1 * s + s - 1, oy + (y1 + drop) * s + s - 1], fill=c)

    def P(pts, c):
        d.polygon([(ox + x * s, oy + (y + drop) * s) for (x, y) in pts], fill=c)

    # --- legs and feet, under the jacket ----------------------------------
    R(14, 36, 18, 44, SUIT_D)
    R(21, 36, 25, 44, SUIT_D)
    R(14, 36, 15, 44, SUIT_M)              # lit inside edge
    R(21, 36, 22, 44, SUIT_M)
    E(11, 43, 19, 48, FUR_D)               # broad gorilla feet
    E(20, 43, 28, 48, FUR_D)
    E(11, 43, 15, 47, FUR_M)

    # --- the silverback saddle, above the collar --------------------------
    P([(11, 15), (28, 15), (26, 20), (13, 20)], SADDLE)

    # --- torso: shoulders well wider than the waist -----------------------
    P([(8, 19), (31, 19), (28, 38), (11, 38)], SUIT_D)
    P([(8, 19), (19, 19), (18, 38), (11, 38)], SUIT_M)    # lit half

    # --- sleeves, outside the torso so the silhouette has arms ------------
    left_up = (pose == 2)
    # shoulder balls
    E(2, 17, 12, 26, SUIT_D)
    E(27, 17, 37, 26, SUIT_D)
    E(2, 17, 8, 24, SUIT_M)
    if not left_up:
        R(3, 22, 9, 37, SUIT_D)
        R(3, 22, 4, 37, SUIT_M)
        E(2, 35, 10, 42, FUR_D)            # knuckle fist
        E(2, 35, 6, 40, FUR_M)
    R(30, 22, 36, 35, SUIT_D)
    R(30, 22, 31, 35, SUIT_M)
    E(29, 33, 37, 40, FUR_D)               # right fist, holds the case
    E(29, 33, 33, 38, FUR_M)

    # --- shirt, lapels and tie, on top of the jacket ----------------------
    P([(16, 19), (23, 19), (21, 30), (18, 30)], SHIRT)
    P([(16, 19), (19, 19), (19, 30), (18, 30)], SHIRT_D)
    P([(14, 18), (20, 20), (17, 32), (13, 22)], SUIT_L)   # left lapel
    P([(25, 18), (19, 20), (22, 32), (26, 22)], SUIT_M)   # right lapel
    P([(14, 18), (17, 19), (15, 29), (13, 22)], SUIT_L)

    R(19, 20, 20, 22, TIE)                 # knot
    P([(19, 23), (21, 23), (22, 33), (18, 33)], TIE)
    P([(19, 23), (20, 23), (20, 33), (18, 33)], TIE_D)
    R(19, 20, 19, 22, TIE_D)

    # --- the raised forearm, drawn last ----------------------------------
    # It has to come after the shirt, lapels and tie: drawn with the other
    # sleeve it ended up *behind* the lapels and the pose read as nothing at all.
    if left_up:
        R(3, 22, 8, 30, SUIT_D)
        R(3, 22, 4, 30, SUIT_M)
        P([(6, 27), (16, 21), (18, 25), (8, 31)], SUIT_D)
        P([(6, 27), (14, 22), (15, 24), (7, 29)], SUIT_M)
        E(15, 18, 21, 25, FUR_D)           # hand up at the knot
        E(15, 18, 18, 22, FUR_M)

    # --- briefcase, hanging from the right fist --------------------------
    R(29, 38, 38, 46, CASE)
    R(29, 38, 30, 46, CASE_D)
    R(29, 38, 38, 39, CASE_D)
    R(32, 41, 35, 42, BRASS)               # clasp
    R(32, 36, 35, 37, CASE_D)              # handle
    R(33, 36, 34, 36, CASE)


def draw_head(d, ox, oy, scale, pose):
    """The skull. The crest and the heavy brow ridge are the two shapes that make
    him read as a gorilla rather than a bear in a suit, so both are exaggerated."""
    s = scale
    drop = 1 if pose == 1 else 0

    def R(x0, y0, x1, y1, c):
        d.rectangle([ox + x0 * s, oy + (y0 + drop) * s,
                     ox + x1 * s + s - 1, oy + (y1 + drop) * s + s - 1], fill=c)

    def E(x0, y0, x1, y1, c):
        d.ellipse([ox + x0 * s, oy + (y0 + drop) * s,
                   ox + x1 * s + s - 1, oy + (y1 + drop) * s + s - 1], fill=c)

    # ears, behind the skull
    E(9, 7, 13, 13, FUR_D)
    E(26, 7, 30, 13, FUR_D)
    E(10, 8, 12, 12, FUR_M)

    # skull: tall sagittal crest, then cranium, then heavy jaw
    E(13, 0, 26, 7, FUR_D)
    E(11, 2, 28, 17, FUR_D)
    E(11, 2, 20, 17, FUR_M)                # lit left side
    E(12, 3, 17, 11, FUR_H)
    E(13, 12, 26, 19, FUR_D)

    # brow ridge, the gorilla tell
    R(13, 7, 26, 9, BROW)
    E(12, 6, 20, 11, BROW)
    E(19, 6, 27, 11, BROW)

    # muzzle
    E(15, 11, 24, 18, MUZZLE)
    E(15, 11, 19, 18, MUZZLE_D)
    E(17, 15, 22, 18, MUZZLE_D)

    # eyes, set deep under the brow
    R(15, 9, 17, 11, EYE_W)
    R(22, 9, 24, 11, EYE_W)
    R(16, 10, 17, 11, EYE_P)
    R(22, 10, 23, 11, EYE_P)

    # nostrils and mouth
    R(18, 14, 18, 14, INK)
    R(21, 14, 21, 14, INK)
    R(17, 16, 22, 16, MUZZLE_D)
    R(18, 17, 21, 17, INK)


def gorilla(pose=0):
    """One 40x50 world sprite."""
    W, H = 40, 50
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    draw_body(d, 0, 0, 1, pose)
    draw_head(d, 0, 0, 1, pose)
    return outline(img)


def portrait():
    """The dialogue bust: head and shoulders, drawn at 2x on its own composition
    and halved, so it lands at exactly 76px tall and the dialogue box never
    resamples him.

    Composed separately rather than by cropping the world sprite - a crop of a
    50px figure scaled to 76 would be a blurry 1.5x upscale.
    """
    W, H = 62, 76
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def R(x0, y0, x1, y1, c):
        d.rectangle([x0 * 2, y0 * 2, x1 * 2 + 1, y1 * 2 + 1], fill=c)

    def E(x0, y0, x1, y1, c):
        d.ellipse([x0 * 2, y0 * 2, x1 * 2 + 1, y1 * 2 + 1], fill=c)

    def P(pts, c):
        d.polygon([(x * 2, y * 2) for (x, y) in pts], fill=c)

    # shoulders across the bottom of the frame
    P([(2, 58), (60, 58), (60, 76), (2, 76)], SUIT_D)
    P([(2, 58), (31, 58), (31, 76), (2, 76)], SUIT_M)
    P([(10, 52), (52, 52), (49, 60), (13, 60)], SADDLE)
    # collar, shirt and tie
    P([(24, 58), (38, 58), (35, 76), (27, 76)], SHIRT)
    P([(24, 58), (31, 58), (31, 76), (27, 76)], SHIRT_D)
    P([(20, 56), (32, 60), (27, 76), (18, 63)], SUIT_L)
    P([(42, 56), (30, 60), (35, 76), (44, 63)], SUIT_M)
    R(29, 60, 32, 64, TIE)
    P([(29, 65), (33, 65), (34, 76), (28, 76)], TIE)
    P([(29, 65), (31, 65), (31, 76), (28, 76)], TIE_D)

    # ears
    E(8, 26, 17, 39, FUR_D)
    E(45, 26, 54, 39, FUR_D)
    E(10, 28, 15, 37, FUR_M)

    # skull: crest, cranium, jaw
    E(20, 1, 42, 14, FUR_D)
    E(13, 6, 49, 50, FUR_D)
    E(13, 6, 31, 50, FUR_M)
    E(16, 9, 27, 26, FUR_H)
    E(17, 38, 45, 56, FUR_D)

    # brow ridge
    R(17, 22, 45, 28, BROW)
    E(14, 19, 32, 31, BROW)
    E(30, 19, 48, 31, BROW)

    # muzzle
    E(22, 33, 41, 53, MUZZLE)
    E(22, 33, 31, 53, MUZZLE_D)
    E(25, 45, 38, 54, MUZZLE_D)

    # eyes, deep under the brow
    R(21, 28, 26, 33, EYE_W)
    R(36, 28, 41, 33, EYE_W)
    R(23, 30, 26, 33, EYE_P)
    R(36, 30, 39, 33, EYE_P)
    R(24, 30, 24, 30, EYE_W)               # catchlight
    R(37, 30, 37, 30, EYE_W)

    # nostrils and mouth
    R(27, 41, 29, 43, INK)
    R(34, 41, 36, 43, INK)
    R(26, 47, 37, 48, MUZZLE_D)
    R(28, 49, 35, 50, INK)

    img = img.resize((W, H), Image.BOX)
    # halving an exactly-2x drawing is lossless: every output pixel is one 2x2
    # block of a single flat colour, so this stays hard-edged pixel art
    px = img.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 128 else 0)
    return outline(img)


def main():
    report = "--report" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    cells = []

    def emit(name, img):
        img.save(os.path.join(OUT, name + ".png"))
        cells.append({
            "name": name, "row": 0, "col": len(cells),
            "file": "gorilla/%s.png" % name,
            "crop": [0, 0, img.width, img.height],
            "baseline": [img.width // 2, img.height],
            "opaque_px": sum(1 for p in img.getdata() if p[3] > 0),
            "authored": True,
        })
        if report:
            print("  %-12s %dx%d" % (name, img.width, img.height))

    for i in range(3):
        emit("idle_%d" % i, gorilla(i))
    emit("portrait", portrait())

    with open(os.path.join(OUT, "index.json"), "w") as f:
        json.dump({
            "sheet": "gorilla", "source": "authored by tools/make_gorilla.py",
            "mode": "authored", "rows": [len(cells)], "count": len(cells),
            "note": ("The pack has no gorilla. Drawn from primitives in the "
                     "pack's style at final size, so daylight.py copies it "
                     "through without running the dusk->midday LUT."),
            "cells": cells,
        }, f, indent=1)
    print("authored %d gorilla sprites -> sliced/gorilla/" % len(cells))
    return 0


if __name__ == "__main__":
    sys.exit(main())
