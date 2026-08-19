"""One-off migration: add the business gorilla to data/placements.json, standing
on the demon door's island.

Requested addition, so like the door move it overrides Ground Rule 5. Kept as a
script for the same reasons: auditable, re-runnable, and it validates its own
work before writing.

He goes at (48,40) - the island's front shelf, two tiles east of the door's
approach tile at (46,40). That spacing matters: the interact system picks the
nearest candidate, so standing on the approach tile you get the door, and
standing beside him you get him. Neither swallows the other.

Usage:  python tools/add_gorilla.py [--dry-run]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE = (48, 40)
ENTRY = {
    "id": "business_gorilla",
    "asset": "business_gorilla",
    "tile_x": TILE[0],
    "tile_y": TILE[1],
    "note": "the demon door's island, east of the approach tile; holds position",
}


def main():
    dry = "--dry-run" in sys.argv
    tp = os.path.join(ROOT, "data", "terrain.json")
    pp = os.path.join(ROOT, "data", "placements.json")
    terrain = json.load(open(tp))
    places = json.load(open(pp))
    ground = terrain["ground"]
    x, y = TILE

    fails = []
    if ground[y][x] != "k":
        fails.append("(%d,%d) is %r, not the island's rock" % (x, y, ground[y][x]))

    door = [b for b in places["buildings"] if b["id"] == "demon_door"]
    if not door:
        fails.append("no demon_door in placements")
    else:
        b = door[0]
        if b["x0"] <= x <= b["x1"] and b["y0"] <= y <= b["y1"]:
            fails.append("(%d,%d) is inside the door's own footprint" % (x, y))
        dx, dy = b["door"]
        if (x, y) == (dx, dy):
            fails.append("standing on the door's approach tile")
        if abs(x - dx) + abs(y - dy) < 2:
            fails.append("too close to the approach tile to be separable")

    for p in places["props"]:
        if p["tile_x"] == x and p["tile_y"] == y:
            fails.append("prop %s already occupies (%d,%d)" % (p["id"], x, y))
    for f in places["fauna"]:
        if f["tile_x"] == x and f["tile_y"] == y:
            fails.append("fauna %s already occupies (%d,%d)" % (f["id"], x, y))
    for c in places["characters"]:
        if c["id"] == ENTRY["id"]:
            print("business_gorilla already present - nothing to do")
            return 0
        if c["tile_x"] == x and c["tile_y"] == y:
            fails.append("character %s already occupies (%d,%d)" % (c["id"], x, y))

    if fails:
        for f in fails:
            print("  FAIL %s" % f)
        print("aborted, nothing written")
        return 1

    places["characters"].append(ENTRY)
    print("placed business_gorilla at (%d,%d) on the island's rock" % (x, y))
    print("  %d characters now" % len(places["characters"]))
    if dry:
        print("--dry-run: nothing written")
        return 0
    json.dump(places, open(pp, "w"), indent=1)
    print("wrote data/placements.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
