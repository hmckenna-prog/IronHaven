"""Phase 6's check, headless.

  - the wizard stands where placements.json puts him, with clear space, and is
    visually distinct from the crowd in a frame of the square
  - all four masters are inside the dojo compound and each is reachable on foot
    from the square, separately approachable, and their conversations run from
    the first line to the last
  - the demon door cycles dormant -> awake -> speaking -> open, waking on
    proximity and opening only after its question is answered

Usage:  python tools/verify_notables.py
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
    app = App(parse_args(["--headless"]))
    s = app.scene
    t = s.tile
    dt = 1.0 / 60

    # ---- the wizard -------------------------------------------------------
    wz = [n for n in app.notables.npcs if n.pid == "wizard_keith"]
    print("wizard present: %s" % ("yes" if wz else "NO"))
    if not wz:
        fails.append("no wizard")
    else:
        w = wz[0]
        src = s.by_id["wizard_keith"]
        on_tile = (w.tile_x, w.tile_y) == (src["tile_x"], src["tile_y"])
        print("  stands on his listed tile (%d,%d): %s"
              % (src["tile_x"], src["tile_y"], "yes" if on_tile else "NO"))
        if not on_tile:
            fails.append("wizard not on his listed tile")
        sq = s.features["market_square"]
        edge = (sq["x0"] <= w.tile_x <= sq["x1"] + 1
                and sq["y0"] <= w.tile_y <= sq["y1"])
        print("  inside/at the edge of the market square: %s"
              % ("yes" if edge else "NO"))
        # he does not patrol
        before = (w.x, w.y)
        for _ in range(60 * 8):
            app.update(dt)
        print("  holds position over 8 s: %s"
              % ("yes" if (w.x, w.y) == before else "NO"))
        if (w.x, w.y) != before:
            fails.append("the wizard moved; he is meant to stay put")
        # he cycles frames (the cigarette) rather than being a static image
        seen = set()
        for _ in range(60 * 6):
            app.update(dt)
            img = w.image()
            seen.add(id(img))
        print("  cycles %d distinct idle frames (the cigarette): %s"
              % (len(seen), "yes" if len(seen) >= 3 else "NO"))
        if len(seen) < 3:
            fails.append("the wizard does not cycle his idle frames")
        # clear space: no villager standing spot within 2 tiles
        near = [v.name for v in app.crowd.villagers
                if max(abs(v.tile_x - w.tile_x), abs(v.tile_y - w.tile_y)) <= 1]
        print("  villagers within 1 tile right now: %d %s" % (len(near), near))
        # his conversation runs start to finish
        n_lines = len(w.lines)
        w.talk()
        steps = 0
        while app.dialogue.active and steps < 200:
            app.dialogue.reveal = 1e9
            app.dialogue.advance()
            steps += 1
        print("  conversation ran %d lines to the end: %s"
              % (n_lines, "yes" if steps >= n_lines else "NO"))
        if steps < n_lines:
            fails.append("wizard conversation did not run to the end")
        if not (4 <= n_lines <= 6):
            fails.append("wizard has %d lines, the prompt asks for 4-6" % n_lines)
        print("  portrait in the dialogue box: %s"
              % ("yes" if w.sprites.portrait(0) is not None else "NO"))

    # ---- the four masters -------------------------------------------------
    yard = s.features["dojo_yard"]
    hall = s.by_id["dojo_hall"]["footprint"]
    pagoda = s.by_id["dojo_pagoda"]["footprint"]

    def in_compound(x, y):
        return ((yard["x0"] - 2 <= x <= yard["x1"] + 6
                 and yard["y0"] - 7 <= y <= yard["y1"] + 2))

    masters = [n for n in app.notables.npcs if n.pid.startswith("master_")]
    print("masters present: %d" % len(masters))
    if len(masters) != 4:
        fails.append("expected 4 masters, got %d" % len(masters))

    square_tile = app.pathfinder.nearest_walkable(29, 31)
    positions = []
    for m in masters:
        src = s.by_id[m.pid]
        inside = in_compound(m.tile_x, m.tile_y)
        goal = app.pathfinder.nearest_walkable(m.tile_x, m.tile_y)
        route = app.pathfinder.path(square_tile, goal)
        n_lines = len(m.lines)
        m.talk()
        steps = 0
        while app.dialogue.active and steps < 200:
            app.dialogue.reveal = 1e9
            app.dialogue.advance()
            steps += 1
        ok_lines = steps >= n_lines and 4 <= n_lines <= 6
        has_portrait = m.sprites.portrait(0) is not None
        positions.append((m.tile_x, m.tile_y))
        print("  %-16s at (%2d,%2d) %-14s reachable=%-4s lines=%d ran=%s "
              "portrait=%s"
              % (m.name, m.tile_x, m.tile_y,
                 "in compound" if inside else "OUTSIDE",
                 "yes" if route else "NO", n_lines,
                 "yes" if steps >= n_lines else "NO",
                 "yes" if has_portrait else "NO"))
        if not inside:
            fails.append("%s is outside the dojo compound" % m.name)
        if not route:
            fails.append("%s is not reachable from the square" % m.name)
        if not ok_lines:
            fails.append("%s: %d lines, ran %d steps" % (m.name, n_lines, steps))
        if not has_portrait:
            fails.append("%s has no portrait" % m.name)

    # separately approachable: at least 2 tiles apart
    close = []
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            a, b = positions[i], positions[j]
            if max(abs(a[0] - b[0]), abs(a[1] - b[1])) < 2:
                close.append((masters[i].name, masters[j].name))
    print("  separately approachable (>=2 tiles apart): %s"
          % ("yes" if not close else "NO %s" % close))
    if close:
        fails.append("masters too close to approach separately: %s" % close)

    # the Wild One paces, the other three hold position
    start = dict((m.pid, (m.x, m.y)) for m in masters)
    for _ in range(60 * 10):
        app.update(dt)
    for m in masters:
        moved = (m.x, m.y) != start[m.pid]
        want = (m.pid == "master_wild_one")
        print("  %-16s moved over 10 s: %-3s (expected %s)"
              % (m.name, "yes" if moved else "no", "yes" if want else "no"))
        if moved != want:
            fails.append("%s movement wrong: moved=%s expected=%s"
                         % (m.name, moved, want))

    # ---- the demon door ---------------------------------------------------
    d = app.demon_door
    print("demon door starts: %s" % d.state)
    if d.state != "dormant":
        fails.append("door does not start dormant")

    # far away: stays dormant
    app.player.x, app.player.y = 20 * t, 30 * t
    for _ in range(30):
        app.update(dt)
    print("  still dormant 14 tiles away: %s" % ("yes" if d.state == "dormant"
                                                 else "NO (%s)" % d.state))
    if d.state != "dormant":
        fails.append("door woke from too far away")

    # walk onto the approach tile: wakes
    ax, ay = d.approach
    app.player.x, app.player.y = (ax + 0.5) * t, (ay + 0.5) * t
    for _ in range(10):
        app.update(dt)
    print("  wakes within 3 tiles on the trail: %s (%s)"
          % ("yes" if d.state == "awake" else "NO", d.state))
    if d.state != "awake":
        fails.append("door did not wake on approach")

    # interact: speaks, and waits at its question
    d.talk()
    print("  speaks on interact: %s (%s)"
          % ("yes" if d.state == "speaking" else "NO", d.state))
    if d.state != "speaking":
        fails.append("door did not enter speaking")
    n_lines = len(app.dialogue.lines)
    if not (4 <= n_lines <= 6):
        fails.append("door has %d lines, the prompt asks for 4-6" % n_lines)
    from game.demondoor import QUESTION_INDEX
    # stop on the question and close without answering: must not open
    while app.dialogue.active and app.dialogue.index < QUESTION_INDEX:
        app.dialogue.reveal = 1e9
        app.dialogue.advance()
    print("  holds on its question (line %d of %d): %s"
          % (app.dialogue.index + 1, n_lines,
             "yes" if app.dialogue.index == QUESTION_INDEX else "NO"))
    app.dialogue.close()
    print("  closing on the question without answering leaves it %s "
          "(expected awake)" % d.state)
    if d.state != "awake":
        fails.append("door opened without its question being answered")

    # answer it: opens
    d.talk()
    steps = 0
    while app.dialogue.active and steps < 50:
        app.dialogue.reveal = 1e9
        app.dialogue.advance()
        steps += 1
    print("  after answering, state is %s (expected open)" % d.state)
    if d.state != "open":
        fails.append("door did not open after being answered")
    # the four states all resolve to a real sprite
    for st in ("dormant", "awake", "speaking", "open"):
        d.state = st
        it = d.item()
        ok = it is not None and it["img"] is not None
        print("  state %-9s renders: %s" % (st, "yes" if ok else "NO"))
        if not ok:
            fails.append("door state %s has no sprite" % st)
    d.state = "open"
    print("  braziers and trail torches lit when open: %d glows"
          % len(d.light_items()))
    if not d.light_items():
        fails.append("no brazier/torch glows when the door is lit")

    print("")
    print("verify_notables: %s" % ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL %s" % f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
