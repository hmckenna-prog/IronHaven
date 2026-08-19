# -*- coding: utf-8 -*-
"""Author the business gorilla, drawn to the supplied reference.

There is no gorilla anywhere in the pack - the fauna sheet is livestock, pets,
birds and critters - so he is drawn from scratch here, the same way
tools/make_trees.py authors the forest.

Matched to the reference the user supplied in conversation (an ink-style bust; it
is not a file in this repo, so the description below is the spec of record):
  * silverback grey fur, mid-grey body with darker shading, NOT near-black
  * no jacket - a broad white collar over a pale periwinkle shirt
  * a red regimental tie with yellow diagonal stripes
  * a navy document folder tucked under his right arm, not a briefcase
  * a large pale blue-grey face mask with a heavy brow and a firm scowl

House rules unchanged: flat fills in discrete value steps, no gradients, no
anti-aliasing, a hard #0E0D14 outline, light from the upper left. Drawn at final
size (54px tall, a clear head over the villagers' 43 - he is a silverback) so
nothing ever resamples him; tools/daylight.py copies authored sheets through
verbatim rather than running the dusk->midday LUT over colours already picked
for midday.

Three idle poses and a portrait bust:
  idle_0  at rest, folder at his side
  idle_1  a breath - head and shoulders settle a pixel
  idle_2  straightens the tie, because he is that sort of gorilla

Usage:  python tools/make_gorilla.py [--report]
"""
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sliced", "gorilla")

INK = (0x0E, 0x0D, 0x14)

# --- silverback fur: mid grey, lit from the upper left ---------------------
FUR_XD = (52, 52, 58)      # deepest shadow / underside
FUR_D = (84, 84, 90)       # shaded fur
FUR_M = (124, 124, 130)    # the body colour
FUR_H = (158, 158, 164)    # lit shoulders and crown
FUR_XH = (188, 188, 192)   # rim light

# --- face: a pale blue-grey mask, the biggest single shape on him ----------
FACE_H = (186, 200, 212)
FACE_M = (158, 176, 190)
FACE_D = (118, 136, 152)
BROW = (38, 40, 48)

EYE_W = (232, 232, 224)
EYE_P = (18, 16, 22)

# --- shirt and collar ------------------------------------------------------
COLLAR = (244, 246, 248)
COLLAR_D = (206, 212, 222)
SHIRT = (170, 186, 216)    # pale periwinkle
SHIRT_D = (138, 154, 190)

# --- the regimental tie ----------------------------------------------------
TIE = (222, 40, 60)
TIE_D = (160, 24, 42)
TIE_STRIPE = (238, 214, 72)

# --- the folder ------------------------------------------------------------
FOLDER = (44, 52, 138)
FOLDER_D = (28, 32, 96)
FOLDER_H = (74, 84, 176)

TROUSER = (62, 62, 70)
TROUSER_M = (86, 86, 96)

W, H = 44, 54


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


class Pen(object):
    """Pixel-grid drawing at an integer scale, with a shared vertical offset so
    the breathing pose can shift everything at once."""

    def __init__(self, draw, ox=0, oy=0, scale=1, drop=0):
        self.d = draw
        self.ox, self.oy, self.s, self.drop = ox, oy, scale, drop

    def R(self, x0, y0, x1, y1, c):
        s, o = self.s, self.drop
        self.d.rectangle([self.ox + x0 * s, self.oy + (y0 + o) * s,
                          self.ox + x1 * s + s - 1, self.oy + (y1 + o) * s + s - 1],
                         fill=c)

    def E(self, x0, y0, x1, y1, c):
        s, o = self.s, self.drop
        self.d.ellipse([self.ox + x0 * s, self.oy + (y0 + o) * s,
                        self.ox + x1 * s + s - 1, self.oy + (y1 + o) * s + s - 1],
                       fill=c)

    def P(self, pts, c):
        s, o = self.s, self.drop
        self.d.polygon([(self.ox + x * s, self.oy + (y + o) * s)
                        for (x, y) in pts], fill=c)


def striped_tie(p, x0, y0, x1, y1, knot_top):
    """Red tie with yellow diagonals. The stripe walks one pixel across per row,
    which is what reads as a regimental stripe at this scale - a straight stripe
    just looks like a printing error."""
    p.R(x0, knot_top, x1, y0 - 1, TIE)                  # knot
    p.R(x0, knot_top, x0, y0 - 1, TIE_D)
    p.P([(x0, y0), (x1, y0), (x1 - 1, y1), (x0 + 1, y1)], TIE)
    p.P([(x0, y0), (x0 + 1, y0), (x0 + 2, y1), (x0 + 1, y1)], TIE_D)
    span = x1 - x0
    for row in range(knot_top, y1 + 1):
        sx = x0 + ((row - knot_top) % (span + 2))
        if x0 <= sx <= x1:
            p.R(sx, row, sx, row, TIE_STRIPE)


def draw_body(p, pose):
    """Shoulders, arms, shirt, tie, folder, legs.

    Draw order is load-bearing and got this wrong the first time round: arms
    before the torso meant the torso painted over them. Here the fur mass goes
    down first, then the shirt and collar on top of it, then the tie, then the
    raised forearm last of all so it sits over the collar rather than behind it.
    """
    left_up = (pose == 2)

    # --- legs and feet, under everything ----------------------------------
    p.R(16, 43, 20, 50, TROUSER)
    p.R(23, 43, 27, 50, TROUSER)
    p.R(16, 43, 17, 50, TROUSER_M)
    p.R(23, 43, 24, 50, TROUSER_M)
    p.E(13, 49, 21, 53, FUR_D)              # broad gorilla feet
    p.E(22, 49, 30, 53, FUR_D)
    p.E(13, 49, 17, 52, FUR_M)

    # --- the great fur mass: shoulders far wider than the waist -----------
    p.P([(2, 26), (41, 26), (34, 45), (9, 45)], FUR_M)
    p.E(1, 20, 20, 34, FUR_M)               # left shoulder
    p.E(23, 20, 42, 34, FUR_M)              # right shoulder
    # lit tops, sun upper-left
    p.E(1, 20, 17, 29, FUR_H)
    p.E(25, 20, 40, 28, FUR_D)
    p.E(2, 21, 11, 27, FUR_XH)
    # shadow under the arms
    p.E(1, 30, 12, 40, FUR_D)
    p.E(31, 30, 42, 40, FUR_XD)

    # --- arms ---------------------------------------------------------------
    if not left_up:
        p.R(3, 30, 11, 45, FUR_M)
        p.R(3, 30, 5, 45, FUR_H)
        p.E(2, 42, 12, 50, FUR_D)           # knuckle fist
        p.E(3, 42, 8, 47, FUR_M)
    p.R(32, 30, 40, 44, FUR_D)
    p.R(32, 30, 34, 44, FUR_M)
    p.E(31, 41, 41, 49, FUR_XD)             # right fist
    p.E(32, 41, 37, 46, FUR_D)

    # --- shirt, then the collar over it -----------------------------------
    p.P([(13, 27), (30, 27), (29, 46), (14, 46)], SHIRT)
    p.P([(13, 27), (21, 27), (21, 46), (14, 46)], SHIRT_D)
    # a broad open collar: two long points spreading off the neck
    p.P([(14, 25), (22, 30), (18, 38), (12, 30)], COLLAR)
    p.P([(29, 25), (21, 30), (25, 38), (31, 30)], COLLAR_D)
    p.P([(14, 25), (19, 29), (16, 35), (12, 29)], COLLAR)
    p.R(18, 25, 25, 27, COLLAR)              # the band behind the knot
    p.R(18, 25, 21, 27, COLLAR_D)

    # --- the tie -----------------------------------------------------------
    striped_tie(p, 20, 30, 23, 47, 27)

    # --- the folder, tucked under the right arm ---------------------------
    p.P([(31, 34), (42, 36), (42, 49), (31, 47)], FOLDER)
    p.P([(31, 34), (34, 34), (34, 47), (31, 47)], FOLDER_H)
    p.P([(39, 35), (42, 36), (42, 49), (39, 48)], FOLDER_D)
    p.R(35, 41, 39, 42, FOLDER_D)            # a band across it

    # --- the raised forearm, last so it sits over the collar --------------
    if left_up:
        p.R(3, 30, 10, 38, FUR_M)
        p.R(3, 30, 5, 38, FUR_H)
        p.P([(7, 35), (18, 28), (20, 33), (9, 40)], FUR_M)
        p.P([(7, 35), (16, 29), (17, 31), (8, 37)], FUR_H)
        p.E(16, 25, 23, 33, FUR_D)           # hand at the knot
        p.E(17, 26, 21, 30, FUR_M)


def draw_head(p):
    """The skull. The pale face mask, the heavy brow and the scowl are what carry
    him at this size, so all three are pushed harder than life."""
    # ears, behind the skull
    p.E(10, 12, 14, 19, FUR_D)
    p.E(29, 12, 33, 19, FUR_D)
    p.E(11, 13, 13, 17, FUR_M)

    # fur cap: crown, then the mane down each side of the face
    p.E(14, 0, 29, 10, FUR_D)               # crest
    p.E(11, 2, 32, 24, FUR_M)               # skull
    p.E(11, 2, 22, 22, FUR_H)               # lit left
    p.E(13, 3, 19, 12, FUR_XH)
    p.E(25, 4, 32, 22, FUR_D)               # shaded right
    p.E(15, 0, 26, 6, FUR_H)                # lit crown

    # the pale face mask
    p.E(14, 7, 29, 25, FACE_M)
    p.E(14, 7, 22, 25, FACE_H)              # lit left of the face
    p.E(16, 19, 27, 26, FACE_D)             # muzzle shadow
    p.E(17, 8, 26, 13, FACE_H)              # lit brow plate

    # Heavy brow, angled down toward the nose: this is the scowl. It has to stop
    # ABOVE the eye row - drawn over the eyes it reads as sunglasses, which is
    # exactly what the first attempt looked like.
    p.P([(14, 10), (21, 12), (21, 14), (14, 13)], BROW)
    p.P([(29, 10), (22, 12), (22, 14), (29, 13)], BROW)
    p.R(20, 11, 23, 13, BROW)
    p.E(13, 9, 20, 14, BROW)
    p.E(23, 9, 30, 14, BROW)

    # eye sockets: a pool of shaded face tone under the brow, so the eyes sit in
    # pale skin rather than in a black band
    p.E(15, 14, 22, 19, FACE_D)
    p.E(22, 14, 29, 19, FACE_D)

    # eyes, deep-set and close together
    p.R(17, 15, 20, 17, EYE_W)
    p.R(23, 15, 26, 17, EYE_W)
    p.R(18, 16, 20, 17, EYE_P)
    p.R(23, 16, 25, 17, EYE_P)
    p.R(18, 15, 18, 15, EYE_P)              # a lid line, for the glare
    p.R(25, 15, 25, 15, EYE_P)
    p.R(19, 16, 19, 16, EYE_W)              # catchlight
    p.R(24, 16, 24, 16, EYE_W)

    # broad nose with flared nostrils
    p.P([(20, 18), (23, 18), (25, 22), (18, 22)], FACE_D)
    p.R(19, 21, 20, 22, INK)
    p.R(23, 21, 24, 22, INK)

    # the mouth: a firm downturn, corners lower than the middle
    p.R(18, 24, 25, 24, FACE_D)
    p.P([(18, 24), (25, 24), (24, 25), (19, 25)], INK)
    p.R(17, 23, 17, 24, INK)
    p.R(26, 23, 26, 24, INK)


def gorilla(pose=0):
    """One 44x54 world sprite."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = Pen(ImageDraw.Draw(img), drop=(1 if pose == 1 else 0))
    draw_body(p, pose)
    draw_head(p)
    return outline(img)


def portrait():
    """The dialogue bust: head and shoulders, drawn at 2x on its own composition
    and halved, so it lands at exactly 76px tall and the dialogue box never
    resamples him. Composed separately rather than cropped from the world sprite,
    because a crop scaled to 76 would be a blurry 1.4x upscale.
    """
    PW, PH = 62, 76
    img = Image.new("RGBA", (PW * 2, PH * 2), (0, 0, 0, 0))
    p = Pen(ImageDraw.Draw(img), scale=2)

    # --- shoulders across the bottom --------------------------------------
    p.P([(0, 54), (62, 54), (62, 76), (0, 76)], FUR_M)
    p.E(-6, 48, 26, 76, FUR_H)
    p.E(38, 48, 70, 76, FUR_D)
    p.E(-2, 50, 14, 62, FUR_XH)
    p.E(48, 56, 68, 76, FUR_XD)

    # --- shirt and the broad open collar ----------------------------------
    p.P([(19, 58), (43, 58), (41, 76), (21, 76)], SHIRT)
    p.P([(19, 58), (31, 58), (31, 76), (21, 76)], SHIRT_D)
    p.P([(20, 54), (34, 62), (27, 76), (14, 62)], COLLAR)
    p.P([(43, 54), (29, 62), (36, 76), (49, 62)], COLLAR_D)
    p.P([(20, 54), (30, 61), (24, 74), (15, 61)], COLLAR)
    p.R(26, 54, 37, 58, COLLAR)
    p.R(26, 54, 31, 58, COLLAR_D)

    # --- the tie ----------------------------------------------------------
    striped_tie(p, 28, 62, 34, 76, 57)

    # --- ears -------------------------------------------------------------
    p.E(6, 24, 16, 40, FUR_D)
    p.E(46, 24, 56, 40, FUR_D)
    p.E(8, 26, 14, 37, FUR_M)

    # --- fur cap and mane -------------------------------------------------
    p.E(16, -4, 46, 16, FUR_D)
    p.E(8, 0, 54, 56, FUR_M)
    p.E(8, 0, 32, 52, FUR_H)
    p.E(12, 2, 26, 22, FUR_XH)
    p.E(40, 4, 54, 52, FUR_D)
    p.E(18, -2, 42, 8, FUR_H)

    # --- the pale face mask -----------------------------------------------
    p.E(13, 10, 49, 56, FACE_M)
    p.E(13, 10, 31, 56, FACE_H)
    p.E(18, 40, 44, 58, FACE_D)
    p.E(19, 12, 43, 26, FACE_H)

    # --- brow: a defined ridge, not a slab --------------------------------
    # Thinner and more angled than the first pass, which was 12px deep and read
    # as a domino mask however the eyes were drawn.
    p.P([(13, 20), (30, 26), (30, 29), (13, 25)], BROW)
    p.P([(49, 20), (32, 26), (32, 29), (49, 25)], BROW)
    p.R(29, 24, 33, 28, BROW)
    p.E(13, 19, 29, 27, BROW)
    p.E(33, 19, 49, 27, BROW)
    # a lit edge along the top of the ridge, so it reads as bone
    p.P([(14, 19), (29, 25), (29, 26), (14, 21)], FUR_H)

    # eye sockets: shaded face tone under the ridge
    p.E(16, 27, 31, 39, FACE_D)
    p.E(31, 27, 46, 39, FACE_D)

    # --- eyes: squinting, heavy upper lids --------------------------------
    p.R(19, 30, 28, 37, EYE_W)
    p.R(34, 30, 43, 37, EYE_W)
    p.R(19, 30, 28, 32, EYE_P)              # the lid, doing most of the glare
    p.R(34, 30, 43, 32, EYE_P)
    p.R(22, 33, 27, 37, EYE_P)              # iris
    p.R(35, 33, 40, 37, EYE_P)
    p.R(23, 34, 24, 35, EYE_W)              # catchlights
    p.R(36, 34, 37, 35, EYE_W)
    p.R(19, 37, 28, 37, FACE_D)             # lower lid shadow
    p.R(34, 37, 43, 37, FACE_D)

    # --- nose: broad and dark, the reference's flattest feature -----------
    p.P([(24, 39), (38, 39), (42, 50), (20, 50)], FACE_D)
    p.P([(26, 40), (36, 40), (38, 46), (24, 46)], FACE_M)
    p.R(22, 46, 27, 50, INK)                # flared nostrils
    p.R(35, 46, 40, 50, INK)
    p.R(28, 47, 34, 49, FACE_D)             # septum

    # --- the scowl --------------------------------------------------------
    p.R(23, 52, 39, 53, FACE_D)
    p.P([(23, 52), (39, 52), (37, 55), (25, 55)], INK)
    p.R(21, 50, 22, 53, INK)
    p.R(40, 50, 41, 53, INK)

    img = img.resize((PW, PH), Image.BOX)
    # halving an exactly-2x drawing is lossless: every output pixel is one 2x2
    # block of a single flat colour, so this stays hard-edged pixel art
    px = img.load()
    for y in range(PH):
        for x in range(PW):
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
            "opaque_px": sum(1 for q in img.getdata() if q[3] > 0),
            "authored": True,
        })
        if report:
            print("  %-12s %dx%d" % (name, img.width, img.height))

    for i in range(3):
        emit("idle_%d" % i, gorilla(i))
    emit("portrait", portrait())

    with open(os.path.join(OUT, "index.json"), "w") as f:
        json.dump({
            "sheet": "gorilla",
            "source": "authored by tools/make_gorilla.py",
            "reference": ("user-supplied bust, in conversation; not a file in "
                          "this repo. Spec: silverback grey fur, no jacket, "
                          "broad white collar over a pale periwinkle shirt, red "
                          "regimental tie with yellow diagonals, navy document "
                          "folder under one arm, large pale blue-grey face mask "
                          "with a heavy brow ridge and a firm scowl."),
            "mode": "authored", "rows": [len(cells)], "count": len(cells),
            "note": ("The pack has no gorilla. Drawn from primitives in the "
                     "pack's style at final size, matched to the supplied "
                     "reference: silverback grey, no jacket, white collar over a "
                     "pale blue shirt, red tie with yellow diagonals, navy folder. "
                     "daylight.py copies it through without the dusk->midday LUT."),
            "cells": cells,
        }, f, indent=1)
    print("authored %d gorilla sprites -> sliced/gorilla/" % len(cells))
    return 0


if __name__ == "__main__":
    sys.exit(main())
