"""One place that decides what pixel size every sprite is drawn at.

The sheets are drawn far larger than 32px per tile, so every sprite needs a
target size. Buildings take their footprint width from placements.json;
everything else is a rule in style/asset_scales.json. Shared by
tools/build_scene.py and tools/daylight.py so the game never sees two different
answers for the same sprite.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE = 32

# Portraits and hero poses are UI art shown in the dialogue box, not world
# sprites, so they are sized in pixels rather than tiles.
PORTRAIT_H = 76
HERO_H = 104

# How many tiles of roof a building may rise above its footprint depth. The
# supplied footprints and the sprite aspect ratios do not always agree - the
# chapel's rect is 7x6 but its sprite is twice as tall as it is wide - so a
# building is fitted into a box of (footprint_w) x (footprint_h + this) tiles,
# taking whichever constraint bites first. Scaling to footprint width alone
# makes the chapel 13 tiles tall and it swallows half the square.
ROOF_ALLOWANCE = 2.5

# Character sheets scale by sheet, not by cell name: every frame of the player
# has to end up the same height as his idle or he changes size when he walks.
SHEET_RULES = {
    # authored at 50px tall, a head over the villagers' 43 - he is a big animal.
    # 1.5625 tiles is exactly 50px, so nothing resamples him.
    "gorilla": ["h", 1.5625],
    "player": ["h", 1.6],
    "wizard": ["h", 1.7],
    "dojo_masters": ["h", 1.5],
}


def load_scales():
    with open(os.path.join(ROOT, "style", "asset_scales.json")) as f:
        return json.load(f)


def _match(table, base):
    """Longest matching prefix wins, so market_stall_red picks up market_stall
    and cottage_small is not swallowed by a bare cottage rule."""
    for name in sorted(table, key=len, reverse=True):
        if base == name or base.startswith(name):
            return table[name]
    return None


# The demon door is the one structure whose sprite is deliberately wider than
# its footprint. The supplied footprint is 4x3, which governs its collider, but
# fitting the arch into 128px mushed the open state's parted doors and portal
# swirl into a brown smear - the fine detail does not survive a 0.37x downscale.
# An arch's base is narrower than its widest point anyway, so drawing it 6 tiles
# wide over a 4-tile base is both more readable and more correct. See D11.
DEMON_DOOR_TILES_W = 6.0


def rule_for(sheet, name, scales, footprint_w=None):
    """Return ('w'|'h', tiles), ('px', pixels) or ('box', w, h) for one sprite."""
    if sheet == "demon_door" and name.startswith("door_"):
        return ("w", DEMON_DOOR_TILES_W)
    if "portrait" in name:
        return ("px", PORTRAIT_H)
    if name == "hero":
        return ("px", HERO_H)
    if footprint_w:
        # footprint_w is passed as (w, h) in tiles for buildings
        if isinstance(footprint_w, (tuple, list)):
            fw, fh = footprint_w
            return ("box", float(fw), float(fh) + ROOF_ALLOWANCE)
        return ("w", float(footprint_w))
    if sheet in SHEET_RULES:
        r = SHEET_RULES[sheet]
        return (r[0], float(r[1]))
    if sheet == "villagers":
        r = _match(scales.get("characters", {}), name) \
            or scales["defaults"]["characters"]
        return (r[0], float(r[1]))
    category = {"fauna": "fauna", "props": "props", "demon_door": "props",
                "buildings": "props", "dojo": "props"}.get(sheet, "props")
    r = _match(scales.get(category, {}), name)
    if r is None:
        d = scales["defaults"].get(category, ["w", 1.0])
        r = d if isinstance(d, list) else ["w", 1.0]
    return (r[0], float(r[1]))


def size_for(sw, sh, rule):
    """Target (w, h) preserving aspect ratio."""
    dim = rule[0]
    if dim == "box":
        bw, bh = rule[1] * TILE, rule[2] * TILE
        k = min(bw / float(sw), bh / float(sh))
        return (max(1, int(round(sw * k))), max(1, int(round(sh * k))))
    n = rule[1]
    if dim == "px":
        h = max(1, int(round(n)))
        w = max(1, int(round(sw * h / float(sh))))
    elif dim == "w":
        w = max(1, int(round(n * TILE)))
        h = max(1, int(round(sh * w / float(sw))))
    else:
        h = max(1, int(round(n * TILE)))
        w = max(1, int(round(sw * h / float(sh))))
    return (w, h)
