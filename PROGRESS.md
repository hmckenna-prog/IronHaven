# PROGRESS

| phase | name | status | check | render |
|---|---|---|---|---|
| 0 | scaffold | done | window opens, validate_scene 312/312 | `renders/phase00.png` |
| 1 | sunny palette and ground tiles | done | curved path + pond with a bay, 0 hard seams | `renders/phase01_tiles.png` |
| 2 | terrain, roads and the square | done | 3600 tiles 0 mismatches, flood fill 2346/2346 | `renders/phase02_terrain.png` |
| 3 | buildings | done | 20/20 on exact rects, doors walkable and connected | `renders/phase03_buildings.png` |
| 4 | the player | **done - PLAYABLE** | reaches square + bridge, 19 colliders 0 breaches | `renders/phase04_walk.gif` |
| 5 | villagers | pending | | |
| 6 | the wizard and the dojo masters | pending | | |
| 7 | animals, plots and props | pending | | |
| 8 | ambient life | pending | | |
| 9 | polish and report | pending | | |

## Phase 0 — scaffold

- Found all nine sheets already at their expected paths; verified each against
  the prompt's description before accepting the name (DECISIONS D01).
- Picked Python + Pygame (D03). `.venv` has pygame 2.6.1, Pillow 11.3, numpy 2.0.
- Wired `origin` to `github.com/hmckenna-prog/IronHaven` and fetched `main`, so
  the pre-existing `README.md` survives in history. **Push is blocked** — no
  credentials on this machine (BLOCKERS B01). Every phase is committed locally
  and the branch is push-ready.
- Sliced all nine sheets: 229 sprites with a tolerance key + 1px alpha erode,
  baked purple shadows and grid lines stripped with the key.
  `tools/verify_key.py` composites every sprite onto grass and finds **0**
  surviving fringe pixels.
- Merged the two layout files into `data/scene.json`: 20 buildings, 4 pens,
  96 props, 40 fauna, 6 characters, 2 interactables — every count matching.
- `tools/validate_scene.py`: **312 checks, 0 failed**, including ground matching
  `terrain.json` char for char and a flood fill from the well reaching every
  walkable tile.

## Phase 1 — sunny palette and ground tiles

- `style/palette_day.json` derived from the pack's sampled source palette by
  `tools/palette.py`: value +16% with a soft ceiling at 0.82 so highlights do
  not clip, hue warmed 10% toward yellow, saturation +20% on greens and thatch
  and +5% elsewhere, outline ink held at `#0E0D14`. Measured before choosing the
  numbers: the pack's median HSV value is 0.44 and its greens run #2E3329 to
  #5B876F, so it really is lit for dusk.
- `tools/daylight.py` grades all 229 sprites into `sliced_day/` **and** resizes
  them to final size — box filter, then snap back to the sprite's own graded
  palette and binarise alpha, so the output is flat-shaded pixel art with hard
  edges rather than a resampled smudge. The game blits 1:1 and never scales
  (DECISIONS D10).
- `tools/make_tiles.py` authors all 30 ground tiles — the pack has none
  (ASSET_GAPS G01): grass x4, dirt/road/path x2 each, cobble x2, tilled, sand,
  stair, bridge, forest x2, and water x2 plus deep water with a 4-frame shimmer.
  Dithered clusters, 3-4 discrete value steps, no gradients, no AA. Every
  periodic pattern uses a frequency that divides 32 so the tiles wrap seamlessly.
- 468 autotile overlays: the three sets the prompt names plus sand and bridge,
  4 edges + 4 outer corners + 4 inner corners, **3 variants each** so a long
  boundary does not repeat one scallop tile after tile. Resolver in
  `game/autotile.py`; the softer surface draws over the harder one, so a path
  edge is grass encroaching on dirt.
- One global light in `game/light.py`: sun upper-left, warm-grey shadow ellipse
  down-right at 35%, softened with nested ellipses rather than a blur so it stays
  in keeping with the art.
- CHECK: `renders/phase01_tiles.png` renders a curved path and a pond with a bay
  through the real resolver. No hard straight seam anywhere, and a scan of the
  frame finds **0** magenta-ish pixels.

## Phase 2 — terrain, roads and the square

- Ground built straight from the 60 supplied strings through the legend. Grass
  variants 1-4 come from the characters as written, so the noise is stable
  between runs.
- Every boundary autotiled with the Phase 1 sets: grass<->dirt, grass<->cobble,
  grass<->water, plus sand and bridge. Softer surface draws over harder, three
  variants per piece, so no boundary repeats and none is straight.
- The stream enters north and exits south on the supplied `w`/`W` tiles and
  widens into the pond at (46,40), shorelines autotiled on both banks.
- The bridge is drawn as **arched stone**, not planks: a top-down bridge is a
  deck with a parapet down each side, so `game/terrain.py` picks
  `bridge_rail_n` / `bridge_deck` / `bridge_rail_s` per B tile from whether it
  has bridge above and below. The 15 B tiles come out 5 / 5 / 5.
- Forest: the pack ships no trees at all, so `tools/make_trees.py` authors oak,
  pine and birch at three scales and two shapes each (ASSET_GAPS G09). Species,
  scale and shape are a hash of the tile position, forced to differ from the
  west and north neighbours — never two identical trees adjacent — and scale
  grows with depth into the canopy so the frame thins outward.
- CHECK `tools/verify_terrain.py`: asks the renderer which tile it would draw for
  all 3600 positions and maps each answer back to a terrain character.
  **0 mismatches, per-character counts identical, flood fill from the well
  reaches 2346 of 2346 walkable tiles.**

## Phase 3 — buildings

All 20 structures placed on their exact supplied footprints, sprites planted by
baseline (bottom-centre on the footprint's front edge) so walls line up with the
1-tile inset collider and roofs rise above it. Shadows under each, y-sorted by
baseline. No door moved.

Two structures needed special handling:

- **The graveyard has no sprite** — it is a fenced yard, so it is drawn as a low
  stone wall around its rect with a gate on the south side facing the chapel.
  The wall art is a horizontal run, so the east and west sides use a rotated
  copy; using the horizontal art on all four sides read as loose grey dashes.
  The interior stays walkable, which is what "a fenced yard, not a collider"
  means.
- **The demon door** is cropped to just its arch. Each state sprite is 549px
  wide because it includes both flanking braziers, and the door's footprint is
  only 4 tiles, so fitting the whole composite left the arch ~60px across — an
  unreadable slab in the forest. Cropped to the arch it fills its 4 tiles and
  reads as intended, and the braziers are drawn back at their own listed tiles.

Fixed two slicing bugs found by looking at the render rather than the data:

- The gridline detector was blanking **any** dark row or column that spanned a
  sheet, with no thickness limit. That erased the demon door's dark arch
  interior (a 40px column) and the dojo hall's roof (a 23px row). A real grid
  line is 1-3px, so the detector now requires a run of at most 4px. The dojo
  hall gained its whole roof back and went from 280px tall to 435px.
- The dojo sheet's row 0 was consequently mis-identified; corrected to
  hall / pagoda, then wall / torii / bamboo fence, then the yard and garden.

CHECK: `validate_scene.py` 312/312 — every structure on its exact rect, every
door tile walkable and connected to the square by flood fill, nothing overlapping
water, road or another footprint. `tools/verify_placement.py` draws every
footprint, collider and door over the map for visual confirmation.

## Phase 4 — the player  *** PLAYABLE ***

The game is playable from here:

```bash
.venv/bin/python -m game.main
```

WASD or arrows to walk, `E` or `space` to interact, `Esc`/`Q` to quit.

- Player sliced from `player_sheet.png`: 4 front idles, a 4-frame side walk
  mirrored for the opposite direction, 4 back frames, 3 portrait busts. He
  cycles his front idles slowly when standing still, so he lights his pipe and
  raises his staff instead of standing frozen.
- Movement is four-directional in pixels, not tiles, with **axis separation** so
  you slide along a wall instead of stopping dead on it, and no diagonal speed
  bonus. Collision uses a 12x8px feet box rather than the whole sprite, so his
  head can overlap the wall he is standing in front of.
- Camera follows with a light lerp and clamps to the map bounds.
- Interact system: nearest registered target within 2.2 tiles gets a soft pulsing
  ground ring and a small label, and `E` fires it. The well works already.
- Dialogue box with a portrait, name, and one line at a time typing out; the
  player is frozen while it is open.
- Spawns at the south road mouth, so the first thing you do is walk north into
  the square.

CHECK `tools/verify_walk.py`, headless: the scripted route visits 82 tiles,
reaches the market square (34 tiles inside it), crosses the bridge (10 bridge
tiles), and never once stands on a blocked tile. Then it shoves the player for
2 seconds into the pond from both sides, into the stream, into the forest twice,
and **into all 19 building colliders from below — 0 breaches.**
