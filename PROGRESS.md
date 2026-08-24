# PROGRESS

| phase | name | status | check | render |
|---|---|---|---|---|
| 0 | scaffold | done | window opens, validate_scene 312/312 | `renders/phase00.png` |
| 1 | sunny palette and ground tiles | done | curved path + pond with a bay, 0 hard seams | `renders/phase01_tiles.png` |
| 2 | terrain, roads and the square | done | 3600 tiles 0 mismatches, flood fill 2346/2346 | `renders/phase02_terrain.png` |
| 3 | buildings | done | 20/20 on exact rects, doors walkable and connected | `renders/phase03_buildings.png` |
| 4 | the player | **done - PLAYABLE** | reaches square + bridge, 19 colliders 0 breaches | `renders/phase04_walk.gif` |
| 5 | villagers | done | 26 in motion, 130/130 legs walkable, 0 breaches | `renders/phase05_villagers.gif` |
| 6 | the wizard and the dojo masters | done | all 5 conversations run, door cycles 4 states | `renders/phase06_*.png` |
| 7 | animals, plots and props | done | 96 props + 40 animals on their tiles, 0 escapes in 45s | `renders/phase07_props.png` |
| 8 | ambient life | done | 19 kinds of motion beyond the villagers (target 10) | `renders/phase08_life.gif` |
| 9 | polish and report | done | 10/10 tools pass, 0 bare regions, no blue cast | `renders/final.png` |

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

## Phase 5 — villagers

26 villagers, one per sprite on the sheet, each with a name, a home building, a
work anchor and a patrol. Rosters and dialogue in `game/roster.py`.

**The walk cycle is synthesised.** The sheet has one front idle per character and
no walk rows (ASSET_GAPS G02), so `game/villagers.py` builds motion from that
single frame: the sprite lifts 1px on the up-beat, the part below the hip line
shifts 1px sideways so it reads as a stride rather than a hop, the whole sprite
mirrors for facing, and every villager carries a phase offset so the crowd does
not bob in lockstep. Standing villagers also shift their weight occasionally
rather than freezing.

- Work anchors are **resolved from scene data**, never hardcoded: the stall
  props' tiles, the forge's and chapel's door tiles, the tilled soil for the
  fields, the pond's own shore, the flower planters and beehives for the orchard.
  Move a building in `placements.json` and its workers follow.
- Patrols are pathfound with A* on the real walkable grid (`game/pathing.py`),
  four-connected so nobody cuts diagonally through a building corner.
- Villagers steer around the player and each other with a separation force, and
  repath when the crowd blocks them, instead of clipping through.
- Every villager has real dialogue written for their trade and age — the shepherd
  counting an idiot ewe, the innkeeper on the wizard's tab, a toddler whose entire
  vocabulary is "Duck!"

Three problems found and fixed by measuring rather than assuming:

1. **17 of 26 piled into the square.** The chapel, well and bakery anchors each
   resolve to a single tile, and extra workers were falling back to a square
   tile. Now they spread outward from their own anchor, keeping the density where
   the prompt asks for it.
2. **The angler worked 30 tiles up the stream.** The pond anchor was every
   walkable tile adjacent to any water; restricted to the pond ellipse.
3. **The square drained over time.** An evenly weighted home/work/square loop put
   everyone in transit at once and a capture ten seconds in showed an empty
   middle. Routes are now weighted toward work (work twice, a tile beside it
   once, the square once, home once).

Also gave props their colliders here rather than waiting for Phase 7, because a
villager spawned standing inside the well. 93 tiles blocked, with a guard that
never lets a prop collider land on a doorway or the tile in front of one.

CHECK `tools/verify_crowd.py`: 26 villagers, spawn tiles all distinct, walkable
and on legal surfaces; **130 of 130 patrol legs walkable end to end**; over a
10-second window all 26 spend time walking and all 26 move a real distance;
**0 collider breaches**; the square area holds 14-21 villagers throughout
(target 13-17 once the prompt's separate stall and well counts are summed);
6 children, 5 of them at the well, orchard or pond.

## Phase 6 — the wizard and the dojo masters

**The wizard** stands at (34,27), the east edge of the market square, exactly where
`placements.json` puts him. He does not patrol — verified: he holds position over
8 simulated seconds. He works through a cigarette rather than looping evenly: the
neutral pose holds long, the drag and exhale hold briefly, so it reads as smoking
rather than as an animation. His staff crystal throws a pale blue glow, offset onto
the crystal itself rather than his chest, breathing slowly so the eye goes to him.
Villagers' standing spots exclude a 2-tile radius around him — they still walk
past, but nobody parks at his elbow, which is what "clear space around him" rules
out. Five lines, dry and world-weary, not a quest-giver.

**The four masters** hold the dojo compound, each on the tile the layout gives
them: the Abbot on the hall porch, the Scribe under the pine, the Wild One loose
in the middle of the sand yard, the Chef by the gate. All four are at least 2
tiles apart so each is separately approachable, and each is reachable on foot from
the well. The Wild One paces a loop derived from the dojo yard rect; the other
three hold position and cycle between their idle and martial-stance frames —
verified: only the Wild One moves over 10 seconds. Each uses the portrait bust
from their own row in the dialogue box, and each has a distinct voice: the Abbot
talks about the whole before the parts, the Scribe uses one line where others use
five, the Wild One tells a story about a koi pond and enjoys it more than you do,
the Chef explains balance as salt.

**The demon door** cycles all four states. Dormant until the player is within 3
tiles — verified it stays dormant at 14 tiles and wakes on the approach tile.
Interact makes it speak. Its fourth line is a question and the dialogue **holds
there**: closing without answering leaves it awake, and only pressing on past the
question opens it. Once open the portal swirls and spills faint blue light on the
ground. Its braziers at (4,22) and (9,22) and the trail torch posts at (6,25) and
(7,27) light with it and flicker warm, on independent phases.

Two visual calls logged as D11 and D12: the door is drawn wider than its footprint
(its collider is unchanged) because the open state's detail did not survive the
downscale, and the roof allowance came down from 4 tiles to 2.5, which reads more
top-down and stopped a cottage roof burying the Chef.

CHECK `tools/verify_notables.py`: all five conversations run first line to last,
every master in the compound and reachable and separately approachable, only the
Wild One moves, and the door cycles dormant → awake → speaking → open with all
four states rendering and the question actually gating the opening. **PASS.**

## Phase 7 — animals, plots and props

All 96 props and all 40 animals at the tiles `placements.json` gives them. The
well dead centre of the square, four stalls facing inward, crates and barrels and
benches, notice board and signpost, lantern posts down the main roads, braziers
and torch posts on the demon door trail, the dojo's stone lanterns and training
kit, anvil and bellows and woodpile at the forge, hay cart and haystack and
troughs, laundry lines, flower planters, beehives, gravestones behind the chapel,
and ground detail heavier at the forest edge.

The four pens are fenced from their supplied rects with the fence type the prompt
specifies — split-rail for the pasture and paddock, picket for the smaller runs —
each with a gate. A rotated fence sprite at full width read as a **ladder**, so
the north-south runs are slimmed to half a tile, which reads as a fence line seen
along its length. Same fix applied to the graveyard wall.

Animal behaviour is per the supplied `behavior` field. Livestock are **clamped**
to their pen rect every frame rather than merely steered toward it — steering
alone lets an animal drift a pixel outside on a diagonal, and the check here is
absolute. Ducks and fish are clamped to the pond ellipse, birds hold their roof
ridge with a small hop, butterflies drift over the flower beds, dogs and cats
roam the paths respecting the collision grid. The 2-frame pairs the sheet supplies
outright — sheep grazing, hens pecking, dogs sitting and standing — are used as
real animation.

CHECK `tools/verify_props.py`: 96/96 props and 40/40 animals on their listed
tiles; no prop collider on a doorway or the tile in front of one and every door
tile still walkable; over **45 simulated seconds, 0 livestock outside a pen, 0
swimmers out of the water, 0 birds off their roofs**; all four pens fenced with
exactly the expected segment count and a gate each. **PASS.**

## Phase 8 — ambient life

19 distinct kinds of motion beyond the villagers, against a target of 10:

chimney smoke (64 puffs across 16 occupied buildings) · tree canopy sway (79
visible) · laundry swaying · the mill wheel · the windmill's sails · forge fire
light · sheep and lambs · cattle · pigs · chickens pecking · dogs · cats · ducks
on the pond · fish in the pond · birds on the roofs · butterflies · the wizard
smoking · the dojo masters · the demon door.

- Chimneys are derived from each building's footprint, not hardcoded: four puffs
  per chimney at different ages, rising, drifting and fading. Deliberately thin —
  against a bright midday sky, opaque grey circles read as blobs stuck to the roof.
- The canopy sway is a real 2-frame shear of each tree's crown, on a per-tree
  phase so the forest is not a marching band. The trees moved from static items to
  a culled provider for this; measured cost is 2.0 ms/frame for the whole scene,
  about 490 fps of headroom.
- The forge throws a warm pool of light on the ground on a two-frequency flicker.
- Audio is stubbed with the four cues the prompt names (ASSET_GAPS G10): the pack
  ships no sound and there is no ffmpeg here.
- The windmill's sails shear rather than rotate (ASSET_GAPS G11). They are painted
  into the sprite and cross the tower, so rotating that band drags the tower cap
  round with it. Said plainly rather than shipped broken; the watermill's wheel
  does move properly because it exists as its own sub-cropped sprite.

Found and fixed a real bug here (DECISIONS D13): taking Ground Rule 8's layer
order literally meant every entity drew above every building, so you could never
walk behind a cottage and a villager at the forge door sat on its roof. `decor`,
`building` and `entity` now share one sort rank and baseline alone orders them,
with ground below and overhang above.

CHECK `tools/verify_ambient.py`: samples every render item over a 5-second window
and counts those that change position or image, grouped by kind. **19 kinds, PASS.**

## Phase 9 — polish and report

- `tools/check_palette.py` confirms the frame reads as bright midday at four
  locations: mean value 0.61-0.67, warm/cool pixel ratio 3.0 to 42.9, **no
  dusk-blue cast anywhere**. It also measures shadow direction by sampling the
  ground either side of upright props and confirms they fall down-right — which
  they did not at first, because the offset was 2px and undetectable. It is now a
  fifth of the shadow's width.
- Palette outliers: 11-44 distinct colours per frame further than 60 from the
  63-colour day palette, at 0.01-0.04% of pixels — all anti-aliased interiors in
  the source art, none from generated content.
- `tools/check_density.py` found no bare 8x8 grass region, and reported honestly
  that 67 of 1764 regions were under a quarter dressed with the sparsest holding
  one feature in 64 tiles. `game/dressing.py` scatters ground detail across them:
  deterministic from tile position, no colliders, heavier at the forest edge and
  sparse on roads. Sparsest region went 1/64 -> 7/64, thin regions 67 -> 28.
- `docs/REPORT.md` written; README points at it and at the final renders.

**All ten verification tools pass.**

## After Phase 9 — the demon door moved to the pond (requested)

The door now stands on a rock island carved out of the pond at (45,37)-(48,39),
reached by a five-stone causeway up x=46 from the south shore at (46,46). The
stones are the only way to it. Two new walkable surfaces, `rock` and
`stepping_stone`, each with an authored tile; rock gets its own autotile overlay
set so the island has a soft shoreline.

Done as `tools/migrate_door_to_pond.py`, which validates its own work — including
simulating the flood fill with the door's and braziers' colliders applied, after a
first island shape left four tiles walkable but unreachable.

Knock-ons handled: swimmers check for water before moving; `rock` and
`stepping_stone` are excluded from villager work anchors; the braziers are now cold
when the door sleeps (`brazier_cold` sub-cropped from the dormant state); the pond
fish is lifted off its painted background by its outline; three displaced pond
animals moved to open water; two villagers' lines rewritten; the Phase 6 capture
route crosses the pond.

**All ten tools still pass** — `validate_scene` now 314 checks, 0 failed.

## After Phase 9 — the business gorilla (requested)

**Barnaby Knuckle, Acquisitions** now stands on the demon door's island at
(48,40), briefcase in fist, treating a nine-hundred-year-old talking portal as an
underperforming asset.

No gorilla exists anywhere in the pack (ASSET_GAPS G14), so he is authored from
scratch in `tools/make_gorilla.py` — primitives in the house style, at final size
(50px, a head over the villagers), three idle poses and a portrait bust.
`tools/daylight.py` now copies authored sheets through verbatim instead of running
the dusk→midday LUT over colours already picked for midday. Placed by
`tools/add_gorilla.py`, which validates that he is on the island's rock, outside
the door's footprint, and far enough from its approach tile to be separately
interactable.

`verify_notables` was extended to hold him to the same standard as the supplied
five, including the interaction check: **on the approach tile you get the door,
standing beside him you get him.**

Also fixed while in there: portraits are framed at their own size in the dialogue
box and centred, instead of sitting under a band of dead parchment (D17). That
affected every NPC, not just him.

**All ten tools pass** — `validate_scene` now 315 checks, 0 failed.

## After Phase 9 — the browser build (pygbag)

Compiles to WebAssembly and deploys as a static site. Three changes plus one
optimisation (DECISIONS D19):

- **`game/fonts.py`** — six `SysFont` calls would have rendered nothing in wasm.
  Everything routes through pygame's bundled face now, which also makes text
  identical on every platform.
- **`App.run_async`** — awaits once per frame so the browser can paint.
- **`Terrain.bake`** — the real de-risk. ~845 of a frame's ~1,054 blits were
  static ground, now composed once into a single surface: **276 blits/frame,
  1.34 ms native**, and verified pixel-identical (0 of 425,984 pixels differ).
- **`tools/build_web.py`** — stages only what the game reads (1.9 MB, vs shipping
  `.git` and the source sheets), builds a 3.6 MB deployable, serves on the LAN
  address to dodge pygbag's localhost dev mode.
- **`.github/workflows/web.yml`** — rebuilds the art from the nine sheets, runs
  the verification suite, publishes to Pages only if it passes.

**Verified:** build works, entry point correct, desktop unchanged, all ten tools
pass. **Not verified:** I have never seen it render — the browser available here
issues no requests at all to the pygame-web CDN. One run on a real browser is the
next step. See D20.
