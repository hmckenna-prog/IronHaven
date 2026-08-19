# ASSET GAPS

Places where the supplied art does not cover what the game needs, and what I
did about it. Written as I hit them, so it grows phase by phase.

---

## G01 — No ground tiles anywhere in the pack (expected; Phase 1 authors them)

`village_assets/manifest.json` states it outright: "There are NO ground tiles in
this pack." Nine sheets of sprites, no terrain. Phase 1 authors all of them from
scratch in `tools/make_tiles.py` with Pillow, in the pack's style and from
`style/palette_day.json`: 4 weighted grass variants, 2 dirt, 2 cobble, tilled
soil, sand, stair, bridge deck, 2 water plus a 4-frame shimmer, and the three
12-piece autotile sets. Not a substitution — the prompt planned for this.

## G02 — Villagers have no walk frames (the big one)

`villagers_sheet.png` is 30 characters with exactly one front idle pose each and
no walk rows, but Phase 5 needs two dozen of them visibly walking the town at
all times. The manifest flags it and tells Phase 5 to synthesise the motion.

What Phase 5 builds per villager, from the single idle frame:
- a 2-frame step bob — the sprite lifts 1px on the up-beat, and the lower
  third of the sprite (below the hip line) is offset horizontally by 1px in
  alternating directions to read as a stride
- horizontal mirror for the facing direction, so one pose yields left and right
- a small phase offset per villager so the crowd does not bob in lockstep

It reads as walking at 32px and in motion, which is what matters, but it is
synthesised motion and not authored animation. Real 4-frame walk rows for the
30 villagers would be the single biggest art upgrade available to this project.

## G03 — Villagers have no back or side poses

Same sheet, same cause: one *front* idle each. A villager walking north shows
their face rather than the back of their head. With 24+ villagers at 32px in a
crowd this reads as a stylisation rather than a bug, so I accepted it instead of
faking a back view by flipping and recolouring, which looked worse in testing.
Authored side and back poses would fix it properly.

## G04 — the villagers sheet has 26 rosters, not the 30 the manifest claims

`manifest.json` sets `expected_cells: 30` for `villagers_sheet.png` and the
prompt says "30 villagers in a 5-wide grid". The sheet holds 26. Its own row
listing in the manifest agrees with the sheet rather than with the count:
5 + 5 + 5 + 5 + 6 children = 26. Component detection independently finds exactly
26 cells in exactly that shape, and the contact sheet confirms 26 distinct
characters with no duplicates and no blanks.

No impact on the brief. Phase 5 wants 24-30 villagers on screen and 26 distinct
rosters covers that with one instance each — humans, elves, halflings, elders and
six children, which is the mix the prompt asks for.

## G05 — there is no inn sprite

The prompt lists the inn as one of the 20 structures and `placements.json` gives
it a 7x6 footprint at (20,38)-(26,43), the second largest in town. The buildings
sheet has no inn: its 12 cells are four cottages, a chapel, a forge, a
watermill, a windmill, two hobbit-hole mounds, a bakery front and a barn.

Substituted the large cottage (`buildings/cottage_large`, 187x246 — the biggest
dwelling on the sheet) scaled to the inn's 7-tile width. It reads as the
largest house in the village, which is roughly right for an inn, but it has no
sign, no stable and no lit windows to distinguish it. A dedicated inn sprite
with a hanging sign is the fix.

## G06 — no torch post; the demon door trail uses lantern posts

`placements.json` puts `torch_post` at (6,25) and (7,27) to light the demon door
trail. The props sheet has two lantern posts and no torch post. Substituted
`props/lantern_post`, and Phase 6 gives these two a warmer, more strongly
flickering light than the road lanterns so the trail still reads as torchlit
rather than as village street lighting.

## G07 — the dojo training kit is painted onto the sand yard

The dummy, weapon rack and training mat are drawn *on* the raked-sand yard
sprite and share its connected component, so they cannot be separated by blob
detection. `tools/slice_sheets.py` lifts them out with hand rects instead, which
means each carries a few pixels of sand with it. Invisible in play: all three
stand on the sand-tiled dojo yard the terrain grid already provides at
(33,11)-(39,17), so the carried sand lands on matching sand.

## G08 — no brazier sprite of its own; lifted from the demon door — *resolved*

Two braziers flank the demon door. The props sheet has none, so both are
sub-cropped out of the door's own state sprites: the lit one from `awake`, and —
added later — the **cold** one from `dormant`, so the braziers are dark while the
door sleeps and catch light when it wakes (DECISIONS D15). Clean extractions
both: flame, iron basket and all. No longer a gap in practice.

## G09 — no trees anywhere in the pack, and the forest needs three species

Phase 2 asks for the forest canopy to "mix oak, pine and birch, vary the scale,
never two identical trees adjacent" across 774 `F` tiles. The pack's only foliage
is a bonsai pine, a bamboo clump and two bushes — nothing that reads as a forest
tree.

`tools/make_trees.py` authors them: oak (broad lumpy crown built from
overlapping lobes), pine (three stacked triangular tiers) and birch (narrow
upright oval, pale bark with dark ticks), at three scales and two shapes each,
18 sprites in all. Same style rules as the ground tiles — dithered clusters,
four discrete value steps, hard `#0E0D14` outline, light from the upper left.

They hold up at 32px in a dense canopy. They are not as characterful as the
hand-drawn sheet art, and a proper authored tree set — especially with a 2-frame
sway baked in rather than the Phase 8 shear — would be a visible upgrade.

## G10 — no audio in the pack; the hooks are stubbed

Phase 8 asks for birdsong, a distant hammer, water and market murmur "if audio is
trivial to add". It is not: the pack ships no sound files at all, and there is no
`ffmpeg` on this machine to synthesise any.

`game/ambient.py` has an `AudioStub` naming the four cues the prompt lists, with
`play()` and `update()` that deliberately do nothing. Dropping four OGG files into
an `assets/audio/` directory and filling in `play()` is the whole change. Stubbing
it rather than leaving silence unexplained.

## G11 — the windmill's sails cannot be rotated; they are painted into the sprite

Phase 8 asks for the windmill's sails to turn. The sails are part of
`windmill.png` and cross over the tower, so there is no way to isolate them:
rotating the band of the sprite that contains them drags the tower cap round
too, which renders as a brown lump orbiting the roof.

What ships instead is a 2px shear of the sail band on a slow beat, so the sails
visibly work in the wind with no artifact. It is less than asked for and I would
rather say so than pretend. The fix is a sails-only sprite plus a tower-only
sprite — then true rotation is about twenty lines, and the code is already shaped
for it.

The **watermill's** wheel does move properly, because `tools/slice_sheets.py`
sub-crops it out of the watermill sprite as its own `water_wheel` prop, which
`placements.json` already asks for at (47,24).

## G12 — the daylight LUT could push edge pixels into the key colour range

Not a gap in the art so much as a hazard in my own pipeline, recorded because it
is the kind of thing that silently rots.

The raw slices contain **zero** magenta-ish alpha-edge pixels — `verify_key.py`
proves it by compositing every sprite onto grass. But the daylight transform
raises value and pushes saturation, and that pushed 22 dark-violet edge pixels
across four sprites over the threshold: nine on the wizard's hat trim, four on the
wildflowers, two on a flowering bush, and six on the **anvil**, which has no
business being purple at all and is almost certainly a trace of the baked shadow.

`tools/daylight.py` now has a guard that lifts green on any edge pixel that lands
in the key range, using the same predicate and the same 2px edge band
`verify_key.py` asserts against, so the invariant holds end to end: nothing the
game loads has a magenta edge pixel. Loosening the test would have been the wrong
fix. `sliced/` and `sliced_day/` both report 0.

## G13 — the pond fish is painted on opaque water, and matches its background

`fauna_sheet.png`'s pond fish is not a sprite on the magenta key: it is a small
underwater diorama, one big fish on flat blue water with weeds, bubbles and a
second little orange fish. Placed as-is it drew a blue rectangle on the pond,
which was invisible while the fish sat in open water and became obvious the moment
the demon door's island put a different tone next to it.

Colour keying cannot help — the fish is very nearly the same hue as the water
behind it, so any threshold either keeps the water or eats the fish. It is lifted
out by its **outline** instead (`sheetkey.isolate_subject`): flood fill inward from
the cell border treating the dark outline as a wall, then keep only the largest
surviving connected piece, which discards the weeds, the bubbles and the second
fish. The threshold is tuned by measurement — at 95 the fill leaked through the
outline and the largest survivor was the small orange fish; 135 closes it.

Result is a clean 108x59 fish on transparency. A fish drawn on the key like every
other animal would not have needed any of this.

## G14 — no gorilla, business or otherwise

The brief later called for a business gorilla standing at the demon door. The
fauna sheet covers livestock, pets, birds and critters — sheep, cows, pigs, hens,
dogs, cats, waterfowl, a rabbit, a hedgehog, a frog, insects, a mouse — and
nothing primate. Nothing on any of the nine sheets could be recoloured or
recomposed into one.

Authored from scratch in `tools/make_gorilla.py`, following the precedent set by
`tools/make_trees.py` for the forest: drawn from primitives in the pack's style,
at final size so nothing resamples him, with three idle poses and a portrait bust.

Redrawn once against a reference the user supplied (DECISIONS D18): silverback
grey rather than near-black, shirtsleeves and a broad white collar rather than a
suit jacket, a red regimental tie with yellow diagonals, and a navy folder under
one arm rather than a briefcase. The heavy brow ridge is exaggerated on purpose —
it and the pale face mask are the two shapes that stop him reading as a bear.

He is still procedural art next to hand-drawn sheet characters: his face carries
less expression than the dojo masters' portraits, and **he has no walk cycle at
all**, which is fine while he holds position but would need authoring the moment
he has to go anywhere. Getting him hand-drawn on a tenth sheet, in the same hand
as the rest of the pack, would be the single biggest improvement available to him.
