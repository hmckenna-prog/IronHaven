"""Slice the nine IronHaven sheets into sliced/<sheet>/*.png + index.json.

Every sheet has an irregular layout - the manifest says so outright, and it is
true in a different way on each one - so there are three slicing modes and each
sheet declares which one it needs:

  bands   for the character sheets. Find sprites as connected components of the
          non-key mask, cluster them into bands by their TOP edge, then sort
          each band left to right. Top-edge clustering rather than vertical
          overlap is what makes the player sheet work: its hero pose is twice
          the height of a normal cell and straddles two rows, so any
          overlap-based row clustering fuses those rows together. A band can
          declare `cols` to force an even column split of its x-extent, for the
          one case (the wizard's bottom row) where the portraits genuinely
          touch each other and no blob detection can separate them.

  grid    for the demon door: an even R x C partition, each cell tight-cropped
          to its contents. The door states are composites - arch plus two
          flanking braziers - so a blob-per-sprite approach would hand back
          28 fragments instead of 4 states.

  auto    for the buildings, dojo, fauna and prop sheets, where cell sizes vary
          wildly within a sheet. Components, optionally merged when they nearly
          touch, clustered into rows by vertical overlap.

All modes record the crop rect and a baseline (bottom-centre) so the renderer
can plant any sprite on a tile and y-sort by it without per-asset fudging.

Usage:  python tools/slice_sheets.py [--report]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheetkey as sk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sliced")

SHEETS = [
    {
        "id": "player", "category": "characters",
        "path": "village_assets/characters/player_sheet.png",
        "mode": "bands", "pad": 4, "min_area": 200,
        # bands: 4 front idles / 4 side walk / 4 back frames + the hero pose,
        # which shares the back row's top edge but runs to the sheet bottom /
        # 3 portrait busts
        "bands": [
            {"names": ["idle_front_0", "idle_front_1", "idle_front_2", "idle_front_3"]},
            {"names": ["walk_side_0", "walk_side_1", "walk_side_2", "walk_side_3"]},
            {"names": ["back_0", "back_1", "back_2", "back_3", "hero"]},
            {"names": ["portrait_neutral", "portrait_talking", "portrait_grinning"]},
        ],
    },
    {
        "id": "wizard", "category": "characters",
        "path": "village_assets/characters/wizard_keith_sheet.png",
        "mode": "bands", "pad": 4, "min_area": 200,
        "bands": [
            {"names": ["idle_front_0", "idle_front_1", "idle_front_2", "idle_front_3"]},
            {"names": ["walk_side_0", "walk_side_1", "walk_side_2", "walk_side_3"]},
            # His back frames, three busts and hero pose all touch, so the
            # whole bottom half comes back as one 994x488 component. Cut it
            # into 2 rows at the empty row between them, then 4 even columns.
            {"cols": 4, "split_rows": 2,
             "names": [["back_0", "back_1", "back_2", "back_3"],
                       ["portrait_wry", "portrait_talking", "portrait_laughing",
                        "hero"]]},
        ],
    },
    {
        # Row order fixed by the prompt: Abbot, Scribe, Wild One, Chef.
        # Column order from the manifest: idle, stance, side walk, portrait.
        "id": "dojo_masters", "category": "characters",
        "path": "village_assets/characters/dojo_masters_sheet.png",
        "mode": "bands", "pad": 4, "min_area": 200,
        "bands": [
            {"names": ["abbot_idle", "abbot_stance", "abbot_walk", "abbot_portrait"]},
            {"names": ["scribe_idle", "scribe_stance", "scribe_walk", "scribe_portrait"]},
            {"names": ["wild_one_idle", "wild_one_stance", "wild_one_walk",
                       "wild_one_portrait"]},
            {"names": ["chef_idle", "chef_stance", "chef_walk", "chef_portrait"]},
        ],
    },
    {
        "id": "demon_door", "category": "props",
        "path": "village_assets/props/demon_door_states.png",
        "mode": "grid", "rows": 2, "cols": 2,
        "names": [["dormant", "awake"], ["speaking", "open"]],
        # Two sets of subcrops here.
        #
        # 1. The brazier on its own: placements.json puts one at (4,22) and
        #    (9,22) flanking the door, and the props sheet has none (G08).
        # 2. The door WITHOUT its braziers. Each state sprite is 549x360 because
        #    it includes both braziers, and the door's footprint is only 4 tiles
        #    wide, so scaling the whole composite to fit leaves the arch about
        #    60px across - an unreadable grey slab in the forest. Cropping to
        #    just the arch lets the door itself fill those 4 tiles and read as
        #    the imposing thing it is meant to be. The braziers are drawn back
        #    in at their own listed tiles.
        "subcrops": {
            "awake": {"brazier": [0, 250, 105, 110],
                      "door_awake": [100, 0, 350, 360]},
            # the cold brazier, from the dormant state. Without it the braziers
            # flanking the door are always alight, and "the braziers light with
            # it" has nothing to land on.
            "dormant": {"brazier_cold": [0, 250, 105, 110],
                        "door_dormant": [100, 0, 350, 360]},
            "speaking": {"door_speaking": [100, 0, 350, 360]},
            "open": {"door_open": [100, 0, 350, 363]},
        },
    },
    {
        "id": "villagers", "category": "characters",
        "path": "village_assets/characters/villagers_sheet.png",
        # 26 rosters, not the manifest's claimed 30 - see ASSET_GAPS G04.
        "mode": "auto", "pad": 6, "min_area": 60,
        "names": [
            ["farmer", "basket_woman", "smith", "baker", "innkeeper"],
            ["angler", "elder_man", "elder_woman", "monk", "guard"],
            ["elf_woman", "elf_archer", "halfling_man", "halfling_baker", "shepherd"],
            ["grey_elder", "woodcutter", "herbalist", "scribe_woman", "water_carrier"],
            ["child_runner", "child_hoop", "child_sword", "child_cat",
             "child_toddler", "child_net"],
        ],
    },
    {
        "id": "buildings", "category": "buildings",
        "path": "village_assets/buildings/buildings_sheet.png",
        "mode": "auto", "pad": 6, "min_area": 200,
        "names": [
            ["cottage_small", "cottage_large", "chapel", "cottage_dark"],
            ["cottage_green", "forge", "watermill", "windmill"],
            ["hobbit_double"],
            ["hobbit_single", "bakery", "barn"],
        ],
        # The wheel is painted onto the watermill; placements.json also wants it
        # as its own prop standing in the stream at (47,24).
        "subcrops": {"watermill": {"water_wheel": [0, 60, 74, 190]}},
    },
    {
        "id": "dojo", "category": "buildings",
        "path": "village_assets/buildings/dojo_sheet.png",
        # No bbox merge: the training kit is painted inside the sand yard's
        # bounding box and the pine inside the koi pond's, so any overlap merge
        # fuses them and the dummy, rack and mat stop existing separately.
        "mode": "auto", "pad": 0, "min_area": 120, "merge": False,
        "names": [
            ["dojo_hall", "pagoda"],
            ["stone_wall", "torii_gate", "bamboo_fence"],
            ["sand_yard", "stone_lantern_a", "stone_lantern_b", "bamboo_cluster",
             "stone_lantern", "koi_garden", "banner", "temple_bell"],
        ],
        "subcrops": {
            # painted onto the sand, so these carry a little sand with them -
            # invisible in play because they sit on the sand-tiled dojo yard
            "sand_yard": {
                "practice_dummy": [40, 33, 80, 114],
                "weapon_rack": [157, 12, 136, 98],
                "training_mat": [308, 87, 92, 96],
            },
            # placements.json wants the pond, its bridge and the pine on three
            # separate tiles; at those tiles they reassemble the garden
            "koi_garden": {
                "koi_pond": [55, 96, 232, 97],
                "footbridge": [12, 40, 205, 112],
                "pine_twisted": [200, 0, 157, 193],
            },
        },
    },
    {
        "id": "fauna", "category": "fauna",
        "path": "village_assets/fauna/fauna_sheet.png",
        "mode": "auto", "pad": 6, "min_area": 60,
        "names": [
            ["sheep_graze", "sheep", "sheep_black_a", "sheep_black_b", "lamb", "lamb_b"],
            ["bull", "cow", "calf", "pig", "piglet"],
            ["hen_peck", "hen", "hen_white", "rooster", "chick", "chick_b", "chick_c"],
            ["dog_sit", "dog", "collie", "puppy", "cat", "cat_black"],
            ["horse", "donkey", "goat", "goose", "waterfowl_group"],
            ["rabbit", "hedgehog", "frog", "butterfly", "bee", "bee_b",
             "dragonfly", "fish_pond", "mouse"],
        ],
        # The mallard, its ducklings and the three perching birds are one merged
        # cell; components inside it split them, left to right.
        "splits": {"waterfowl_group": ["duck", "songbird", "duckling", "crow",
                                       "songbird_red"]},
        # The pond fish is painted on opaque blue water with weeds and bubbles,
        # and is nearly the same hue as the water, so it is lifted out by its
        # outline instead of by colour. See sheetkey.isolate_subject.
        # wall_max tuned by measurement: at 95 the fill leaked through the big
        # fish's outline and the largest surviving piece was the small orange
        # fish at the bottom. 135 closes the outline.
        "isolate": {"fish_pond": {"name": "fish", "wall_max": 135}},
    },
    {
        "id": "props", "category": "props",
        "path": "village_assets/props/props_sheet.png",
        "mode": "auto", "pad": 6, "min_area": 60,
        "names": [
            ["well", "market_stall_red", "market_stall_blue", "crate_apples",
             "sack_grain", "crate_cabbage", "sack", "crate_carrot", "crate",
             "crate_slat", "sack_b", "barrel", "barrel_b", "sack_c", "barrel_c"],
            ["hay_cart", "haystack", "woodpile", "chopping_block", "anvil",
             "bellows", "trough"],
            ["laundry_line", "flower_planter", "flower_planter_b", "flower_pot",
             "beehive", "beehive_b", "notice_board", "lantern_post",
             "lantern_post_b"],
            ["hanging_sign", "stone_wall", "fence_rail", "fence_picket",
             "stone_wall_gate", "fence_rail_b", "fence_picket_b",
             "fence_picket_c", "stone_wall_b", "garden_gate", "wooden_platform"],
            ["tree_stump", "cabbage_plot", "tree_stump_b", "carrot_plot",
             "boulder", "ladder", "boulder_b", "fishing_net", "pebbles",
             "pebbles_b", "basket", "wheelbarrow", "milk_pail", "bucket_water",
             "bench", "bench_low", "bench_b", "bench_low_b"],
            ["wildflowers", "mushrooms", "bush_flowering", "bush", "mushrooms_b",
             "grass_tuft", "grass_tuft_b", "grass_tuft_c", "signpost",
             "gravestone", "gravestone_cross", "birdhouse", "scarecrow"],
        ],
    },
]


def _tight(fg, y0, x0, y1, x1):
    """Bounding box of foreground inside a rect, or None if it is empty."""
    y0, x0 = max(0, y0), max(0, x0)
    y1 = min(fg.shape[0] - 1, y1)
    x1 = min(fg.shape[1] - 1, x1)
    if y1 < y0 or x1 < x0:
        return None
    sub = fg[y0:y1 + 1, x0:x1 + 1]
    if not sub.any():
        return None
    ys, xs = np.nonzero(sub)
    return (y0 + int(ys.min()), x0 + int(xs.min()),
            y0 + int(ys.max()), x0 + int(xs.max()))


def _gap_rows(fg, y0, x0, y1, x1, n):
    """Cut a region into n horizontal bands.

    Used where sprites in a region touch each other horizontally, so no column
    gutter exists to cut on. A fully-empty row is not available either: on the
    character sheets the oversized hero pose spans the whole region height, so
    every row has something in it. Instead cut at the n-1 rows of lowest
    occupancy, keeping cuts away from the edges and from each other."""
    if n <= 1:
        return [(y0, y1)]
    occ = fg[y0:y1 + 1, x0:x1 + 1].sum(axis=1).astype(float)
    h = len(occ)
    margin = max(1, int(h * 0.18))
    min_sep = max(1, int(h * 0.18))
    order = sorted(range(margin, h - margin), key=lambda i: occ[i])
    cuts = []
    for i in order:
        if len(cuts) >= n - 1:
            break
        if all(abs(i - c) >= min_sep for c in cuts):
            cuts.append(i)
    cuts = sorted(y0 + c for c in cuts)
    bounds = []
    prev = y0
    for c in cuts:
        bounds.append((prev, c))
        prev = c + 1
    bounds.append((prev, y1))
    return bounds


def _boxes(fg, spec):
    boxes = sk.components(fg, min_area=spec.get("min_area", 60))
    if spec.get("merge", True):
        boxes = sk.merge_boxes(boxes, pad=spec.get("pad", 6))
    return boxes


def cells_bands(fg, spec, tol=40):
    """Cluster components into bands by top edge, then sort each left to right.
    A band spec may force an even column split of the band's x-extent."""
    boxes = sorted(_boxes(fg, spec), key=lambda b: b[0])
    bands = []
    for b in boxes:
        if bands and b[0] - bands[-1][0] <= tol:
            bands[-1][1].append(b)
        else:
            bands.append((b[0], [b]))
    bands = [sorted(g, key=lambda x: x[1]) for _, g in bands]

    out = []
    for bi, band in enumerate(bands):
        want = spec["bands"][bi] if bi < len(spec["bands"]) else {}
        cols = want.get("cols")
        if cols and len(band) != cols:
            # Forced split. The sprites here touch each other so no gutter
            # exists to cut on horizontally: columns are split evenly, while
            # rows - which are cleanly separated - are cut at the widest empty
            # rows in the region.
            x0 = min(b[1] for b in band)
            x1 = max(b[3] for b in band)
            y0 = min(b[0] for b in band)
            y1 = max(b[2] for b in band)
            span = x1 - x0 + 1
            for (by0, by1) in _gap_rows(fg, y0, x0, y1, x1, want.get("split_rows", 1)):
                row = []
                for c in range(cols):
                    cx0 = x0 + c * span // cols
                    cx1 = x0 + (c + 1) * span // cols - 1
                    t = _tight(fg, by0, cx0, by1, cx1)
                    if t:
                        row.append([t[0], t[1], t[2], t[3],
                                    int(fg[t[0]:t[2] + 1, t[1]:t[3] + 1].sum())])
                out.append(row)
        else:
            out.append(band)
    return out


def cells_grid(fg, rows, cols):
    h, w = fg.shape
    out = []
    for r in range(rows):
        row = []
        y0, y1 = r * h // rows, (r + 1) * h // rows - 1
        for c in range(cols):
            x0, x1 = c * w // cols, (c + 1) * w // cols - 1
            t = _tight(fg, y0, x0, y1, x1)
            if t:
                row.append([t[0], t[1], t[2], t[3],
                            int(fg[t[0]:t[2] + 1, t[1]:t[3] + 1].sum())])
        out.append(row)
    return out


def band_names(spec, ri, ci):
    """`bands` entries whose names are a list of lists expand to that many
    output rows, so flatten the declared name rows before indexing."""
    flat = []
    for b in spec["bands"]:
        names = b.get("names", [])
        if names and isinstance(names[0], list):
            flat.extend(names)
        else:
            flat.append(names)
    try:
        return flat[ri][ci]
    except (IndexError, TypeError):
        return None


def table_names(spec, ri, ci):
    try:
        return spec["names"][ri][ci]
    except (KeyError, IndexError, TypeError):
        return None


def slice_sheet(spec, report=False):
    path = os.path.join(ROOT, spec["path"])
    rgb, bg = sk.background(path, erode=1)
    fg = ~bg
    mode = spec["mode"]
    if mode == "bands":
        rows = cells_bands(fg, spec)
        namer = band_names
    elif mode == "grid":
        rows = cells_grid(fg, spec["rows"], spec["cols"])
        namer = table_names
    else:
        boxes = _boxes(fg, spec)
        rows = sk.rows_of(boxes)
        namer = table_names

    outdir = os.path.join(OUT, spec["id"])
    os.makedirs(outdir, exist_ok=True)
    rgba = np.dstack([rgb.astype(np.uint8), np.where(bg, 0, 255).astype(np.uint8)])
    entries = []

    def emit(name, x0, y0, x1, y1, ri, ci, opaque, origin=None):
        Image.fromarray(rgba[y0:y1 + 1, x0:x1 + 1]).save(
            os.path.join(outdir, name + ".png"))
        w, h = int(x1 - x0 + 1), int(y1 - y0 + 1)
        e = {"name": name, "row": ri, "col": ci,
             "file": "%s/%s.png" % (spec["id"], name),
             "crop": [int(x0), int(y0), w, h],
             "baseline": [w // 2, h],
             "opaque_px": int(opaque)}
        if origin:
            e["derived_from"] = origin
        entries.append(e)

    subcrops = spec.get("subcrops", {})
    splits = spec.get("splits", {})
    for ri, row in enumerate(rows):
        for ci, box in enumerate(row):
            y0, x0, y1, x1 = box[0], box[1], box[2], box[3]
            name = namer(spec, ri, ci) or "r%02dc%02d" % (ri, ci)
            emit(name, x0, y0, x1, y1, ri, ci, box[4])

            for sub in sorted(subcrops.get(name, {})):
                rx, ry, rw, rh = subcrops[name][sub]
                t = _tight(fg, y0 + ry, x0 + rx,
                           min(y0 + ry + rh - 1, y1), min(x0 + rx + rw - 1, x1))
                if t:
                    emit(sub, t[1], t[0], t[3], t[2], ri, ci,
                         int(fg[t[0]:t[2] + 1, t[1]:t[3] + 1].sum()), origin=name)

            iso = spec.get("isolate", {}).get(name)
            if iso:
                keep = sk.isolate_subject(rgb, y0, x0, y1, x1,
                                          wall_max=iso.get("wall_max", 90))
                if keep is not None:
                    ys, xs = np.nonzero(keep)
                    ky0, ky1 = int(ys.min()), int(ys.max())
                    kx0, kx1 = int(xs.min()), int(xs.max())
                    sub = np.zeros((ky1 - ky0 + 1, kx1 - kx0 + 1, 4),
                                   dtype=np.uint8)
                    src = rgb[y0 + ky0:y0 + ky1 + 1, x0 + kx0:x0 + kx1 + 1]
                    m = keep[ky0:ky1 + 1, kx0:kx1 + 1]
                    sub[:, :, :3] = src.astype(np.uint8)
                    sub[:, :, 3] = np.where(m, 255, 0).astype(np.uint8)
                    sub[:, :, :3][~m] = 0
                    iname = iso.get("name", name + "_isolated")
                    Image.fromarray(sub).save(
                        os.path.join(outdir, iname + ".png"))
                    entries.append({
                        "name": iname, "row": ri, "col": ci,
                        "file": "%s/%s.png" % (spec["id"], iname),
                        "crop": [int(x0 + kx0), int(y0 + ky0),
                                 int(kx1 - kx0 + 1), int(ky1 - ky0 + 1)],
                        "baseline": [(kx1 - kx0 + 1) // 2, ky1 - ky0 + 1],
                        "opaque_px": int(m.sum()),
                        "derived_from": name,
                    })

            if name in splits:
                parts = sk.components(fg[y0:y1 + 1, x0:x1 + 1], min_area=40)
                parts.sort(key=lambda b: (b[1], b[0]))
                for pn, pb in zip(splits[name], parts):
                    emit(pn, x0 + pb[1], y0 + pb[0], x0 + pb[3], y0 + pb[2],
                         ri, ci, pb[4], origin=name)

    index = {
        "sheet": spec["id"], "source": spec["path"], "mode": mode,
        "rows": [len(r) for r in rows], "count": len(entries),
        "key": {"predicate": "R>110 and B>110 and G<R-35 and G<B-35",
                "erode_px": 1,
                "note": "baked purple shadow ellipses and dark grid lines fall "
                        "inside the same predicate and go with the key"},
        "cells": entries,
    }
    with open(os.path.join(outdir, "index.json"), "w") as f:
        json.dump(index, f, indent=1)
    if report:
        print("%-14s %-6s %3d cells  rows=%s" % (
            spec["id"], mode, len(entries), [len(r) for r in rows]))
    return index


def main():
    report = "--report" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    all_idx = {}
    for spec in SHEETS:
        idx = slice_sheet(spec, report=report)
        all_idx[spec["id"]] = {"count": idx["count"], "rows": idx["rows"],
                               "category": spec["category"]}
    with open(os.path.join(OUT, "index.json"), "w") as f:
        json.dump({"sheets": all_idx}, f, indent=1)
    print("sliced %d sheets -> %s" % (len(SHEETS), OUT))


if __name__ == "__main__":
    main()
