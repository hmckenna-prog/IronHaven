"""Phase 8's check: count distinct moving elements over a 5-second window,
excluding the villagers.

An element counts as moving if, across the window, its render item changes
position or changes image. Elements are grouped by kind so the count is of
distinct *kinds* of motion, and also reported per individual instance.

Usage:  python tools/verify_ambient.py
"""
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

VILLAGER_NAMES = None


def kind_of(ident):
    """Group an item id into a kind of ambient motion."""
    for pat, kind in (
            (r"^smoke_", "chimney smoke"),
            (r"^windmill_sails", "windmill sails"),
            (r"^water_wheel", "mill wheel"),
            (r"^forge_glow", "forge fire light"),
            (r"^brazier_glow", "brazier flicker"),
            (r"^torch_glow", "trail torch flicker"),
            (r"^tree_", "tree canopy sway"),
            (r"^sway_laundry", "laundry swaying"),
            (r"^sway_banner", "banners swaying"),
            (r"^(sheep|lamb)", "sheep and lambs"),
            (r"^(cow|bull|calf)", "cattle"),
            (r"^pig", "pigs"),
            (r"^(hen|rooster|chick)", "chickens pecking"),
            (r"^dog", "dogs"),
            (r"^cat", "cats"),
            (r"^duck", "ducks on the pond"),
            (r"^fish", "fish in the pond"),
            (r"^bird", "birds on the roofs"),
            (r"^butterfly", "butterflies"),
            (r"^demon_door", "the demon door"),
            (r"^wizard_keith", "the wizard smoking"),
            (r"^master_", "the dojo masters"),
            (r"^player", "the player"),
    ):
        if re.match(pat, ident):
            return kind
    return None


def main():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.main import parse_args
    from game.app import App
    import pygame

    app = App(parse_args(["--headless"]))
    villagers = set(v.name for v in app.crowd.villagers)
    dt = 1.0 / 60
    for _ in range(60 * 3):
        app.update(dt)

    seen = defaultdict(set)     # id -> set of (x, y, image id)
    frames = 0
    for _ in range(60 * 5):     # the 5-second window
        app.update(dt)
        frames += 1
        items = []
        for fn in app.renderer.providers:
            items.extend([i for i in fn() if i])
        items.extend(app.renderer.static)
        for it in items:
            ident = it.get("id", "")
            if ident in villagers:
                continue
            img = it.get("img")
            seen[ident].add((it.get("x"), it.get("y"), id(img),
                             it.get("glow") is not None
                             and it["glow"][0].get_at((0, 0))[3]))

    moving_ids = [i for i, states in seen.items() if len(states) > 1]
    kinds = defaultdict(int)
    unclassified = []
    for i in moving_ids:
        k = kind_of(i)
        if k:
            kinds[k] += 1
        else:
            unclassified.append(i)

    print("over 5 s: %d distinct render items moved or changed image" % len(moving_ids))
    print("")
    print("distinct kinds of ambient motion beyond the villagers:")
    for k in sorted(kinds):
        print("  %-24s %d instance%s" % (k, kinds[k], "" if kinds[k] == 1 else "s"))
    beyond = dict((k, v) for k, v in kinds.items() if k != "the player")
    print("")
    print("kinds excluding the player: %d  (the check wants at least 10)"
          % len(beyond))
    if unclassified:
        print("unclassified movers (%d): %s" % (len(unclassified),
                                                sorted(unclassified)[:10]))

    # the canopy sway is a static-item shear, so check it separately
    swayed = [i for i in moving_ids if i.startswith("tree_")]
    print("tree canopies swaying: %d" % len(swayed))

    ok = len(beyond) >= 10
    print("")
    print("verify_ambient: %s" % ("PASS" if ok else "FAIL"))
    if not ok:
        print("  FAIL only %d kinds of motion beyond the villagers" % len(beyond))
    pygame.quit()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
