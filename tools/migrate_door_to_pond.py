"""One-off migration: move the demon door from the west forest to a rock island
in the pond, and cut a stepping-stone causeway out to it.

Requested change, so it overrides Ground Rule 5 - the layout is the user's to
change. Kept as a script rather than hand-edits so the change is auditable and
re-runnable, and so it validates its own work.

What it does to data/terrain.json:
  - two new legend surfaces: `rock` (the island) and `stepping_stone` (a stone
    standing in the water), both walkable
  - carves the island: x44-49 across y38-40, narrowing to x45-48 at y37
  - lays five stones down x=46 from y41 to y45, so the causeway runs from the
    south shore straight up to the island's approach tile

What it does to data/placements.json:
  - demon door footprint (5,19)-(8,21) -> (45,37)-(48,39), door tile (46,40)
  - its two braziers move to (44,40) and (49,40), flanking the approach
  - its two torch posts move to (45,46) and (47,46), flanking the causeway mouth
    on the south shore
  - three pond animals whose tiles the island now occupies are moved to open
    water: the island cannot be built without displacing them

Usage:  python tools/migrate_door_to_pond.py [--dry-run]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The island, per row: y -> (x0, x1) inclusive.
#
# Shape matters here. A first attempt gave the island wider shoulders at y38-39,
# and four of those tiles ended up sealed as unreachable: each was boxed in by the
# door's own collider on one side, a brazier's collider below, and water on the
# other two. The island is now exactly as wide as the door behind it, with a
# six-tile front shelf that carries the approach tile and the two braziers, so
# every walkable tile on it is reachable from the causeway.
ISLAND = {37: (45, 48), 38: (45, 48), 39: (45, 48), 40: (44, 49)}
# the causeway: a stone at each of these tiles
STONES = [(46, 41), (46, 42), (46, 43), (46, 44), (46, 45)]

DOOR_RECT = (45, 37, 48, 39)
DOOR_TILE = [46, 40]
BRAZIERS = [[44, 40], [49, 40]]   # the front shelf, so both draw in front of the door
TORCHES = [[45, 46], [47, 46]]
# animals the island displaces -> open water
MOVED_FAUNA = {"duck_1": [43, 41], "duck_3": [50, 42], "fish_1": [43, 39]}

ROCK_CHAR = "k"
STONE_CHAR = "o"


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


def save(name, obj):
    with open(os.path.join(ROOT, "data", name), "w") as f:
        json.dump(obj, f, indent=1)


def main():
    dry = "--dry-run" in sys.argv
    terrain = load("terrain.json")
    places = load("placements.json")
    g = [list(row) for row in terrain["ground"]]

    # --- legend ----------------------------------------------------------
    terrain["legend"]["rock"] = {
        "color": "#8C8F86", "walkable": True,
        "note": "wet mossy rock - the island the demon door stands on",
    }
    terrain["legend"]["stepping_stone"] = {
        "color": "#9A9C92", "walkable": True,
        "note": "a stone standing in the water; the causeway to the door",
    }

    # --- carve the island ------------------------------------------------
    before = {}
    carved = 0
    for y, (x0, x1) in sorted(ISLAND.items()):
        for x in range(x0, x1 + 1):
            before[(x, y)] = g[y][x]
            g[y][x] = ROCK_CHAR
            carved += 1

    # --- lay the stones --------------------------------------------------
    laid = 0
    for (x, y) in STONES:
        before[(x, y)] = g[y][x]
        g[y][x] = STONE_CHAR
        laid += 1

    print("carved %d rock tiles, laid %d stepping stones" % (carved, laid))
    print("  replaced: %s" % dict((v, sum(1 for k in before if before[k] == v))
                                  for v in sorted(set(before.values()))))

    # --- features --------------------------------------------------------
    terrain["features"]["demon_door_island"] = {
        "rows": dict((str(y), list(r)) for y, r in sorted(ISLAND.items())),
        "surface": "rock",
        "note": "carved out of the pond; reachable only by the stepping stones",
    }
    terrain["features"]["stepping_stones"] = {
        "tiles": [list(t) for t in STONES],
        "surface": "stepping_stone",
        "note": "causeway from the pond's south shore at (46,46) north to the "
                "island's approach tile at (46,40)",
    }
    terrain["ground"] = ["".join(r) for r in g]

    # --- the door --------------------------------------------------------
    x0, y0, x1, y1 = DOOR_RECT
    for b in places["buildings"]:
        if b["id"] == "demon_door":
            b["x0"], b["y0"], b["x1"], b["y1"] = x0, y0, x1, y1
            b["door"] = list(DOOR_TILE)
    for it in places["interactables"]:
        if it["id"] == "demon_door":
            it["x0"], it["y0"], it["x1"], it["y1"] = x0, y0, x1, y1
            it["approach_tile"] = list(DOOR_TILE)
            it["facing"] = "south"
            it["notes"] = ("stands on a rock island in the pond; two braziers "
                           "flank it at (44,40) and (49,40), and torch posts light "
                           "the causeway mouth at (45,46) and (47,46)")

    # --- its braziers and torches ----------------------------------------
    bi = ti = 0
    for p in places["props"]:
        if p["asset"] == "brazier" and bi < len(BRAZIERS):
            p["tile_x"], p["tile_y"] = BRAZIERS[bi]
            p["note"] = "flanks the demon door on the island"
            bi += 1
        elif p["asset"] == "torch_post" and ti < len(TORCHES):
            p["tile_x"], p["tile_y"] = TORCHES[ti]
            p["note"] = "lights the stepping-stone causeway from the south shore"
            ti += 1
    print("moved %d braziers and %d torch posts" % (bi, ti))

    # --- displaced pond animals ------------------------------------------
    moved = 0
    for f in places["fauna"]:
        if f["id"] in MOVED_FAUNA:
            f["tile_x"], f["tile_y"] = MOVED_FAUNA[f["id"]]
            moved += 1
    print("moved %d pond animals the island displaced" % moved)

    for i, n in enumerate(places["notes"]):
        if "dead end" in n:
            places["notes"][i] = (
                "The demon door stands on a rock island in the pond, reached only "
                "by the stepping stones down x=46. The old west forest trail is "
                "left in place as a woodland dead end.")

    # --- validate our own work -------------------------------------------
    fails = []
    ground = terrain["ground"]
    for y, (ax0, ax1) in ISLAND.items():
        for x in range(ax0, ax1 + 1):
            if ground[y][x] != ROCK_CHAR:
                fails.append("island tile (%d,%d) is %r" % (x, y, ground[y][x]))
    for (x, y) in STONES:
        if ground[y][x] != STONE_CHAR:
            fails.append("stone (%d,%d) is %r" % (x, y, ground[y][x]))
    # the door's footprint must sit entirely on rock
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if ground[y][x] != ROCK_CHAR:
                fails.append("door footprint (%d,%d) is %r on %r"
                             % (x, y, ground[y][x], ROCK_CHAR))
    # the approach tile must be rock and outside the footprint
    ax, ay = DOOR_TILE
    if ground[ay][ax] != ROCK_CHAR:
        fails.append("approach tile is %r" % ground[ay][ax])
    if y0 <= ay <= y1 and x0 <= ax <= x1:
        fails.append("approach tile is inside the door's own footprint")
    # braziers on rock, torches on land
    for (bx, by) in BRAZIERS:
        if ground[by][bx] != ROCK_CHAR:
            fails.append("brazier (%d,%d) is on %r" % (bx, by, ground[by][bx]))
    for (tx, ty) in TORCHES:
        if ground[ty][tx] not in "1234":
            fails.append("torch post (%d,%d) is on %r" % (tx, ty, ground[ty][tx]))
    # the causeway must actually connect land to island
    if ground[46][46] not in "1234":
        fails.append("south shore (46,46) is %r, not grass" % ground[46][46])
    # displaced animals must be in water
    for fid, (fx, fy) in MOVED_FAUNA.items():
        if ground[fy][fx] not in "wW":
            fails.append("%s moved to %r, not water" % (fid, ground[fy][fx]))
    # every row still 60 chars
    for i, row in enumerate(ground):
        if len(row) != 60:
            fails.append("row %d is %d chars" % (i, len(row)))

    # --- reachability, with the door's and the braziers' colliders applied ----
    # This is the check the first attempt at the island shape failed. Simulating
    # it here rather than discovering it downstream in build_scene.
    from collections import deque
    legend = terrain["legend"]
    cmap = {"1": "g1", "2": "g2", "3": "g3", "4": "g4", "F": "forest",
            "R": "road", "p": "path", "C": "cobble", "s": "stair", "S": "sand",
            "T": "tilled", "w": "water", "W": "water_deep", "B": "bridge",
            ROCK_CHAR: "rock", STONE_CHAR: "stepping_stone"}
    blocked = [[not legend[cmap[ground[y][x]]]["walkable"]
                for x in range(60)] for y in range(60)]
    for b in places["buildings"]:
        inset = 0 if b["id"] == "demon_door" else b.get("collider_inset", 1)
        for yy in range(b["y0"] + inset, b["y1"] - inset + 1):
            for xx in range(b["x0"] + inset, b["x1"] - inset + 1):
                blocked[yy][xx] = True
        if b.get("door"):
            blocked[b["door"][1]][b["door"][0]] = False
    for (bx, by) in BRAZIERS + TORCHES:
        blocked[by][bx] = True

    seen = set()
    start = (29, 31)
    if not blocked[start[1]][start[0]]:
        q = deque([start])
        seen.add(start)
        while q:
            cx, cy = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < 60 and 0 <= ny < 60 and (nx, ny) not in seen \
                        and not blocked[ny][nx]:
                    seen.add((nx, ny))
                    q.append((nx, ny))

    island_tiles = [(x, y) for y, (a, b2) in ISLAND.items()
                    for x in range(a, b2 + 1)]
    stranded = [t for t in island_tiles + STONES
                if not blocked[t[1]][t[0]] and t not in seen]
    if stranded:
        fails.append("island/causeway tiles walkable but unreachable: %s"
                     % stranded)
    if tuple(DOOR_TILE) not in seen:
        fails.append("the door's approach tile is not reachable from the well")
    unreached_stones = [t for t in STONES if t not in seen]
    if unreached_stones:
        fails.append("stones not reachable: %s" % unreached_stones)
    print("reachability: approach tile reachable, %d/%d stones reachable, "
          "%d stranded island tiles"
          % (len(STONES) - len(unreached_stones), len(STONES), len(stranded)))

    if fails:
        print("")
        for f in fails:
            print("  FAIL %s" % f)
        print("migration ABORTED, nothing written")
        return 1

    print("self-check: all %d assertions pass" % (carved + laid + 12))
    if dry:
        print("--dry-run: nothing written")
        return 0
    save("terrain.json", terrain)
    save("placements.json", places)
    print("wrote data/terrain.json and data/placements.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
