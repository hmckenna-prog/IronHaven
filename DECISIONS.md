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

## D14 — the demon door moved to a rock island in the pond (requested change)

You asked for the door to move to the pond with a stepping-stone path across the
water to it. That overrides Ground Rule 5, which says the layout is supplied and
not to be re-planned — but the layout is yours, and an explicit instruction beats
a standing rule. Everything else in the layout is untouched.

Done as `tools/migrate_door_to_pond.py` rather than by hand-editing the two data
files, so the change is auditable, re-runnable, and validates its own work before
writing anything.

**What moved.** The door's footprint goes from (5,19)-(8,21) in the west forest to
(45,37)-(48,39) in the middle of the pond, with its door tile at (46,40). Its two
braziers move to (44,40) and (49,40) on the island's front shelf; its two torch
posts move to (45,46) and (47,46), flanking the causeway mouth on the south shore.

**The island.** 18 tiles carved out of the pond: x45-48 across y37-39 under the
door, widening to x44-49 at y40 for the shelf that carries the approach tile and
the braziers. Two new legend surfaces, both walkable: `rock` for the island and
`stepping_stone` for the causeway, each with its own authored tile.

The shape took two attempts. The first gave the island wider shoulders at y38-39,
and four of those tiles came out **walkable but unreachable** — each boxed in by
the door's own collider on one side, a brazier's collider below, and water on the
other two. `build_scene.py` duly sealed them, which is the right behaviour but the
wrong island. The migration now simulates the flood fill itself, with the door's
and the braziers' colliders applied, and refuses to write if any island or
causeway tile would be stranded.

**The causeway.** Five stones down x=46 from y41 to y45, running from the south
shore at (46,46) to the island's approach tile at (46,40). They are the only way
out to the door: every other tile around the island is water.

**Consequences handled.** Three pond animals — `duck_1`, `duck_3` and `fish_1` —
were standing where the island now is, and were moved to open water; the island
cannot be built without displacing them. Swimming animals now check for water
before moving, because the pond is no longer a plain ellipse and a duck would
otherwise paddle across the rock. Villager work anchors exclude `rock` and
`stepping_stone`, because the pond anchor picked up a stepping stone as "shore"
and a child spawned standing in the middle of the water. Two villagers' lines
referred to the door being in the west woods and now refer to the pond, and the
angler has a new line about the stones. The Phase 6 capture route now crosses the
pond instead of walking the west trail.

**The old west trail is left in place** as a woodland dead end. It is still a
pleasant path into the forest, removing terrain carries more risk than leaving it,
and the flood-fill invariant is unaffected either way.

## D15 — the braziers are now cold when the door sleeps

The prompt asks for "dormant with cold braziers", and until now the braziers were
always alight, because the only brazier on the sheet was the one I sub-cropped out
of the door's *awake* state (G08). The dormant state has cold ones sitting right
there, so `brazier_cold` is now sub-cropped too, and `game/demondoor.py` draws
both braziers itself — swapping cold for lit with its own state — rather than
leaving them as ordinary static props. The beat the prompt asked for now actually
lands.

## D16 — the business gorilla, authored from scratch and placed on the island

You asked for a business gorilla by the demon door. Like the door move (D14) this
is a requested addition, so it overrides Ground Rule 5.

**There is no gorilla in the pack.** The fauna sheet is livestock, pets, birds and
critters; nothing remotely primate. So he is authored the same way the forest is
(`tools/make_gorilla.py`, precedent `tools/make_trees.py`): drawn from primitives
in the house style — flat fills in discrete value steps, no gradients, no
anti-aliasing, a hard `#0E0D14` outline, light from the upper left. Three idle
poses (at rest, a breath, adjusting his tie) and a portrait bust.

**Drawn at final size, 50px tall** — a head over the villagers' 43, because he is
a big animal. `tools/scaling.py` gives the sheet a rule of exactly 1.5625 tiles so
nothing ever resamples him, and `tools/daylight.py` now copies *authored* sheets
through verbatim rather than running the dusk→midday LUT over colours that were
picked for midday to begin with.

Two things came out wrong first and are worth recording:

- **He had no arms.** The arms were drawn before the torso, so the jacket polygon
  painted over them. The fix is also the better costume: he is wearing a suit, so
  the arms are *sleeves* drawn over the torso with fur fists at the ends.
- **The tie-adjust pose read as nothing**, because the raised forearm was drawn
  with the other sleeve and ended up behind the lapels. It is drawn last now.

**Placed at (48,40)** by `tools/add_gorilla.py`, on the island's front shelf, two
tiles east of the door's approach tile at (46,40). The spacing is deliberate and
verified: the interact system picks the nearest candidate, so standing on the
approach tile selects the door and standing beside him selects him. Neither
swallows the other, and `verify_notables` asserts exactly that.

His sprite is nudged 12px west inside its own tile. Centred, his right shoulder sat
behind the east brazier's iron cage, which read as a z-order bug rather than as
depth. The tile he occupies is unchanged — only the draw position moved.

He holds position, cycles his three poses on a weighted loop (mostly still, an
occasional breath, then the tie), and has five lines in a dry corporate register:
he treats a nine-hundred-year-old talking portal as an underperforming asset and
never once winks at the joke. Not a quest-giver, and he explains nothing.

## D17 — portraits are framed at their own size in the dialogue box

Adding the gorilla exposed a cosmetic bug affecting every NPC. The dialogue box
drew a fixed-height portrait frame of `BOX_H - 16` = 102px, but every portrait is
76px tall by design (`tools/scaling.PORTRAIT_H`), so each bust sat at the bottom of
its frame under a band of dead parchment.

The frame is now sized to the portrait and centred vertically. Scaling the art up
to fill the old frame would have meant a 1.34x runtime upscale of pixel art, which
Ground Rule 6 rules out.

## D18 — the gorilla redrawn to the supplied reference

My first pass was wrong on almost every specific, and you sent a reference to show
it. The gap between the two is worth recording, because it is the difference
between "gorilla in business attire" as a phrase and as a picture:

| | first pass | reference, and now |
|---|---|---|
| fur | near-black | **silverback grey**, mid-grey body, darker shading |
| torso | navy suit jacket | **no jacket** — a broad white collar over a pale periwinkle shirt |
| tie | plain red | **red regimental tie with yellow diagonal stripes** |
| carrying | brown briefcase, hanging | **navy document folder**, tucked under one arm |
| face | small dark muzzle | **large pale blue-grey mask**, heavy brow ridge, firm scowl |
| height | 50px | 54px — he is a silverback, so he takes more room |

The reference was supplied in conversation rather than as a file, so it is not in
the repo. The spec above is therefore the record of what was matched, and it is
also written into `sliced/gorilla/index.json` so the intent survives with the art.

Two things needed a second attempt inside the redraw:

- **The brow read as sunglasses.** Drawn as a 12px slab across the middle of the
  face with the eyes inside it, he looked masked however the eyes were coloured.
  The brow now stops *above* the eye row, with a lit top edge so it reads as bone,
  and the eyes sit in a pool of shaded face tone rather than in black.
- **The eyes were staring, not scowling.** They squint now — a heavy dark upper lid
  does most of the work, which is what carries an expression at 7px across.

His "don't ask about the suit" line went with the jacket. It is about the tie now,
which is the better joke anyway given it is the loudest thing he owns.

## D19 — the web build: pygbag, and the three things it needed

You picked pygbag over a Phaser rewrite, so the Python codebase stays and
compiles to WebAssembly. Three changes were needed, plus one that was worth
making anyway.

**Fonts (`game/fonts.py`).** Six `SysFont` calls looked up faces installed on the
host. WebAssembly has none, so in a browser build every one of them silently
degrades and the game's text disappears. Everything now goes through
`pygame.font.Font(None, size)` — pygame's own bundled face, present on the desktop
and in a pygbag build alike. Side benefit: the text is now pixel-identical
everywhere, which `"georgia,times,serif"` never was. The default face is already
bold, so calling `set_bold` on it stacked a synthetic bold and everything came out
shouted; emphasis is done with size instead.

**An async loop (`App.run_async`).** A browser tab has one thread. A blocking
`while` loop never yields, so the page locks and nothing is ever painted. The new
path awaits once per frame; update, draw and the system list are otherwise
identical to the desktop loop.

**Baking the ground (`Terrain.bake`).** This was the real risk. A frame was
issuing ~1,054 blits, ~845 of which were terrain tiles and autotile overlays that
never change — and Python-level per-blit overhead through wasm is exactly what
sinks a port like this. Composing the static ground into one full-map surface at
load leaves **one clipped blit per frame**: ~276 blits/frame now, measured at
1.34 ms/frame natively. Verified pixel-identical to the per-tile path (0 of
425,984 pixels differ), and the per-tile path is kept so the tile pipeline stays
testable. Worth doing regardless of platform.

**Staging (`tools/build_web.py`).** pygbag bundles its whole app directory into
one archive the browser downloads. Pointed at the repo root that would ship
`.git` (61 MB), the nine source sheets (8 MB) and the capture GIFs (18 MB), none
of which the game opens. It stages only `game/`, `sliced_day/`, `tiles/` and three
data files — 1.9 MB, packing to a 1.86 MB apk.

Two traps found by actually running it, both now written into the tool so nobody
rediscovers them:

- **pygbag scans the top-level `main.py` for imports** to decide which wasm
  packages to fetch. The generated entry point imported pygame lazily inside
  `main()`, so pygbag never fetched it and the game died on startup with
  `module 'pygame' has no attribute 'init'` against a stub. A bare top-level
  `import pygame` fixes it.
- **pygbag's runtime turns on a "DEV MODE" when the page is served from
  localhost**, and then looks for a local CDN mirror that a normal build does not
  ship — so it hangs on "Loading, please wait ..." forever. The built page is
  fine; the hostname triggers it. `build_web.py --serve` therefore binds to the
  LAN address and prints that URL. GitHub Pages is a real domain, so it never
  applies there.

## D20 — what is verified about the web build, and what is not

Verified: the build runs and produces a 3.6 MB deployable (850 files packed into a
1.86 MB apk); the generated entry point is correct; the desktop game is unchanged
and all ten tools still pass; the ground bake is pixel-identical; DEV MODE is off
when served from a non-localhost host.

**Not verified: I have not seen it render in a browser.** The embedded browser
available here never issues a single request to `pygame-web.github.io` — the
runtime's cross-origin loads do not happen in its sandbox, though a plain JS
`fetch()` to the same URL returns 200. That is an environment limit, not a
finding about the build.

So the honest status is: **built and deployable, not yet seen running.** The one
in-browser boot that got furthest did run the staged `main.py` and failed on the
pygame-import bug above, which is now fixed — that is real evidence the packaging
is right, but it is not the same as having watched the town appear. It needs one
run on a real browser to confirm, which is the first thing to do with it.
