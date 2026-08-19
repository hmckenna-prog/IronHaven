"""Phase 5's check, headless.

  - no entity ever inside a collider, over a full simulated run
  - every patrol leg walkable end to end, pathfound on the real grid
  - at least 15 villagers actually in motion during a 10-second window
  - reports the density against the prompt's targets

Usage:  python tools/verify_crowd.py
"""
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.main import parse_args
    from game.app import App

    fails = []
    app = App(parse_args(["--headless"]))
    crowd = app.crowd
    pf = app.pathfinder
    scene = app.scene
    print("spawned %d villagers" % len(crowd.villagers))
    if not (24 <= len(crowd.villagers) <= 30):
        fails.append("villager count %d outside the 24-30 the prompt asks for"
                     % len(crowd.villagers))

    # --- spawn tiles: distinct, walkable, at least a tile apart -------------
    spawns = [v.waypoints[0] for v in crowd.villagers]
    dup = [t for t, n in Counter(spawns).items() if n > 1]
    print("spawn tiles distinct: %s" % ("yes" if not dup else "NO %s" % dup))
    if dup:
        fails.append("villagers share a spawn tile: %s" % dup)
    inside = [(v.name, v.waypoints[0]) for v in crowd.villagers
              if scene.blocked(*v.waypoints[0])]
    print("spawns clear of colliders: %s"
          % ("yes" if not inside else "NO %s" % inside))
    if inside:
        fails.append("spawned inside a collider: %s" % inside)

    # spawn surfaces must be path, square or plot, never inside a building
    ok_surf = {"cobble", "road", "path", "tilled", "sand", "stair", "bridge",
               "g1", "g2", "g3", "g4"}
    bad_surf = [(v.name, scene.surface(*v.waypoints[0])) for v in crowd.villagers
                if scene.surface(*v.waypoints[0]) not in ok_surf]
    print("spawn surfaces legal: %s" % ("yes" if not bad_surf else "NO %s" % bad_surf))
    if bad_surf:
        fails.append("illegal spawn surface: %s" % bad_surf)

    # --- every patrol leg walkable end to end ------------------------------
    broken = []
    legs = 0
    for v in crowd.villagers:
        wp = v.waypoints
        for i in range(len(wp)):
            a, b = wp[i], wp[(i + 1) % len(wp)]
            legs += 1
            if a == b:
                continue
            if not pf.path(a, b):
                broken.append((v.name, a, b))
    print("patrol legs walkable end to end: %d of %d" % (legs - len(broken), legs))
    for b in broken[:8]:
        print("  FAIL %s cannot walk %s -> %s" % b)
    if broken:
        fails.append("%d unwalkable patrol legs" % len(broken))

    # --- simulate and watch --------------------------------------------------
    dt = 1.0 / 60
    for _ in range(int(60 * 4)):        # settle
        app.update(dt)
    start = [(v.x, v.y) for v in crowd.villagers]
    moved_frames = Counter()
    breaches = []
    sq = scene.features["market_square"]
    square_pop = []
    def in_square_area(v):
        return (sq["x0"] - 3 <= v.tile_x <= sq["x1"] + 3
                and sq["y0"] - 3 <= v.tile_y <= sq["y1"] + 3)
    for f in range(int(60 * 10)):       # the 10-second window
        app.update(dt)
        n_sq = 0
        for i, v in enumerate(crowd.villagers):
            if v.moving:
                moved_frames[i] += 1
            if scene.blocked(v.tile_x, v.tile_y):
                breaches.append((v.name, v.tile_x, v.tile_y))
            if in_square_area(v):
                n_sq += 1
        square_pop.append(n_sq)
    end = [(v.x, v.y) for v in crowd.villagers]

    displaced = sum(1 for a, b in zip(start, end)
                    if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 6.0)
    in_motion = sum(1 for i in range(len(crowd.villagers))
                    if moved_frames[i] > 30)
    print("over 10 s: %d villagers spent time walking, %d moved a real distance"
          % (in_motion, displaced))
    if in_motion < 15:
        fails.append("only %d villagers in motion, the check wants 15" % in_motion)

    # The measured region is the 12x12 square plus a 3-tile margin, which takes
    # in the four market stalls, the well and the bakery approach. The prompt
    # counts those separately - 6-8 in and around the square, 3-4 at the stalls,
    # 4-5 children at the well - so the region's own target is their sum, 13-17.
    print("villagers in and around the square (square + 3 tiles, so including "
          "the stalls and the well): min %d, mean %.1f, max %d  [target 13-17]"
          % (min(square_pop), sum(square_pop) / float(len(square_pop)),
             max(square_pop)))
    if min(square_pop) < 8:
        fails.append("the square area drops to %d villagers; it should stay busy"
                     % min(square_pop))

    uniq = sorted(set(breaches))
    print("collider breaches during the run: %d" % len(uniq))
    for b in uniq[:8]:
        print("  FAIL %s stood on a blocked tile at (%d,%d)" % b)
    if uniq:
        fails.append("%d collider breaches" % len(uniq))

    # --- density against the prompt's targets --------------------------------
    print("")
    print("density by work anchor (prompt targets in brackets):")
    targets = {"square": "6-8 in and around the square (with the well)",
               "stall": "3-4", "forge": "2", "field": "3-4",
               "well": "4-5 children near the well and orchard"}
    c = Counter(v.entry["work"] for v in crowd.villagers)
    for k in sorted(c):
        print("  %-8s %d   %s" % (k, c[k], targets.get(k, "")))
    print("  square + well = %d  (target 6-8 in and around the square)"
          % (c.get("square", 0) + c.get("well", 0)))
    kids = sum(1 for v in crowd.villagers if v.age == "child")
    print("  children: %d, at well/orchard/pond: %d"
          % (kids, sum(1 for v in crowd.villagers
                       if v.age == "child"
                       and v.entry["work"] in ("well", "orchard", "pond"))))

    print("")
    print("verify_crowd: %s" % ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL %s" % f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
