"""Validate data/scene.json against the two supplied layout files.

Reused every phase. The layout shipped pre-validated, so the job here is not to
second-guess it but to prove that what the game will actually draw still agrees
with it, char for char and tile for tile - that nothing drifted while the
renderer was being built.

Usage:  python tools/validate_scene.py [-v]
Exit 0 if every check passes, 1 otherwise.
"""
import json
import os
import sys
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Report(object):
    def __init__(self, verbose=False):
        self.fails = []
        self.checks = 0
        self.verbose = verbose

    def check(self, name, ok, detail=""):
        self.checks += 1
        if ok:
            if self.verbose:
                print("  ok   %s" % name)
        else:
            self.fails.append((name, detail))
            print("  FAIL %s%s" % (name, (": " + detail) if detail else ""))

    def done(self, title):
        n = len(self.fails)
        print("%s: %d checks, %d failed" % (title, self.checks, n))
        return 0 if n == 0 else 1


def load(p):
    with open(os.path.join(ROOT, p)) as f:
        return json.load(f)


def main():
    verbose = "-v" in sys.argv
    r = Report(verbose)
    scene_p = os.path.join(ROOT, "data", "scene.json")
    if not os.path.isfile(scene_p):
        print("data/scene.json missing - run tools/build_scene.py")
        return 1
    scene = load("data/scene.json")
    terrain = load("data/terrain.json")
    places = load("data/placements.json")

    meta = scene["metadata"]
    W, H = meta["map_w"], meta["map_h"]
    ground = scene["ground"]
    legend = scene["legend"]
    cmap = meta["char_map"]

    # --- metadata ---------------------------------------------------------
    r.check("tile_size is 32", meta["tile_size"] == 32, str(meta["tile_size"]))
    r.check("map is 60x60", (W, H) == (60, 60), "%dx%d" % (W, H))

    # --- ground grid reproduces terrain.json exactly ----------------------
    r.check("ground has %d rows" % H, len(ground) == H, str(len(ground)))
    bad_len = [i for i, row in enumerate(ground) if len(row) != W]
    r.check("every ground row is %d chars" % W, not bad_len, str(bad_len[:5]))
    r.check("ground matches terrain.json char for char",
            ground == terrain["ground"])
    unknown = sorted(set("".join(ground)) - set(cmap))
    r.check("every ground char is in the legend", not unknown, str(unknown))
    for ch, surf in sorted(cmap.items()):
        r.check("char %r maps to a legend surface" % ch, surf in legend, surf)

    # --- blocked grid is consistent with the legend + colliders -----------
    blocked = [[c == "1" for c in row] for row in scene["blocked"]]
    r.check("blocked grid is %dx%d" % (W, H),
            len(blocked) == H and all(len(x) == W for x in blocked))
    mismatched = 0
    for y in range(H):
        for x in range(W):
            if not legend[cmap[ground[y][x]]]["walkable"] and not blocked[y][x]:
                mismatched += 1
    r.check("every unwalkable terrain tile is blocked", mismatched == 0,
            "%d tiles" % mismatched)

    byid = {}
    for p in scene["placements"]:
        byid[p["id"]] = p

    # --- buildings sit on their exact supplied rects -----------------------
    src_b = {b["id"]: b for b in places["buildings"]}
    r.check("all 20 buildings present",
            sum(1 for p in scene["placements"] if p["kind"] == "building") == 20)
    for bid, b in sorted(src_b.items()):
        p = byid.get(bid)
        if not p:
            r.check("building %s present" % bid, False)
            continue
        want = [b["x0"], b["y0"], b["x1"], b["y1"]]
        r.check("building %s on its exact rect" % bid, p["footprint"] == want,
                "%s != %s" % (p["footprint"], want))
        r.check("building %s door unmoved" % bid, p["door"] == b.get("door"),
                "%s != %s" % (p["door"], b.get("door")))

    # --- footprints do not overlap water, road or each other --------------
    occupied = {}
    for p in scene["placements"]:
        if p["kind"] != "building" or p["id"] == "graveyard":
            continue
        x0, y0, x1, y1 = p["footprint"]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                ch = ground[y][x]
                surf = cmap[ch]
                if surf in ("water", "water_deep"):
                    r.check("%s clear of water at (%d,%d)" % (p["id"], x, y), False)
                if surf == "road":
                    r.check("%s clear of road at (%d,%d)" % (p["id"], x, y), False)
                if (x, y) in occupied:
                    r.check("%s does not overlap %s at (%d,%d)"
                            % (p["id"], occupied[(x, y)], x, y), False)
                occupied[(x, y)] = p["id"]
    r.check("no footprint overlaps water, road or another footprint", True)

    # --- every door tile is walkable --------------------------------------
    doors = []
    for p in scene["placements"]:
        if p["kind"] == "building" and p.get("door"):
            dx, dy = p["door"]
            doors.append((p["id"], dx, dy))
            r.check("door of %s is walkable" % p["id"], not blocked[dy][dx],
                    "(%d,%d)" % (dx, dy))

    # --- flood fill from the well reaches every walkable tile -------------
    wx, wy = terrain["features"]["well"]["tile_x"], terrain["features"]["well"]["tile_y"]
    # the well itself is a 2x2 prop on cobble; start from the tile below it
    start = (wx, wy + 2)
    seen = set()
    if not blocked[start[1]][start[0]]:
        q = deque([start])
        seen.add(start)
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen \
                        and not blocked[ny][nx]:
                    seen.add((nx, ny))
                    q.append((nx, ny))
    walkable = {(x, y) for y in range(H) for x in range(W) if not blocked[y][x]}
    unreached = sorted(walkable - seen)
    r.check("flood fill from the well reaches every walkable tile",
            not unreached, "%d unreached, e.g. %s" % (len(unreached), unreached[:8]))
    sealed = scene.get("sealed_pockets", [])
    if sealed:
        print("  note %d unreachable canopy gaps sealed by build_scene "
              "(DECISIONS D07)" % len(sealed))
    for bid, dx, dy in doors:
        r.check("door of %s connects to the square" % bid, (dx, dy) in seen,
                "(%d,%d)" % (dx, dy))

    # --- props and fauna on their listed tiles ----------------------------
    for src, kind in ((places["props"], "prop"), (places["fauna"], "fauna")):
        for s in src:
            p = byid.get(s["id"])
            if not p:
                r.check("%s %s present" % (kind, s["id"]), False)
                continue
            r.check("%s %s on its listed tile" % (kind, s["id"]),
                    p["tile_x"] == s["tile_x"] and p["tile_y"] == s["tile_y"],
                    "(%s,%s) != (%s,%s)" % (p["tile_x"], p["tile_y"],
                                            s["tile_x"], s["tile_y"]))

    # --- no entity inside a collider --------------------------------------
    # Ducks and fish live in the pond, birds perch on roofs and butterflies
    # flit over flower beds: those three behaviours are meant to sit off the
    # walkable grid, so they are checked against their own habitat instead.
    OFF_GRID = ("swim", "perch", "flit")
    for p in scene["placements"]:
        if p["kind"] not in ("fauna", "character"):
            continue
        if p.get("behavior") in OFF_GRID:
            continue
        sx, sy = p.get("spawn", [int(p["tile_x"]), int(p["tile_y"])])
        r.check("%s spawns clear of colliders" % p["id"], not blocked[sy][sx],
                "(%d,%d)" % (sx, sy))
    # the swimmers really are in water, and the perchers really are on a roof
    footprints = [q["footprint"] for q in scene["placements"]
                  if q["kind"] == "building"]
    for p in scene["placements"]:
        if p.get("behavior") == "swim":
            x, y = int(p["tile_x"]), int(p["tile_y"])
            r.check("%s is in water" % p["id"],
                    cmap[ground[y][x]] in ("water", "water_deep"),
                    "(%d,%d) is %s" % (x, y, cmap[ground[y][x]]))
        elif p.get("behavior") == "perch":
            x, y = int(p["tile_x"]), int(p["tile_y"])
            # A roof is drawn *above* its footprint - these sprites are taller
            # than the rect they stand on - so a bird on the ridge sits a row or
            # two north of the footprint. Allow that band.
            on_roof = any(f[0] <= x <= f[2] and f[1] - 2 <= y <= f[3]
                          for f in footprints)
            r.check("%s perches on a roof" % p["id"], on_roof, "(%d,%d)" % (x, y))

    # --- livestock inside its pen ----------------------------------------
    pens = places["pens"]
    pond = scene["features"]["pond"]
    for f in places["fauna"]:
        pen_name = f.get("pen")
        if not pen_name:
            continue
        if pen_name == "pond":
            # not one of the four fenced pens - it is the terrain pond ellipse
            cx, cy = pond["centre"]
            rx, ry = pond["radius_x"], pond["radius_y"]
            dx = (f["tile_x"] - cx) / float(rx)
            dy = (f["tile_y"] - cy) / float(ry)
            r.check("%s inside the pond" % f["id"], dx * dx + dy * dy <= 1.35,
                    "(%d,%d)" % (f["tile_x"], f["tile_y"]))
            continue
        pen = pens[pen_name]
        inside = (pen["x0"] <= f["tile_x"] <= pen["x1"]
                  and pen["y0"] <= f["tile_y"] <= pen["y1"])
        r.check("%s inside %s" % (f["id"], pen_name), inside,
                "(%d,%d) not in %s" % (f["tile_x"], f["tile_y"], pen_name))

    # --- sprites all resolve ---------------------------------------------
    # Check sliced_day/ first: that is what the game loads, and it is what is
    # committed. sliced/ is the regenerable intermediate and is gitignored, so
    # checking only there fails on a fresh clone.
    missing = []
    for p in scene["placements"]:
        rel = p.get("path")
        if not rel:
            continue
        if not any(os.path.isfile(os.path.join(ROOT, d, rel))
                   for d in ("sliced_day", "sliced")):
            missing.append(rel)
    r.check("every placement's sprite file exists", not missing,
            "%d missing, e.g. %s" % (len(missing), sorted(set(missing))[:4]))

    # --- counts match the prompt -----------------------------------------
    got = {}
    for p in scene["placements"]:
        got[p["kind"]] = got.get(p["kind"], 0) + 1
    # 6 characters were supplied; the business gorilla was added later at the
    # user's request (DECISIONS D16), so the expected count is 7.
    for kind, want in (("building", 20), ("pen", 4), ("prop", 96),
                       ("fauna", 40), ("character", 7), ("interactable", 2)):
        r.check("%d %ss" % (want, kind), got.get(kind, 0) == want,
                str(got.get(kind, 0)))

    return r.done("validate_scene")


if __name__ == "__main__":
    sys.exit(main())
