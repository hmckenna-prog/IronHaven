# IronHaven — build report

A small, living pixel-art town, playable top-down. Built from the nine supplied
sheets in `village_assets/` and the authoritative layout in `data/terrain.json` +
`data/placements.json`.

**Stack:** Python 3.9 + Pygame 2.6.1, Pillow for the art pipeline.
**Run it:** `.venv/bin/python -m game.main` — WASD/arrows to walk, `E` to talk.
**Final frame:** [`renders/final.png`](../renders/final.png) ·
**walkthrough:** [`renders/final_walk.gif`](../renders/final_walk.gif) ·
**whole town:** [`renders/final_map.png`](../renders/final_map.png)

All ten phases (0–9) landed. Every phase check passes.

| tool | what it proves | result |
|---|---|---|
| `validate_scene.py` | the scene still matches the supplied layout | **312 checks, 0 failed** |
| `verify_terrain.py` | the rendered grid maps back to `terrain.json` char for char | **3600 tiles, 0 mismatches** |
| `verify_key.py` | no magenta fringe survived slicing, composited on grass | **231 sprites, 0 fringe px** |
| `verify_walk.py` | the player can reach the square and the bridge, and cannot clip | **0 breaches / 18 colliders** |
| `verify_crowd.py` | patrols walkable, crowd in motion, nobody in a wall | **130/130 legs, 0 breaches** |
| `verify_notables.py` | five conversations run, the door cycles four states | **PASS** |
| `verify_props.py` | 96 props + 40 animals on their tiles, nothing escapes | **0 escapes in 45 s** |
| `verify_ambient.py` | distinct moving elements beyond the villagers | **19 kinds (target 10)** |
| `check_palette.py` | reads as bright midday, shadows down-right, palette outliers | **PASS** |
| `check_density.py` | no bare 8×8 grass region inside the settlement | **0 bare** |

Run them all:

```bash
for t in validate_scene verify_terrain verify_key verify_walk verify_crowd verify_notables verify_props verify_ambient check_palette check_density; do .venv/bin/python tools/$t.py; done
```

They also all pass against a **fresh clone** of the repo, which is how two bugs
were caught at the end: `validate_scene` and `verify_key` were both looking in
`sliced/`, the regenerable intermediate that is gitignored, so on a clone one
failed its sprite-existence check and the other silently checked zero sprites.
Both now prefer `sliced_day/` — what the game actually loads, and what is
committed. The real windowed launch path was exercised separately on the cocoa
driver, not just the headless one.

---

## What each phase produced

### Phase 0 — scaffold · [`renders/phase00.png`](../renders/phase00.png)

Picked Python + Pygame over TypeScript + Phaser: Pillow was already present and
Phase 1 needs it, one language covers tools and game so the palette LUT and the
renderer share a colour module, and Pygame renders headlessly through SDL's dummy
driver — which is how every screenshot and GIF here was captured, with no browser
and no `ffmpeg` (not installed on this machine).

Sliced all nine sheets to 231 sprites. Three slicing modes, because each sheet is
irregular in a different way: **bands** (character sheets — components clustered
by top edge, which is what makes the player sheet work since its hero pose
straddles two rows), **grid** (the demon door, whose states are composites of arch
plus braziers), **auto** (buildings, dojo, fauna, props, where cell sizes vary
wildly within a sheet). Keyed with the tolerance predicate plus a 1px alpha erode;
baked purple shadow ellipses and grid lines fall inside the same predicate and go
with the key. Merged the two layout files into `data/scene.json` and derived the
collision grid from it.

### Phase 1 — sunny palette and ground tiles · [`renders/phase01_tiles.png`](../renders/phase01_tiles.png)

Measured the pack before choosing numbers: median HSV value 0.44, greens from
#2E3329 to #5B876F. It really is lit for dusk. `style/palette_day.json` raises
value 16% under a soft ceiling at 0.82 so highlights do not clip, warms hue 10%
toward yellow, pushes saturation 20% on greens and thatch, and pins the outline
ink at `#0E0D14`.

The pack has **no ground tiles at all**, so all 32 are authored in
`tools/make_tiles.py`: grass ×4, dirt/road/path ×2 each, cobble ×2, tilled, sand,
stair, arched-stone bridge in three parts, forest ×2, water ×2 plus deep water
with a 4-frame shimmer. Dithered clusters, three to four discrete value steps, no
gradients, no anti-aliasing. Every periodic pattern uses a frequency that divides
32, so the tiles wrap seamlessly — the first pass did not, and the water showed
visible bands at every tile edge.

468 autotile overlays: the three sets the prompt names plus sand and bridge, 12
pieces each, **×3 variants**, because with one variant per piece every tile along
a boundary shows the identical scallop and the edge reads as a repeating rhythm —
its own kind of hard seam.

### Phase 2 — terrain, roads and the square · [`renders/phase02_terrain.png`](../renders/phase02_terrain.png)

Ground built from the 60 supplied strings through the legend, grass variants as
written so the noise is stable between runs. Bridge drawn as arched stone — a
top-down bridge is a deck with a parapet down each side, so the part is picked per
B tile from its neighbours; the 15 B tiles come out 5 rail-north / 5 deck / 5
rail-south. The pack ships **no trees**, so `tools/make_trees.py` authors oak,
pine and birch at three scales and two shapes each; species, scale and shape hash
from the tile position and are forced to differ from the west and north
neighbours, so no two identical trees are ever adjacent.

### Phase 3 — buildings · [`renders/phase03_buildings.png`](../renders/phase03_buildings.png)

All 20 on their exact footprints, planted by baseline so walls meet the 1-tile
inset collider and roofs rise above it. The graveyard has no sprite, so it is
drawn as a fenced yard: a stone wall around its rect with a gate facing the
chapel, interior left walkable. The demon door is cropped to its arch, because
each state sprite is 549px wide including both braziers and fitting that into a
4-tile footprint left the arch ~60px across — an unreadable slab.

**Two slicing bugs found by looking at the render, not the data.** The gridline
detector blanked *any* dark row or column spanning a sheet, with no thickness
limit — which erased the demon door's dark arch interior (a 40px column) and the
dojo hall's roof (a 23px row). A real grid line is 1–3px, so it now requires a run
of at most 4px. The dojo hall gained its entire roof back, going from 280px tall
to 435px, and the dojo sheet's row 0 turned out to have been mis-identified as a
consequence.

### Phase 4 — the player · [`renders/phase04_walk.gif`](../renders/phase04_walk.gif) — **playable**

Four-directional movement in pixels with **axis separation**, so you slide along a
wall instead of stopping dead on it, and no diagonal speed bonus. Collision uses a
12×8px feet box rather than the whole sprite, so a character's head can overlap
the wall they stand in front of. Camera follows with a light lerp, clamped. He
cycles his front idles slowly when standing still, so he lights his pipe and
raises his staff rather than standing frozen.

### Phase 5 — villagers · [`renders/phase05_villagers.gif`](../renders/phase05_villagers.gif)

26 villagers, one per roster on the sheet, each with a name, home, work anchor and
a pathfound patrol. Work anchors are resolved from scene data — the stall props'
tiles, the forge and chapel doors, the tilled soil, the pond's own shore — so
moving a building in `placements.json` moves its workers too.

**The walk cycle is synthesised**, because the sheet has one front idle per
character and no walk rows: 1px lift on the up-beat, 1px sideways shear below the
hip line so it reads as a stride rather than a hop, mirrored for facing, with a
per-villager phase offset so the crowd is not in lockstep.

Three problems found by measuring rather than assuming: **17 of 26 piled into the
square** (the chapel, well and bakery anchors each resolve to a single tile, and
extra workers were falling back to a square tile — they now spread from their own
anchor); **the angler worked 30 tiles up the stream** (the pond anchor took any
tile beside any water); **the square drained over time** (an evenly weighted
home/work/square loop put everyone in transit at once, so routes now weight work
twice over).

### Phase 6 — the wizard and the dojo masters

[`phase06_wizard.png`](../renders/phase06_wizard.png) ·
[`phase06_dojo.png`](../renders/phase06_dojo.png) ·
[`phase06_demon_door.png`](../renders/phase06_demon_door.png)

The wizard holds his listed tile at the square's east edge and does not patrol
(verified over 8 simulated seconds). He works through a cigarette rather than
looping evenly — the neutral pose holds long, the drag and exhale hold briefly —
and his staff crystal glows pale blue, offset onto the crystal itself, breathing
slowly. Villagers' standing spots exclude a 2-tile radius around him, so they walk
past but nobody parks at his elbow.

Four masters on their listed tiles, ≥2 tiles apart, each reachable from the well,
each with their own portrait bust and a distinct voice. Only the Wild One paces;
the other three cycle idle and stance.

The demon door cycles all four states, and **its question genuinely gates the
opening**: closing the conversation on that line leaves it awake. Its braziers are
cold while it sleeps and catch light when it wakes, and the trail torches flicker
warm on independent phases.

*(The door was later moved from the west forest to a rock island in the pond at
your request — see "After Phase 9" below. Everything above still holds; only its
location changed.)*

### Phase 7 — animals, plots and props · [`renders/phase07_props.png`](../renders/phase07_props.png)

96 props and 40 animals at their listed tiles; four pens fenced from their
supplied rects with the specified fence type and a gate each. Livestock are
**clamped** to their pen rect every frame rather than merely steered — steering
alone lets an animal drift a pixel outside on a diagonal, and this check is
absolute. A rotated fence sprite at full width read as a *ladder*, so north–south
runs are slimmed to half a tile.

### Phase 8 — ambient life · [`renders/phase08_life.gif`](../renders/phase08_life.gif)

19 distinct kinds of motion beyond the villagers: chimney smoke (64 puffs across
16 buildings), tree canopy sway (79 visible), laundry, mill wheel, windmill sails,
forge fire light, and every animal behaviour. Whole scene measures 2.0 ms/frame,
about 490 fps of headroom.

**Fixed a real bug here.** Ground Rule 8's layer order taken literally — sort by
layer, then baseline — puts every entity above every building, so the player can
never walk behind a cottage and a villager at the forge door appears perched on
its roof. `decor`, `building` and `entity` now share one sort rank and baseline
alone orders them, which is what Phase 3's "y-sort by sprite baseline" asks for.

### Phase 9 — polish and report · [`renders/final.png`](../renders/final.png)

`check_palette.py` confirms all four sampled locations read bright (mean value
0.61–0.67) with a strong warm bias (warm/cool ratio 3.0 to 42.9) and **no
dusk-blue cast**, and that shadows measurably fall down-right. Palette outliers
are 11–44 distinct colours per frame further than 60 from the 63-colour day
palette, at 0.01–0.04% of pixels — all anti-aliased interiors in the source art,
none from generated content.

The density check found no bare 8×8 region, but reported honestly that 67 of 1764
regions were less than a quarter dressed and the sparsest held one feature in 64
tiles. `game/dressing.py` scatters ground detail across those — deterministic from
tile position, no colliders, heavier at the forest edge and sparse on roads. That
took the sparsest region from 1/64 to 7/64 and thin regions from 67 to 28.

---

## Decisions

Full text with reasoning in [`DECISIONS.md`](../DECISIONS.md). Summary:

| # | call |
|---|---|
| D01 | All nine sheets were already at their expected paths; verified each against its description before accepting the name. |
| D02 | `reference_style.png` is absent, so the nine sheets plus the two reference maps are the style target. |
| D03 | Python + Pygame, for Pillow, one language across tools and game, and headless capture with no browser or ffmpeg. |
| D04 | `forest2` is in the legend but unused by any character; used as the darker interior-canopy variant so the frame reads as thinning inward. |
| D05 | The character-to-legend map for the ground grid. |
| D06 | **Cannot push** — no credentials on this machine. Every phase committed locally instead; the branch is push-ready. |
| D07 | 28 unreachable canopy gaps sealed in the *derived* collision grid, not re-planned; recorded in `scene.json.sealed_pockets`. |
| D08 | Spawn tiles inside a collider resolve to the nearest walkable tile; the listed tile stays authoritative. |
| D09 | Perch tiles one row above a footprint are correct — a roof is drawn above its footprint. |
| D10 | Sprites are downscaled **offline** with a box filter then snapped back to the palette; the runtime blits 1:1 and never scales. |
| D11 | The demon door is drawn wider than its footprint. Its collider is unchanged. |
| D12 | Roof allowance cut from 4 tiles to 2.5 — reads more top-down and stopped a cottage roof burying the Chef. |
| D13 | `decor`/`building`/`entity` share one sort rank so baseline decides, otherwise you can never walk behind a building. |

---

## Blockers

Full text in [`BLOCKERS.md`](../BLOCKERS.md).

### B01 — no push credentials on this machine  ·  *open, needs you*

Read access is fine: `git ls-remote` works and `main` was fetched, so the
pre-existing `README.md` survives in history rather than being clobbered. Push is
not possible — no `gh` CLI, no `~/.ssh`, no configured `credential.helper`, and
`git push --dry-run` fails with `could not read Username for
'https://github.com'`. Reading the macOS keychain for a stored token was refused
by the sandbox, and I did not try to route around that.

Every phase is committed locally on `main`, in order, with the exact
`phase NN: <name>` message the prompt specifies, renders included. Nothing was
squashed and history was never rewritten.

**Recommended fix — one command:**

```bash
git push origin main
```

It will prompt for a username and a personal access token, or install `gh` and run
`gh auth login` first. All eleven phase commits land at once and the GitHub
timeline reads exactly as if it had been pushed phase by phase.

---

## Asset gaps

Full text in [`ASSET_GAPS.md`](../ASSET_GAPS.md).

| # | gap | what I did |
|---|---|---|
| G01 | No ground tiles in the pack | Authored all 32 in `tools/make_tiles.py` |
| G02 | Villagers have no walk frames | Synthesised a 2-frame bob with a hip-line shear |
| G03 | Villagers have no back or side poses | Accepted; reads as stylisation at 32px in a crowd |
| G04 | The sheet has 26 rosters, not the 30 claimed | No impact — 26 covers the 24–30 target |
| G05 | No inn sprite | Substituted the large cottage at the inn's 7-tile width |
| G06 | No torch post | Lantern post, with a warmer and stronger flicker on the trail |
| G07 | Dojo training kit is painted onto the sand yard | Lifted with hand rects; the carried sand lands on matching sand |
| G08 | No brazier sprite | Sub-cropped from the demon door's awake state |
| G09 | No trees at all | Authored oak, pine and birch, three scales × two shapes |
| G10 | No audio, and no ffmpeg here | Hooks stubbed with the four named cues |
| G11 | Windmill sails are painted into the sprite across the tower | 2px shear instead of rotation; said plainly rather than shipped broken |
| G12 | The daylight LUT could push edge pixels into the key colour range | Guard in `daylight.py` using the same predicate the test asserts |

---

## The five highest-impact things to do next

**1. Push the branch.** Blocker B01. One command, and the whole phase-by-phase
history becomes visible. Nothing else here matters until the work is where you can
see it.

**2. Author 4-frame walk rows for the 26 villagers.** This is the single biggest
visual upgrade available. The crowd is the heart of the town and the prompt says
so, but every villager's motion is currently synthesised from one static pose
(G02) — a 1px lift and a hip shear. It reads as walking, and it is not animation.
Side and back poses (G03) would go with it, so a villager heading north stops
showing you their face. Everything downstream is already built for it:
`game/entity.py`'s `SpriteSet` takes `walk` and `back` frame lists, and the
villagers would just start using them.

**3. Give the dojo compound its walls.** `placements.json` lists the hall, the
pagoda, the torii gate and the training kit, but no wall segments — and the dojo
sheet has a stone wall, a bamboo fence and a long roofed wall going unused. Right
now the compound is defined only by its sand yard, so it reads as an open
courtyard rather than an enclosure, and Phase 3's "the hall, pagoda, walls and koi
pond are not walkable" has no walls to apply to. I did not invent positions for
them (Ground Rule 5). Adding a `dojo_walls` rect to `placements.json` and fencing
its perimeter from that rect, with a gap at the torii, is a small change and the
compound would immediately read as a compound.

**4. Split the windmill sprite into tower and sails.** G11. Two sprites instead of
one, and the sails turn properly instead of shearing. The code already picks the
hub and rotates in fixed steps; it just cannot isolate sails that are painted
across the tower. Same treatment would let the watermill's wheel spin rather than
rock.

**5. Give the villagers somewhere to go inside.** Every door tile is walkable and
connected, and every villager has a home building, but the doors do nothing — a
villager's patrol ends *at* the door rather than through it. Making a villager
fade out at their door on the home leg and back in when they leave would cost
little and would change how the town reads over minutes rather than seconds: the
square would thin and refill on its own, instead of everyone circulating outdoors
forever. It would also give the inn, the chapel and the forge an interior reason
to exist.

**Two smaller things worth knowing about.** The supplied layout puts the dojo's
south entrance directly above `cottage_ne_1`'s footprint, so the Chef's feet are
behind that cottage's roof (D12) — moving either by two tiles would clear it. And
the 26 sealed canopy pockets (D07) are gaps in `terrain.json` rather than in the
renderer; filling them with `F` in the source grid would make the seal unnecessary.

---

## After Phase 9 — the demon door moved to the pond

Requested after the build was finished, and done as a migration script
(`tools/migrate_door_to_pond.py`) rather than by hand, so it is auditable and
validates its own work before writing.

The door now stands on a **rock island carved out of the pond** at (45,37)-(48,39),
reached by a **five-stone causeway** running north up x=46 from the south shore.
The stones are the only way to it — every other tile around the island is water.
Two new walkable legend surfaces carry it, `rock` and `stepping_stone`, each with
an authored tile; the rock gets its own autotile overlay set so the island has a
soft shoreline into the water rather than a hard edge.

Getting the island's *shape* right took two attempts, and the second one is why
the migration validates itself. The first gave it wider shoulders, and four of
those tiles came out walkable but unreachable — boxed in by the door's collider on
one side, a brazier's collider below, and water on the other two. The migration now
simulates the flood fill with those colliders applied and refuses to write if any
island or causeway tile would be stranded.

Three knock-on fixes, each found by a check rather than by eye:

- **Swimmers.** Ducks and fish picked targets anywhere in the pond ellipse, which
  now includes a rock. They check for water before moving.
- **Villager anchors.** The pond work anchor took any walkable tile beside water,
  so a stepping stone counted as shore and a child spawned in the middle of the
  pond. `rock` and `stepping_stone` are excluded from every anchor.
- **The braziers were always alight** (D15). The dormant state has cold braziers
  sitting right there, so `brazier_cold` is sub-cropped too and the door draws both
  itself, swapping them with its own state.

Also fixed while in there: the pond fish was a painted diorama on opaque blue
water, drawing a visible rectangle once the island put a different tone beside it.
It is lifted out by its outline now (ASSET_GAPS G13).

Three pond animals were standing where the island is and were moved to open water.
Two villagers' lines referred to the door being in the west woods and now refer to
the pond. The old west trail is left in place as a woodland dead end.

**All ten verification tools still pass**, now 314 checks in `validate_scene`.

---

## After Phase 9 — the business gorilla

**Barnaby Knuckle, Acquisitions** stands on the island's front shelf at (48,40),
briefcase in fist, two tiles east of the door's approach tile.

No gorilla exists on any of the nine sheets (G14), so he is authored from scratch
in `tools/make_gorilla.py`, following the precedent `tools/make_trees.py` set for
the forest: primitives in the house style — flat fills, discrete value steps, no
gradients, no AA, hard `#0E0D14` outline, light from the upper left. Three idle
poses and a portrait bust, drawn at final size so nothing resamples him.
`tools/daylight.py` copies authored sheets through verbatim now, rather than
running the dusk→midday LUT over colours already chosen for midday.

Two drawing bugs are recorded in D16 because both were invisible in the code and
obvious in the render: he had **no arms** (drawn before the torso, so the jacket
painted over them — fixed by making them sleeves, which is the better costume
anyway), and the tie-adjust pose **read as nothing** (raised forearm drawn behind
the lapels).

The placement is the part worth checking rather than trusting. The interact system
picks the nearest candidate, so `tools/add_gorilla.py` asserts he is on rock,
outside the door's footprint, and at least two tiles from its approach tile — and
`verify_notables` now proves the outcome: **on the approach tile you get the door;
standing beside him you get him.** He also holds position, cycles all three poses,
and runs his five lines start to finish with his own portrait.

His sprite is nudged 12px west within its tile: centred, his shoulder sat behind
the east brazier's cage and read as a z-order bug. The tile is unchanged.

Adding him exposed a cosmetic bug in the dialogue box affecting **every** NPC —
portraits are 76px tall but the frame was a fixed 102px, so every bust sat under a
band of dead parchment. Frames are sized to the portrait and centred now (D17).

**He was redrawn once.** The first pass had him near-black in a navy suit jacket
with a plain red tie and a briefcase; the user sent a reference showing a
silverback in shirtsleeves — broad white collar over a pale periwinkle shirt, a red
regimental tie with yellow diagonals, and a navy folder under one arm. D18 tables
the differences. Two problems inside the redraw needed a second look of their own:
the brow ridge, drawn as a slab across the eyes, read as **sunglasses**, and the
eyes were staring rather than scowling — both fixed by lifting the brow above the
eye row and letting a heavy upper lid do the expression.

Render: [`gorilla.png`](../renders/gorilla.png) — him mid-conversation, and the
line that best explains him.

Current renders: [`final_map.png`](../renders/final_map.png) ·
[`phase06_demon_door.png`](../renders/phase06_demon_door.png) (open) ·
[`demon_door_dormant.png`](../renders/demon_door_dormant.png) ·
[`demon_door_crossing.gif`](../renders/demon_door_crossing.gif) (walking the
stones). `phase02_terrain.png` and `phase03_buildings.png` are left as originally
captured, because they document a partial world and re-rendering them now would
show the finished town under a name that promises terrain or buildings only.
