"""Phase 2's check: prove the grid the renderer actually draws maps back to
data/terrain.json character for character, and that a flood fill from the well
reaches every walkable tile.

validate_scene.py checks the *data*. This checks the *renderer*: it asks
game.terrain which tile it would draw for all 3600 positions and maps each answer
back to a terrain character, then compares against the source grid. That catches
a renderer that quietly substitutes a surface, which a data check cannot see.

Usage:  python tools/verify_terrain.py
"""
import json
import os
import sys
from collections import Counter, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# every tile file the renderer may pick, mapped back to its terrain character
TILE_TO_CHAR = {
    "grass_1.png": "1", "grass_2.png": "2", "grass_3.png": "3", "grass_4.png": "4",
    "forest_1.png": "F", "forest2_1.png": "F",
    "road_1.png": "R", "road_2.png": "R",
    "path_1.png": "p", "path_2.png": "p",
    "cobble_1.png": "C", "cobble_2.png": "C",
    "stair_1.png": "s", "sand_1.png": "S", "tilled_1.png": "T",
    "bridge_deck.png": "B", "bridge_rail_n.png": "B", "bridge_rail_s.png": "B",
    "rock_1.png": "k", "rock_2.png": "k",
}
for f in range(4):
    TILE_TO_CHAR["stepping_stone_1_f%d.png" % f] = "o"
    TILE_TO_CHAR["stepping_stone_2_f%d.png" % f] = "o"
    TILE_TO_CHAR["stepping_stone_shallow_f%d.png" % f] = "o"
    TILE_TO_CHAR["water_1_f%d.png" % f] = "w"
    TILE_TO_CHAR["water_2_f%d.png" % f] = "w"
    TILE_TO_CHAR["water_deep_f%d.png" % f] = "W"


def main():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    pygame.init()
    pygame.display.set_mode((64, 64))

    from game.scene import Scene
    from game.assets import Assets
    from game.terrain import Terrain

    scene = Scene()
    terrain_src = json.load(open(os.path.join(ROOT, "data", "terrain.json")))
    src = terrain_src["ground"]

    class Stub(object):
        pass

    app = Stub()
    app.scene = scene
    app.assets = Assets()
    app.time = 0.0
    app.camera = None
    terr = Terrain(app)

    # reverse-lookup: which file did the renderer choose for this tile?
    name_of = {}
    for name in TILE_TO_CHAR:
        img = app.assets.tile(name)
        if img is not None:
            name_of[id(img)] = name

    fails = []
    counts = Counter()
    for y in range(scene.h):
        for x in range(scene.w):
            s = scene.surface_for_render(x, y)
            for frame in range(4):
                img = terr.base_for(s, x, y, frame)
                if img is None:
                    fails.append((x, y, "no tile for surface %r" % s))
                    break
                name = name_of.get(id(img))
                if name is None:
                    fails.append((x, y, "renderer chose an unmapped tile"))
                    break
                got = TILE_TO_CHAR[name]
                if got != src[y][x]:
                    fails.append((x, y, "drew %r (%s) for char %r"
                                  % (got, name, src[y][x])))
                    break
                if frame == 0:
                    counts[got] += 1

    print("rendered grid vs terrain.json: %d tiles checked, %d mismatches"
          % (scene.w * scene.h, len(fails)))
    for f in fails[:10]:
        print("  FAIL (%d,%d) %s" % f)

    src_counts = Counter("".join(src))
    bad = [c for c in src_counts if src_counts[c] != counts.get(c, 0)]
    print("per-character tile counts match: %s" % ("yes" if not bad else "NO %s" % bad))
    for c in sorted(src_counts):
        print("   %r  terrain.json %4d   rendered %4d" % (c, src_counts[c], counts.get(c, 0)))

    # flood fill from the well
    well = terrain_src["features"]["well"]
    start = (well["tile_x"], well["tile_y"] + 2)
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if scene.walkable(nx, ny) and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    walkable = sum(1 for y in range(scene.h) for x in range(scene.w)
                   if scene.walkable(x, y))
    print("flood fill from the well (%d,%d): reached %d of %d walkable tiles"
          % (start[0], start[1], len(seen), walkable))

    # the bridge really is drawn with parapets down both sides
    bridge = [(x, y) for y in range(scene.h) for x in range(scene.w)
              if scene.surface(x, y) == "bridge"]
    parts = Counter()
    for x, y in bridge:
        img = terr.bridge_tile(x, y)
        parts[name_of.get(id(img), "?")] += 1
    print("bridge tiles: %d total  %s" % (len(bridge), dict(parts)))

    ok = not fails and not bad and len(seen) == walkable
    print("verify_terrain: %s" % ("PASS" if ok else "FAIL"))
    pygame.quit()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
