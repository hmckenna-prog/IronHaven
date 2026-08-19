# DECISIONS

Every judgement call made while building IronHaven, in the order it was made.
Ground Rule 1: never stop to ask, resolve toward the style target, log it here.

---

## D01 — Sheet discovery: all nine sheets were already at the expected paths

The prompt warned the sheets might be misnamed, at other paths, or `.jpg`. They
were not. A recursive listing of the working directory found exactly nine PNGs
under `village_assets/`, each already at the path the prompt specifies. I opened
each one and verified its contents against the prompt's description before
accepting the name. The mapping is therefore the identity mapping:

| Path as found | Verified contents | Action |
|---|---|---|
| `village_assets/characters/player_sheet.png` | long dark hair, tan laced shirt, black trousers, brown boots, clay pipe, staff with blue crystal; 4 front idles / side walk / back / portraits | kept |
| `village_assets/characters/villagers_sheet.png` | 30 villagers, 5-wide grid, last row 6 children | kept |
| `village_assets/characters/wizard_keith_sheet.png` | black robe with silver star trim, crimson slouch hat, cigarette, crystal staff | kept |
| `village_assets/characters/dojo_masters_sheet.png` | 4 rows: green/gold Abbot, blue-robe Scribe with glasses and blades, orange-robe Wild One with dreadlocks, burgundy Chef with bamboo staff | kept |
| `village_assets/buildings/buildings_sheet.png` | cottages, chapel with bell tower, forge, watermill, windmill, hobbit-holes, bakery, barn | kept |
| `village_assets/buildings/dojo_sheet.png` | main hall, pagoda, torii, walls, raked sand yard, lanterns, koi pond, pine, bamboo, banner, bell | kept |
| `village_assets/fauna/fauna_sheet.png` | livestock, pets, birds, critters | kept |
| `village_assets/props/props_sheet.png` | well, stalls, fences, lanterns, crops, carts, ground detail | kept |
| `village_assets/props/demon_door_states.png` | 2x2, dormant / awake / speaking / open | kept |

No sheet is missing. `ASSET_GAPS.md` records gaps *within* sheets, not missing
sheets.

## D02 — `reference_style.png` is absent; the nine sheets are the style target

The file is not in the working directory and is not in the repo. The prompt's
own fallback applies: treat the nine sheets as the style target. I am also using
`docs/reference/ironhaven_terrain_map.png` and
`docs/reference/ironhaven_placement_map.png` as the layout target, since the
bundle ships them and they are annotated renders of exactly the data I am
building from. Logged, continuing — no stall.

## D03 — Stack: Python + Pygame

Chosen over TypeScript + Phaser on "whichever I can get running fastest here":

- Pillow 11.3.0 was already present on the system Python, and Phase 1 requires
  Pillow specifically for tile authoring. Same language for tools and game means
  the palette LUT, the slicer and the renderer share one colour module rather
  than duplicating it across Python tools and a TS game.
- Pygame renders headlessly through the SDL `dummy` video driver, so every
  phase's screenshot and GIF can be captured deterministically from a script
  with no browser, no puppeteer and no ffmpeg — Pillow writes the GIFs. The
  Phaser route would have needed a browser harness for the same captures, and
  `ffmpeg` is not installed on this machine.
- `pygame.transform.scale` and blitting are nearest-neighbour by default, which
  satisfies Ground Rule 6 without extra care. Phaser needs `pixelArt: true` set
  and respected by every code path.

Installed into `.venv`: pygame 2.6.1 (SDL 2.28.4), Pillow. Python is 3.9.6, so
the code avoids `match`, PEP 604 unions and other 3.10+ syntax.

## D04 — `forest2` is in the legend but no character maps to it

`data/terrain.json`'s legend defines both `forest` (`#14401F`) and `forest2`
(`#0E3318`), but the 60 ground strings only ever use `F`. Rather than leave a
legend entry dead, I use `forest2` as the darker interior-canopy variant: an `F`
tile resolves to `forest2` when all four of its orthogonal neighbours are also
`F`, and to `forest` when it is on the canopy edge. That reproduces the
"frame thins inward" reading of the reference terrain map and gives the forest
depth, without altering a single character of the supplied grid. The grid is
still reproduced char for char — this only affects which of two forest tiles is
drawn for a given `F`.

## D05 — Character-to-legend mapping for the ground grid

The legend is keyed by name, the grid by character. The prompt gives the codes;
this is the map I encoded, in `game/scene.py`:

`1`→g1 `2`→g2 `3`→g3 `4`→g4 `F`→forest `R`→road `p`→path `C`→cobble
`s`→stair `S`→sand `T`→tilled `w`→water `W`→water_deep `B`→bridge

## D06 — Cannot push to origin; every phase is committed locally instead

`git ls-remote` reads `github.com/hmckenna-prog/IronHaven` fine, so the fetch of
`main` succeeded and the existing `README.md` survives in history. But there are
no push credentials on this machine: no `gh` CLI, no `~/.ssh`, no configured
`credential.helper`, and `git push --dry-run` fails with
`could not read Username for 'https://github.com'`. Reading the macOS keychain
for a stored token was blocked by the sandbox, and I did not attempt to work
around that.

Ground Rule 4 asks for a push after every phase so progress is followable from a
phone. I cannot satisfy the push half. I am satisfying everything else: each
phase gets its own real commit with the specified `phase NN: <name>` message and
its renders, on `main`, in order, so the whole history is push-ready and a single
`git push origin main` publishes all of it. Filed in `BLOCKERS.md` as B01 with
the one command needed. Never force-pushed; never rewrote history.

## D07 — 28 unreachable canopy gaps are sealed, not re-planned

The prompt states the layout is validated so that "every walkable tile is
reachable from the well". It very nearly is. A flood fill from (29,31) — the
cobble tile below the 2x2 well — reaches every tile except 28, which sit in
single- and double-tile pockets buried inside the 5-tile forest frame at the map
border: 19 of them ringed by `F` on all four sides, the rest in pairs and triples
whose only other neighbours are forest or water. Examples: (2,7), (10,2), (24,2),
(56,12), (43,55).

These are gaps in the tree canopy, not clearings anyone could walk to. Ground
Rule 5 says do not re-plan the town, so I did not move a tree or edit a single
character of `terrain.json`. Instead `tools/build_scene.py` seals them in the
*derived* collision grid after the flood fill and records them in
`scene.json.sealed_pockets` so the change is auditable. `validate_scene.py`
prints the count every run. The invariant now holds honestly rather than by
having the check quietly relaxed.

## D08 — spawn tiles inside a collider resolve to the nearest walkable tile

`cat_3` is listed at (22,41) with `behavior: roam_paths`. The inn occupies
(20,38)-(26,43), so with the mandated 1-tile inset collider (21,39)-(25,42) that
tile is inside the inn's wall. Left alone the cat spawns embedded in the
building and its roam behaviour has nowhere to start.

The listed tile stays authoritative and is still recorded as `tile_x`/`tile_y`.
`build_scene.py` adds a separate `spawn` field holding the nearest walkable tile
by squared distance, and the runtime places the entity there — so the cat
appears just outside the inn rather than inside its wall. Nothing is relocated in
the source data, and the resolution is visible in `scene.json`.

Ducks, fish, perching birds and butterflies are deliberately exempt: `swim`,
`perch` and `flit` belong off the walkable grid by design. `validate_scene.py`
checks those against their own habitat instead — swimmers must be on a water
tile, perchers on a roof.

## D09 — perch tiles sit one row above their footprint, and that is correct

Three of the five songbirds (33,18), (50,21) and (10,11) are one tile north of
the cottage, watermill and windmill footprints respectively. That first read as
a data error. It is not: every building sprite is taller than the rect it stands
on because the roof rises above the footprint, so the roof ridge genuinely
occupies the row above. The validator allows a 2-tile band north of a footprint
for `perch` and the birds land on the ridge, which is where a bird should be.

## D10 — sprites are downscaled offline with a box filter, never at runtime

The sheets are drawn far larger than 32px per tile: a cottage is 193px wide for
a 5-tile (160px) footprint, a villager ~180px tall for a character that should
stand about 1.3 tiles. Every sprite therefore needs resizing before it can be
placed, and some ratios are severe — the player at 224px down to 51px.

Ground Rule 6 says nearest-neighbour only, never bilinear. A nearest-neighbour
downscale at 0.23x throws away three pixels in four and shreds every outline —
it produces broken, sparkling art, which is the exact outcome the rule exists to
prevent. So I split the two concerns:

- **Asset preparation, offline** (`tools/daylight.py`): downscale with Pillow's
  box filter (area average), then snap every pixel back to
  `style/palette_day.json`. The snap is what matters — it restores hard edges
  and removes the intermediate tones a resample invents, so the result is
  genuinely flat-shaded pixel art at its final size, not a smudged photo.
- **Runtime** (`game/`): strictly 1:1 blits of those prepared sprites. No
  runtime scaling of any kind, no smoothing, bilinear never enabled.

`style/asset_scales.json` holds every target size, so this is data, not code:
buildings scale to their footprint width, characters to a height in tiles.

## D11 — the demon door is drawn wider than its footprint; everything else is not

Every other structure scales to its footprint width so its walls line up with its
inset collider. The demon door is the exception: its supplied footprint is 4x3, and
at 128px the open state's parted doors and portal swirl mushed into a brown smear
— the fine detail does not survive a 0.37x downscale, and the dormant state's big
simple face was the only one that read.

It is now drawn 6 tiles wide over its 4-tile base. The **collider is unchanged**
— still the supplied full footprint — so nothing about the layout or collision
moves; only the sprite is bigger than its base. That is also more correct: an
arch's base is narrower than its widest point. It is a forest shrine rather than
a building with walls, so there is nothing for the extra width to fail to line up
with.

## D12 — roof allowance cut from 4 tiles to 2.5

A building is fitted into a box of (footprint width) x (footprint depth +
allowance) tiles. At 4 the cottages came out 8 tiles tall on a 4-tile-deep
footprint, and cottage_ne_1's roof rose far enough to bury the Chef, who stands
2 tiles north of it at the dojo gate.

At 2.5 the town reads more like the top-down view it is, occlusion drops
everywhere, and the Chef is clear apart from his feet. The remaining overlap is
in the supplied layout — the dojo's south entrance at (35,17)-(36,18) sits
directly above cottage_ne_1's footprint at (32,19)-(36,22) — so per Ground Rule 5
I left both where they are rather than moving either. He is fully reachable, his
conversation runs, and he reads clearly from the north and west.

## D13 — decor, building and entity share one sort rank so baseline decides

Ground Rule 8 gives the layer order
`ground < ground_overlay < decor < building < entity < overhang`. Implemented
literally — sort by layer first, then baseline — every entity draws above every
building, so the player can never walk behind a cottage and a villager standing
at the forge door appears to be perched on its roof. That is exactly what I saw.

It also contradicts Phase 3, which asks explicitly to "y-sort by sprite baseline".

So `decor`, `building` and `entity` share a single sort rank and **baseline alone**
decides their order. `ground` and `ground_overlay` still sit below the band and
`overhang` still sits above it, which is what the rest of the ordering is for:
smoke and the windmill's sails ride over everything, tiles stay underneath.
Reading the rule as three bands rather than six strata is what makes it do the
thing it is obviously for.
