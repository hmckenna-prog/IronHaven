"""Phase 7's check, headless.

  - all 96 props on their listed tiles, all 40 animals spawned on theirs
  - no prop collider on a doorway or the tile in front of one
  - no animal ever outside its pen, over a long run - livestock are clamped,
    not merely steered, so this is absolute
  - ducks and fish stay in the pond, birds stay on their roofs
  - the four pens are fenced, with a gate

Usage:  python tools/verify_props.py
"""
import json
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
    s = app.scene
    src = json.load(open(os.path.join(ROOT, "data", "placements.json")))

    # ---- props on their listed tiles ---------------------------------------
    props = s.kind("prop")
    print("props placed: %d (placements.json lists %d)"
          % (len(props), len(src["props"])))
    if len(props) != len(src["props"]):
        fails.append("prop count mismatch")
    byid = {p["id"]: p for p in props}
    off = []
    for p in src["props"]:
        got = byid.get(p["id"])
        if not got:
            off.append((p["id"], "missing"))
        elif (got["tile_x"], got["tile_y"]) != (p["tile_x"], p["tile_y"]):
            off.append((p["id"], (got["tile_x"], got["tile_y"])))
    print("  every prop on its listed tile: %s" % ("yes" if not off else "NO"))
    for o in off[:6]:
        print("   FAIL %s at %s" % o)
    if off:
        fails.append("%d props off their listed tile" % len(off))

    # ---- prop colliders never block a doorway -----------------------------
    doors = {}
    for b in s.kind("building"):
        if b.get("door"):
            doors[tuple(b["door"])] = b["id"]
    guard = set()
    for (dx, dy) in doors:
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                guard.add((dx + ddx, dy + ddy))
    blocking = [(p["id"], tuple(p["collider"][:2])) for p in props
                if p.get("collider")
                and any((x, y) in guard
                        for y in range(p["collider"][1], p["collider"][3] + 1)
                        for x in range(p["collider"][0], p["collider"][2] + 1)
                        if s.blocked(x, y))]
    print("  no prop collider blocks a doorway: %s"
          % ("yes" if not blocking else "NO %s" % blocking[:4]))
    if blocking:
        fails.append("%d props block a doorway" % len(blocking))
    # every door tile still walkable
    shut = [(d, bid) for d, bid in doors.items() if s.blocked(*d)]
    print("  every door tile still walkable: %s"
          % ("yes" if not shut else "NO %s" % shut))
    if shut:
        fails.append("doors blocked: %s" % shut)

    # ---- animals ----------------------------------------------------------
    fauna = s.kind("fauna")
    print("animals placed: %d (placements.json lists %d)"
          % (len(fauna), len(src["fauna"])))
    if len(fauna) != len(src["fauna"]):
        fails.append("fauna count mismatch")
    fb = {f["id"]: f for f in fauna}
    off = [(f["id"],) for f in src["fauna"]
           if (fb.get(f["id"], {}).get("tile_x"), fb.get(f["id"], {}).get("tile_y"))
           != (f["tile_x"], f["tile_y"])]
    print("  every animal on its listed tile: %s" % ("yes" if not off else "NO"))
    if off:
        fails.append("%d animals off their listed tile" % len(off))

    print("  behaviours: %s"
          % dict(Counter(a.behavior for a in app.menagerie.animals)))

    # ---- long run: containment --------------------------------------------
    dt = 1.0 / 60
    escapes = set()
    wet = set()
    perch_moved = set()
    perch_start = dict((a.id, a.tile()) for a in app.menagerie.animals
                       if a.behavior == "perch")
    for _ in range(60 * 45):        # 45 simulated seconds
        app.update(dt)
        for a in app.menagerie.animals:
            if a.pen:
                x0, y0, x1, y1 = a.pen
                tx, ty = a.tile()
                if not (x0 <= tx <= x1 and y0 <= ty <= y1):
                    escapes.add((a.id, a.p["pen"], tx, ty))
            elif a.behavior == "swim":
                if s.surface(*a.tile()) not in ("water", "water_deep"):
                    wet.add((a.id, a.tile(), s.surface(*a.tile())))
            elif a.behavior == "perch":
                if a.tile() != perch_start[a.id]:
                    perch_moved.add(a.id)
            elif a.behavior == "roam_paths":
                if s.blocked(*a.tile()):
                    escapes.add((a.id, "collider", a.tile()[0], a.tile()[1]))

    print("  over 45 s: livestock outside their pen: %d" % len(escapes))
    for e in sorted(escapes)[:6]:
        print("   FAIL %s" % (e,))
    if escapes:
        fails.append("%d containment failures" % len(escapes))
    print("  ducks and fish left the water: %d" % len(wet))
    for w in sorted(wet)[:4]:
        print("   FAIL %s" % (w,))
    if wet:
        fails.append("%d swimmers left the water" % len(wet))
    print("  perching birds left their roof: %d" % len(perch_moved))
    if perch_moved:
        fails.append("perching birds moved: %s" % sorted(perch_moved))

    # ---- pens are fenced ---------------------------------------------------
    items = app.props.items()
    fence_ids = [i["id"] for i in items if "_n_" in i["id"] or "_s_" in i["id"]
                 or "_e_" in i["id"] or "_w_" in i["id"] or "_gate_" in i["id"]]
    per_pen = Counter(i.split("_")[0] + "_" + i.split("_")[1]
                      for i in fence_ids if "_" in i)
    print("  fence segments drawn: %d across %d pens/yards"
          % (len(fence_ids), len(per_pen)))
    gates = [i for i in fence_ids if "_gate_" in i]
    print("  gates: %d" % len(gates))
    if len(gates) < 4:
        fails.append("only %d gates; the 4 pens and the graveyard need one each"
                     % len(gates))
    for pen in s.kind("pen"):
        x0, y0, x1, y1 = pen["rect"]
        want = 2 * (x1 - x0 + 1) + 2 * max(0, y1 - y0 - 1)
        got = sum(1 for i in fence_ids if i.startswith(pen["id"]))
        ok = got == want
        print("   %-14s rect %dx%d  fence segments %d (expected %d) %s"
              % (pen["id"], x1 - x0 + 1, y1 - y0 + 1, got, want,
                 "ok" if ok else "FAIL"))
        if not ok:
            fails.append("%s fence has %d segments, expected %d"
                         % (pen["id"], got, want))

    print("")
    print("verify_props: %s" % ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL %s" % f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
