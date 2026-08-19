"""Merge data/terrain.json + data/placements.json into data/scene.json.

Ground Rule 5: the layout is supplied, not invented. Nothing here decides where
anything goes - it only joins the two supplied files into the one file the game
reads, resolves each placement's abstract asset name to a real sliced sprite,
and derives the collision grid. If a coordinate in scene.json disagrees with the
supplied data, that is a bug in this script, and tools/validate_scene.py is what
catches it.

Usage:  python tools/build_scene.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scaling

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# terrain.json's ground grid is characters; its legend is keyed by name.
CHAR_TO_SURFACE = {
    "1": "g1", "2": "g2", "3": "g3", "4": "g4",
    "F": "forest", "R": "road", "p": "path", "C": "cobble",
    "s": "stair", "S": "sand", "T": "tilled",
    "w": "water", "W": "water_deep", "B": "bridge",
    # added when the demon door moved to the pond: the rock island it stands on
    # and the stepping stones that are the only way out to it
    "k": "rock", "o": "stepping_stone",
}

# Which sliced sprite each placements.json asset name resolves to. The
# placements file names assets abstractly ("cottage" six times over); the sheets
# have four distinct cottages, so the variety is assigned here, per building id,
# and stays stable between runs because it is written into scene.json.
BUILDING_SPRITE = {
    "chapel": "buildings/chapel",
    "graveyard": None,               # a fenced yard, not a structure
    "cottage_nw_1": "buildings/cottage_small",
    "cottage_nw_2": "buildings/cottage_dark",
    "cottage_ne_1": "buildings/cottage_green",
    "cottage_ne_2": "buildings/cottage_small",
    "cottage_s_1": "buildings/cottage_dark",
    "cottage_s_2": "buildings/cottage_green",
    "bakery": "buildings/bakery",
    "inn": "buildings/cottage_large",   # no dedicated inn on the sheet: G05
    "forge": "buildings/forge",
    "watermill": "buildings/watermill",
    "windmill": "buildings/windmill",
    "hobbit_hole_1": "buildings/hobbit_single",
    "hobbit_hole_2": "buildings/hobbit_single",
    "hobbit_hole_3": "buildings/hobbit_single",
    "barn": "buildings/barn",
    "dojo_hall": "dojo/dojo_hall",
    "dojo_pagoda": "dojo/pagoda",
    "demon_door": "demon_door/door_dormant",
}

# props / fauna whose placements name differs from the sliced sprite name, or
# which have several interchangeable variants to cycle for visual variety
PROP_SPRITE = {
    "market_stall": ["props/market_stall_red", "props/market_stall_blue"],
    "crate": ["props/crate", "props/crate_slat", "props/crate_apples",
              "props/crate_cabbage", "props/crate_carrot"],
    "barrel": ["props/barrel", "props/barrel_b", "props/barrel_c"],
    "bench": ["props/bench", "props/bench_b", "props/bench_low"],
    "lantern_post": ["props/lantern_post", "props/lantern_post_b"],
    "torch_post": ["props/lantern_post"],       # no torch post on the sheet: G06
    "flower_planter": ["props/flower_planter", "props/flower_planter_b",
                       "props/flower_pot"],
    "beehive": ["props/beehive", "props/beehive_b"],
    "boulder": ["props/boulder", "props/boulder_b", "props/pebbles",
                "props/pebbles_b"],
    "tree_stump": ["props/tree_stump", "props/tree_stump_b"],
    "wildflowers": ["props/wildflowers", "props/bush_flowering"],
    "mushrooms": ["props/mushrooms", "props/mushrooms_b"],
    "gravestone": ["props/gravestone", "props/gravestone_cross"],
    "trough": ["props/trough"],
    "milk_pail": ["props/milk_pail"],
    "brazier": ["demon_door/brazier"],
    "water_wheel": ["buildings/water_wheel"],
    "koi_pond": ["dojo/koi_pond"],
    "footbridge": ["dojo/footbridge"],
    "pine_twisted": ["dojo/pine_twisted"],
    "bamboo_cluster": ["dojo/bamboo_cluster"],
    "stone_lantern": ["dojo/stone_lantern", "dojo/stone_lantern_a"],
    "torii_gate": ["dojo/torii_gate"],
    "temple_bell": ["dojo/temple_bell"],
    "practice_dummy": ["dojo/practice_dummy"],
    "weapon_rack": ["dojo/weapon_rack"],
    "training_mat": ["dojo/training_mat"],
}

FAUNA_SPRITE = {
    "sheep": ["fauna/sheep", "fauna/sheep_graze", "fauna/sheep_black_a",
              "fauna/sheep_black_b"],
    "lamb": ["fauna/lamb", "fauna/lamb_b"],
    "cow": ["fauna/cow", "fauna/bull", "fauna/calf"],
    "pig": ["fauna/pig", "fauna/piglet"],
    "hen": ["fauna/hen", "fauna/hen_peck", "fauna/hen_white"],
    "rooster": ["fauna/rooster"],
    "dog": ["fauna/dog", "fauna/dog_sit", "fauna/collie", "fauna/puppy"],
    "cat": ["fauna/cat", "fauna/cat_black"],
    "duck": ["fauna/duck", "fauna/duckling"],
    "fish": ["fauna/fish"],
    "songbird": ["fauna/songbird", "fauna/songbird_red", "fauna/crow"],
    "butterfly": ["fauna/butterfly"],
}

CHARACTER_SPRITE = {
    "player": "player/idle_front_0",
    "wizard": "wizard/idle_front_0",
    "dojo_master_abbot": "dojo_masters/abbot_idle",
    "dojo_master_scribe": "dojo_masters/scribe_idle",
    "dojo_master_wild_one": "dojo_masters/wild_one_idle",
    "dojo_master_chef": "dojo_masters/chef_idle",
    "business_gorilla": "gorilla/idle_0",
}

# Props you cannot walk through. Everything not listed here is ground dressing
# the player walks over - wildflowers, mushrooms, pebbles, grass tufts - or
# something you are meant to pass through, like the torii gate, the garden gates
# and the footbridge.
SOLID_PROPS = {
    "well", "market_stall", "notice_board", "anvil", "bellows", "hay_cart",
    "haystack", "woodpile", "trough", "beehive", "koi_pond", "temple_bell",
    "practice_dummy", "weapon_rack", "boulder", "scarecrow", "chopping_block",
    "wheelbarrow", "brazier", "lantern_post", "torch_post", "signpost",
    "stone_lantern", "bamboo_cluster", "pine_twisted", "gravestone",
    "cabbage_plot", "carrot_plot", "flower_planter", "barrel", "crate",
    "tree_stump", "laundry_line", "ladder", "bench", "milk_pail", "birdhouse",
}
# props that occupy more than their own tile
PROP_SPAN = {"well": (2, 2), "market_stall": (2, 1), "hay_cart": (2, 1),
             "koi_pond": (3, 2), "laundry_line": (2, 1), "temple_bell": (2, 1),
             "haystack": (2, 1), "weapon_rack": (2, 1), "notice_board": (2, 1)}

# 2-frame animation pairs the fauna sheet supplies outright
FAUNA_FRAMES = {
    "fauna/sheep": ["fauna/sheep", "fauna/sheep_graze"],
    "fauna/sheep_black_a": ["fauna/sheep_black_a", "fauna/sheep_black_b"],
    "fauna/hen": ["fauna/hen", "fauna/hen_peck"],
    "fauna/dog": ["fauna/dog", "fauna/dog_sit"],
}


def pick(variants, seed):
    """Deterministic variant choice, so the town looks the same every run."""
    return variants[seed % len(variants)]


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


def sprite_index():
    """name -> {w, h, file} for every sliced sprite, keyed 'sheet/name'."""
    out = {}
    root = os.path.join(ROOT, "sliced")
    if not os.path.isdir(root):
        return out
    for sheet in sorted(os.listdir(root)):
        p = os.path.join(root, sheet, "index.json")
        if not os.path.isfile(p):
            continue
        idx = json.load(open(p))
        for c in idx["cells"]:
            out["%s/%s" % (sheet, c["name"])] = {
                "file": c["file"], "w": c["crop"][2], "h": c["crop"][3],
                "baseline": c["baseline"],
            }
    return out


def target_size(key, sprites, scales, category, footprint=None):
    """Pixel size a sprite is drawn at. Delegates to tools/scaling so the game
    and the art pipeline can never disagree about a sprite's size."""
    sp = sprites.get(key)
    if not sp:
        return None
    sheet, name = key.split("/", 1)
    rule = scaling.rule_for(sheet, name, scales, footprint)
    return list(scaling.size_for(sp["w"], sp["h"], rule))


def build():
    terrain = load("terrain.json")
    placements = load("placements.json")
    sprites = sprite_index()
    with open(os.path.join(ROOT, "style", "asset_scales.json")) as f:
        scales = json.load(f)

    meta = dict(terrain["metadata"])
    meta["layers"] = placements["metadata"]["layers"]
    meta["char_map"] = CHAR_TO_SURFACE
    W, H = meta["map_w"], meta["map_h"]

    ground = terrain["ground"]
    legend = terrain["legend"]

    # ---- collision grid from the terrain legend ---------------------------
    # True = blocked. Terrain first, then building colliders on top.
    blocked = [[False] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            surf = CHAR_TO_SURFACE[ground[y][x]]
            if not legend[surf]["walkable"]:
                blocked[y][x] = True

    out = []
    warnings = []

    def add(entry):
        out.append(entry)

    # ---- buildings -------------------------------------------------------
    for i, b in enumerate(placements["buildings"]):
        key = BUILDING_SPRITE.get(b["id"])
        fw = b["x1"] - b["x0"] + 1
        fh = b["y1"] - b["y0"] + 1
        inset = b.get("collider_inset", 1)
        if b["id"] == "graveyard":
            collider = None          # a fenced yard, walkable inside
        elif b["id"] == "demon_door":
            collider = [b["x0"], b["y0"], b["x1"], b["y1"]]   # full footprint
        else:
            collider = [b["x0"] + inset, b["y0"] + inset,
                        b["x1"] - inset, b["y1"] - inset]
        if collider:
            for y in range(collider[1], collider[3] + 1):
                for x in range(collider[0], collider[2] + 1):
                    if 0 <= x < W and 0 <= y < H:
                        blocked[y][x] = True
        # a door tile must stay walkable even if the inset maths clipped it
        if b.get("door"):
            dx, dy = b["door"]
            blocked[dy][dx] = False
        size = target_size(key, sprites, scales, "buildings", (fw, fh)) if key else None
        if key and key not in sprites:
            warnings.append("building %s: missing sprite %s" % (b["id"], key))
        add({
            "id": b["id"], "kind": "building", "asset": b["asset"],
            "sprite": key, "path": sprites.get(key, {}).get("file"),
            # anchor: bottom-centre of the footprint, so the sprite's baseline
            # lands on the front wall and the roof rises above the collider
            "tile_x": (b["x0"] + b["x1"]) / 2.0, "tile_y": b["y1"] + 1,
            "footprint": [b["x0"], b["y0"], b["x1"], b["y1"]],
            "door": b.get("door"), "collider": collider,
            "size": size, "layer": b.get("layer", "building"),
            "interact": b["id"] if b["id"] == "demon_door" else None,
        })

    # ---- pens ------------------------------------------------------------
    for name, r in sorted(placements["pens"].items()):
        add({"id": name, "kind": "pen", "asset": "pen",
             "rect": [r["x0"], r["y0"], r["x1"], r["y1"]],
             "fence": "fence_rail" if "pasture" in name or "paddock" in name
                      else "fence_picket",
             "layer": "decor", "collider": None, "interact": None})

    # ---- props -----------------------------------------------------------
    for i, p in enumerate(placements["props"]):
        variants = PROP_SPRITE.get(p["asset"], ["props/" + p["asset"]])
        key = pick(variants, i)
        if key not in sprites:
            warnings.append("prop %s: missing sprite %s" % (p["id"], key))
            continue
        collider = None
        if p["asset"] in SOLID_PROPS:
            spanx, spany = PROP_SPAN.get(p["asset"], (1, 1))
            collider = [p["tile_x"], p["tile_y"],
                        p["tile_x"] + spanx - 1, p["tile_y"] + spany - 1]
        add({"id": p["id"], "kind": "prop", "asset": p["asset"],
             "sprite": key, "path": sprites[key]["file"],
             "tile_x": p["tile_x"], "tile_y": p["tile_y"],
             "size": target_size(key, sprites, scales, "props"),
             "note": p.get("note", ""), "layer": "decor",
             "collider": collider,
             "interact": "well" if p["asset"] == "well" else None})

    # ---- fauna -----------------------------------------------------------
    # A handful of spawn tiles in the supplied data sit inside a collider - one
    # cat inside the inn. The tile stays recorded as `tile_x`/`tile_y` because
    # the layout is authoritative, and `spawn` carries the nearest walkable tile
    # the runtime should actually place it on. Behaviours that belong off the
    # walkable grid by design - swim, perch, flit - are left exactly where they
    # are. See DECISIONS D08.
    def nearest_walkable(x, y, limit=6):
        if not blocked[y][x]:
            return [x, y]
        for rad in range(1, limit + 1):
            best = None
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and not blocked[ny][nx]:
                        d = dx * dx + dy * dy
                        if best is None or d < best[0]:
                            best = (d, [nx, ny])
            if best:
                return best[1]
        return [x, y]

    for i, f in enumerate(placements["fauna"]):
        variants = FAUNA_SPRITE.get(f["asset"], ["fauna/" + f["asset"]])
        key = pick(variants, i)
        if key not in sprites:
            warnings.append("fauna %s: missing sprite %s" % (f["id"], key))
            continue
        add({"id": f["id"], "kind": "fauna", "asset": f["asset"],
             "sprite": key, "path": sprites[key]["file"],
             "frames": [sprites[k]["file"] for k in FAUNA_FRAMES.get(key, [key])
                        if k in sprites],
             "tile_x": f["tile_x"], "tile_y": f["tile_y"],
             "spawn": ([f["tile_x"], f["tile_y"]]
                       if f.get("behavior") in ("swim", "perch", "flit")
                       else nearest_walkable(f["tile_x"], f["tile_y"])),
             "size": target_size(key, sprites, scales, "fauna"),
             "pen": f.get("pen"), "behavior": f.get("behavior", "roam_paths"),
             "layer": "entity", "collider": None, "interact": None})

    # ---- named characters ------------------------------------------------
    for c in placements["characters"]:
        key = CHARACTER_SPRITE.get(c["asset"])
        if not key or key not in sprites:
            warnings.append("character %s: missing sprite %s" % (c["id"], key))
            continue
        base = c["asset"].replace("dojo_master_", "")
        add({"id": c["id"], "kind": "character", "asset": c["asset"],
             "sprite": key, "path": sprites[key]["file"],
             "tile_x": c["tile_x"], "tile_y": c["tile_y"],
             "spawn": nearest_walkable(c["tile_x"], c["tile_y"]),
             "size": target_size(key, sprites, scales, "characters"),
             "note": c.get("note", ""), "layer": "entity",
             "collider": None,
             "interact": None if c["id"] == "player_spawn" else c["id"]})

    # ---- interactables ---------------------------------------------------
    for it in placements["interactables"]:
        add({"id": "interact_" + it["id"], "kind": "interactable",
             "asset": it["asset"],
             "rect": [it["x0"], it["y0"], it["x1"], it["y1"]],
             "approach_tile": it["approach_tile"],
             "states": it["states"], "trigger": it.get("trigger", "interact"),
             "notes": it.get("notes", ""),
             "layer": it.get("layer", "decor"),
             "collider": None, "interact": it["id"]})

    # ---- prop colliders --------------------------------------------------
    # Applied after the buildings so a prop can never seal a doorway: any tile
    # that is a building's door, or directly in front of one, is left clear.
    door_guard = set()
    for b in placements["buildings"]:
        if b.get("door"):
            dx, dy = b["door"]
            for ddx in (-1, 0, 1):
                for ddy in (-1, 0, 1):
                    door_guard.add((dx + ddx, dy + ddy))
    prop_blocked = 0
    prop_skipped = []
    for e in out:
        if e["kind"] != "prop" or not e.get("collider"):
            continue
        cx0, cy0, cx1, cy1 = e["collider"]
        for y in range(cy0, cy1 + 1):
            for x in range(cx0, cx1 + 1):
                if not (0 <= x < W and 0 <= y < H):
                    continue
                if (x, y) in door_guard:
                    prop_skipped.append((e["id"], x, y))
                    continue
                if not blocked[y][x]:
                    blocked[y][x] = True
                    prop_blocked += 1

    # ---- seal unreachable canopy gaps ------------------------------------
    # The supplied grid leaves 28 single- or double-tile grass pockets inside
    # the 5-tile forest frame, fully ringed by F tiles. The legend calls grass
    # walkable, so they read as walkable-but-unreachable and break the
    # "every walkable tile is reachable from the well" invariant. They are gaps
    # in the canopy at the map border, not clearings anyone can reach, so they
    # are sealed here rather than the layout being re-planned (Ground Rule 5,
    # and DECISIONS D07). Not one character of terrain.json changes: only the
    # derived collision grid.
    from collections import deque as _deque
    wx = terrain["features"]["well"]["tile_x"]
    wy = terrain["features"]["well"]["tile_y"]
    start = (wx, wy + 2)
    seen = set()
    if not blocked[start[1]][start[0]]:
        q = _deque([start])
        seen.add(start)
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen \
                        and not blocked[ny][nx]:
                    seen.add((nx, ny))
                    q.append((nx, ny))
    sealed = []
    for y in range(H):
        for x in range(W):
            if not blocked[y][x] and (x, y) not in seen:
                blocked[y][x] = True
                sealed.append([x, y])

    # ---- re-resolve spawns against the FINAL collision grid ---------------
    # nearest_walkable() ran while entries were being built, before prop
    # colliders and the canopy seal existed, so a spawn could be left inside a
    # collider that appeared afterwards - the Scribe ended up inside the dojo
    # weapon rack. Redo them now that `blocked` is final.
    for e in out:
        if "spawn" not in e:
            continue
        if e.get("behavior") in ("swim", "perch", "flit"):
            continue
        e["spawn"] = nearest_walkable(int(e["tile_x"]), int(e["tile_y"]))

    scene = {
        "metadata": meta,
        "sealed_pockets": sealed,
        "legend": legend,
        "features": terrain["features"],
        "ground": ground,
        "blocked": ["".join("1" if v else "0" for v in row) for row in blocked],
        "placements": out,
        "source": {"terrain": "data/terrain.json",
                   "placements": "data/placements.json",
                   "note": "generated by tools/build_scene.py - do not hand-edit"},
    }
    with open(os.path.join(ROOT, "data", "scene.json"), "w") as f:
        json.dump(scene, f, indent=1)

    if prop_skipped:
        print("  %d prop collider tiles skipped to keep doorways clear"
              % len(prop_skipped))
    print("  %d tiles blocked by prop colliders" % prop_blocked)
    counts = {}
    for e in out:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    print("scene.json: %dx%d, %d placements %s" % (W, H, len(out), counts))
    for w in warnings:
        print("  WARN", w)
    return 0 if not warnings else 0


if __name__ == "__main__":
    sys.exit(build())
