"""Phase 4's check, run headlessly: drive the scripted route and assert the
player can actually get where the prompt says, and cannot get where it says.

  - walks from the south edge into the square
  - crosses the bridge
  - never stands on a blocked tile
  - cannot be pushed into water or through a wall

The last one is tested directly: from a tile beside the pond and beside a
cottage wall, shove hard in that direction for a second and confirm the player
does not end up inside it.

Usage:  python tools/verify_walk.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.main import parse_args
    from game.app import App

    fails = []
    args = parse_args(["--headless", "--script", "walk"])
    app = App(args)
    t = app.scene.tile
    dt = 1.0 / 60

    visited = set()
    for _ in range(60 * 22):
        app.update(dt)
        visited.add((app.player.tile_x, app.player.tile_y))
        if app.scene.blocked(app.player.tile_x, app.player.tile_y):
            fails.append("player stood on blocked tile (%d,%d)"
                         % (app.player.tile_x, app.player.tile_y))
            break

    square = app.scene.features["market_square"]
    in_square = [p for p in visited
                 if square["x0"] <= p[0] <= square["x1"]
                 and square["y0"] <= p[1] <= square["y1"]]
    print("scripted walk visited %d tiles" % len(visited))
    print("  reached the market square: %s (%d tiles inside it)"
          % ("yes" if in_square else "NO", len(in_square)))
    if not in_square:
        fails.append("never reached the market square")

    bridge = {tuple(b) for b in app.scene.features["bridge"]["tiles"]}
    on_bridge = visited & bridge
    print("  crossed the bridge: %s (%d bridge tiles)"
          % ("yes" if on_bridge else "NO", len(on_bridge)))
    if not on_bridge:
        fails.append("never crossed the bridge")

    started_south = any(p[1] >= 55 for p in visited)
    print("  started at the south edge: %s" % ("yes" if started_south else "NO"))
    if not started_south:
        fails.append("did not start at the south edge")

    # --- shove tests -------------------------------------------------------
    # Find the start tiles from the scene rather than hardcoding them: a
    # hardcoded tile beside the pond turned out to be *in* the pond, so the test
    # was measuring nothing.
    DIRS = {"east": (1, 0), "west": (-1, 0), "north": (0, -1), "south": (0, 1)}

    def find_start(dir_name, target_surfaces, region=None):
        """A walkable tile with one of `target_surfaces` immediately in
        `dir_name`, and clear walkable ground behind it to build up speed."""
        dx, dy = DIRS[dir_name]
        for y in range(2, app.scene.h - 2):
            for x in range(2, app.scene.w - 2):
                if region and not region(x, y):
                    continue
                if not app.scene.walkable(x, y):
                    continue
                if app.scene.surface(x + dx, y + dy) not in target_surfaces:
                    continue
                # a run-up of two tiles the other way
                if not app.scene.walkable(x - dx * 2, y - dy * 2):
                    continue
                return (x - dx * 2, y - dy * 2)
        return None

    def shove(name, dir_name, forbid, region=None):
        start = find_start(dir_name, forbid, region)
        if start is None:
            print("  shove %-26s no suitable start tile found - skipped" % name)
            return
        d = DIRS[dir_name]
        a = App(parse_args(["--headless"]))
        a.player.x = (start[0] + 0.5) * t
        a.player.y = (start[1] + 0.7) * t
        for _ in range(120):
            a.player.apply(d[0], d[1], dt)
        got = (a.player.tile_x, a.player.tile_y)
        blocked_now = a.scene.blocked(*got)
        surf = a.scene.surface(*got)
        ok = not blocked_now and surf not in forbid
        print("  shove %-26s %-9s from %-9s -> (%2d,%2d) %-11s %s"
              % (name, dir_name, str(start), got[0], got[1], surf,
                 "ok" if ok else "FAIL"))
        if not ok:
            fails.append("shove %s ended on %s at %s" % (name, surf, got))

    WATER = ("water", "water_deep")
    pond = lambda x, y: 36 <= x <= 54 and 33 <= y <= 47
    stream = lambda x, y: 40 <= x <= 52 and 4 <= y <= 26
    shove("into the pond", "east", WATER, pond)
    shove("into the pond from the east", "west", WATER, pond)
    shove("into the stream", "east", WATER, stream)
    shove("into the forest", "west", ("forest", "forest2"))
    shove("into the forest going north", "north", ("forest", "forest2"))

    # walls: shove at every building's collider from directly below it
    walls = 0
    for b in app.scene.kind("building"):
        c = b.get("collider")
        if not c:
            continue
        cx = (c[0] + c[2]) // 2
        below = c[3] + 1
        if not app.scene.walkable(cx, below + 1):
            continue
        a = App(parse_args(["--headless"]))
        a.player.x = (cx + 0.5) * t
        a.player.y = (below + 1.7) * t
        for _ in range(120):
            a.player.apply(0.0, -1.0, dt)
        gx, gy = a.player.tile_x, a.player.tile_y
        inside = (c[0] <= gx <= c[2] and c[1] <= gy <= c[3])
        walls += 1
        if inside:
            fails.append("walked into %s's collider, ended (%d,%d)"
                         % (b["id"], gx, gy))
    print("  shoved into %d building colliders from below: %d breaches"
          % (walls, sum(1 for f in fails if "collider" in f)))

    print("verify_walk: %s" % ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL %s" % f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
