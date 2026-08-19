"""Constants. Anything that describes the world lives in data/scene.json - this
is only the knobs the engine itself needs."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TILE = 32
VIEW_TILES_W = 26          # 832px of world across the window
VIEW_TILES_H = 16          # 512px down
SCREEN_W = VIEW_TILES_W * TILE
SCREEN_H = VIEW_TILES_H * TILE
FPS = 60

SCENE = os.path.join(ROOT, "data", "scene.json")
SLICED_DAY = os.path.join(ROOT, "sliced_day")
SLICED_RAW = os.path.join(ROOT, "sliced")
TILES_DIR = os.path.join(ROOT, "tiles")
PALETTE_DAY = os.path.join(ROOT, "style", "palette_day.json")

# Ground Rule 8. Draw order, low to high.
LAYERS = ["ground", "ground_overlay", "decor", "building", "entity", "overhang"]

# One global light: sun upper-left, so shadows fall down-right.
SUN_DIR = (1, 1)
SHADOW_ALPHA = 90          # ~35% of 255
SHADOW_COLOUR = (74, 68, 58)   # warm grey, not blue

PLAYER_SPEED = 3.4         # px per frame at 60fps, ~6.4 tiles/sec
VILLAGER_SPEED = 1.15
INTERACT_RANGE = 2.2       # tiles
