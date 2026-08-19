Build a small, living pixel-art town as a playable 2D top-down game. Start from
scratch in this directory. I am at the gym and unavailable - do not stop to ask
questions.

REPOSITORY:
All work lives in https://github.com/hmckenna-prog/IronHaven - default branch
main, currently empty apart from the README. Wire that up as the remote before
Phase 0: clone it here, or if you are already sitting in a directory with my
assets, git init, add the remote, and pull main so the existing README survives.
Work on main. Never force-push.

WHAT I WANT, IN ONE SENTENCE:
A compact sunny village absolutely teeming with villagers, that I can walk
around as my main character, with a wizard who looks suspiciously like Keith
Richards standing somewhere I'll notice him, and a dojo at the edge of town
where four wise men hold court.

INPUTS:
- village_assets/                        the sprite pack. Read manifest.json
                                        first, then sliced/*/index.json.
- reference_style.png                   the art style target.

SHEETS INCLUDED (all sunny midday, flat magenta #FF00FF as the alpha key -
strip it to transparency before slicing, and trim the grid lines):
- village_assets/characters/player_sheet.png     me: long dark hair, tan laced
                                        shirt, black trousers, brown boots,
                                        clay pipe, wooden staff with a glowing
                                        blue crystal. Front idles, side walk,
                                        back walk, portrait busts.
- village_assets/characters/villagers_sheet.png   30 villagers in a 5-wide
                                        grid: humans, elves, halflings, elders
                                        and six children. One front idle pose
                                        each, no walk rows.
- village_assets/buildings/buildings_sheet.png    cottages, chapel, inn, forge,
                                        watermill, windmill, hobbit-holes,
                                        bakery, barn.
- village_assets/fauna/fauna_sheet.png            livestock, pets, birds and
                                        critters, some with 2-frame variants.
- village_assets/props/props_sheet.png            well, stalls, fences,
                                        lanterns, crops, carts, ground detail.
- village_assets/characters/wizard_keith_sheet.png  the wizard: front idles,
                                        side walk, back frames, portrait busts.
- village_assets/buildings/dojo_sheet.png         the dojo compound: main hall,
                                        pagoda, torii gate, stone and bamboo
                                        walls, raked sand training yard with
                                        dummy and weapon rack, stone lanterns,
                                        koi pond and footbridge, pine, bamboo,
                                        banner, temple bell.
- village_assets/characters/dojo_masters_sheet.png  the four wise men, one row
                                        each: front idle, martial stance, side
                                        walk, portrait bust. Row order is the
                                        Abbot, the Scribe, the Wild One, the
                                        Chef.
- village_assets/props/demon_door_states.png      the demon door, 4 states in a
                                        2x2 grid: dormant, awake with braziers
                                        lit, speaking, open with the portal.

SUPPLIED LAYOUT - THIS IS AUTHORITATIVE:
- data/terrain.json      the full 60x60 ground grid as 60 strings of 60 chars,
                         plus the legend and the feature rects (square, roads,
                         stream formula, pond, bridge, dojo yard, forest frame).
                         Char codes: 1-4 grass variants, F forest, R road,
                         p path, C cobble, s stair, S sand, T tilled,
                         w shallow water, W deep water, B bridge.
- data/placements.json   20 structures with footprints and door tiles, 4 animal
                         pens, 40 animals, 96 props, 6 named characters, and
                         the demon door and well as interactables with states.
Read both before Phase 2 and follow them exactly. The layout is already
validated: no footprint overlaps water, a road or another building; every door
has a 2-tile path to a road; every walkable tile is reachable from the well.
If something looks wrong, log it in DECISIONS.md and build it as specified
anyway - do not re-plan the town.

=====================================================================
GROUND RULES
=====================================================================
1. Never stop to ask a question. Ambiguity resolves toward reference_style.png.
   Log the call in DECISIONS.md and continue.
2. TIME BUDGET. Phases 0-4 are mandatory - they produce a playable game.
   Phases 5-6 are the point of the whole thing. Phases 7-9 are polish and may
   be cut. If you are running short, deliver fewer phases finished properly
   rather than all of them half done.
3. If a phase fails its check 3 times, log it to BLOCKERS.md, revert that
   phase only, and continue.
4. Commit after every phase: "phase NN: <name>", then push to origin main so I
   can follow progress from my phone. Screenshot to renders/phaseNN.png and
   commit the renders too.
5. Layout is supplied, not invented. In Phase 0, merge terrain.json and
   placements.json into data/scene.json and keep the renderer fully
   data-driven. Never hardcode a position and never move a thing because it is
   easier to draw somewhere else.
6. Nearest-neighbour filtering only. Never bilinear - it destroys pixel art.
7. Scale: 32px tiles, 60x60 tile map. SMALL AND DENSE beats large and empty.
   About 13 buildings plus the dojo compound. If it feels sparse, shrink the
   map, don't add sprawl.
8. Layers: ground < ground_overlay < decor < building < entity < overhang.

=====================================================================
PHASE 0 - SCAFFOLD
=====================================================================
Pick the stack: Python + Pygame, or TypeScript + Phaser. Choose whichever you
can get running fastest here and note the choice in DECISIONS.md.
- Create renders/, tools/, data/, docs/.
- Create PROGRESS.md, DECISIONS.md, BLOCKERS.md, ASSET_GAPS.md.
- Define the scene.json schema: metadata (tile_size, map_w, map_h), a ground
  grid, and placements { id, asset, path, tile_x, tile_y, layer, collider,
  interact }.
- Write tools/validate_scene.py and reuse it every phase.
- Add a .gitignore for the venv/node_modules and any large intermediate output,
  but keep renders/ tracked. Update the README with the stack you picked and how
  to run the game.
CHECK: an empty window opens, validate_scene.py passes, and the phase 0 commit
is pushed and visible on GitHub.

=====================================================================
PHASE 1 - SUNNY PALETTE AND GROUND TILES
=====================================================================
The pack is lit for dusk. The town must read as bright midday sun.
- Read village_assets/style/palette.json. Write style/palette_day.json: raise
  value 12-18%, warm slightly toward yellow, push saturation on greens and
  thatch. Keep the outline ink dark, near #0E0D14.
- tools/daylight.py applies that as a LUT to every sprite in sliced/ into
  sliced_day/, preserving alpha and leaving outline pixels alone. The game uses
  sliced_day/.
- The pack has NO ground tiles, so author them: tools/make_tiles.py using
  Pillow generates 32x32 tiles in the pack's style - dithered clusters, 3-4
  value steps, no gradients, no anti-aliasing, colours from palette_day.json:
    * grass x4 variants, weighted 70/15/10/5
    * dirt path x2, cobblestone x2, tilled soil x1
    * water x2 plus a 4-frame shimmer
- Generate 12-piece autotile sets (4 edges, 4 outer corners, 4 inner corners)
  for grass<->dirt, grass<->cobble, grass<->water. Write the bitmask resolver.
- One global light: sun upper-left, shadows down-right, soft ellipse, ~35%
  opacity, warm grey.
CHECK: render a test patch with a curved path and a pond with a bay. No hard
straight seam anywhere. renders/phase01_tiles.png.

=====================================================================
PHASE 2 - TERRAIN, ROADS AND THE SQUARE
=====================================================================
Build the ground exactly from data/terrain.json. Do not generate your own
terrain.
- Load the 60 ground strings and map every char to a tile through the legend.
  Grass variants 1-4 are already weighted; keep them as written so the noise
  stays stable between runs.
- Autotile every boundary: grass<->dirt, grass<->cobble, grass<->water. The
  file gives the surfaces, not the transition pieces, so the 12-piece sets from
  Phase 1 do that work. No hard straight seam anywhere.
- The stream is 3 wide, centre cx(y) = 45 + round(2*sin(y/9)), entering north
  and exiting south, widening into the pond at (46,40). Shoreline transitions
  on both banks; the deep-water tiles are already marked W.
- Draw the arched stone bridge on the B tiles, where the east road crosses at
  y 29-31.
- Forest: the F tiles are the canopy. Mix oak, pine and birch, vary the scale,
  never two identical trees adjacent, and let the frame thin inward as written.
- The trail west to the demon door is a deliberate dead end. Every other path
  connects a door to a road.
CHECK: your rendered grid matches terrain.json char for char; flood fill from
the well (29,29) reaches every walkable tile. renders/phase02_terrain.png.

=====================================================================
PHASE 3 - BUILDINGS
=====================================================================
All 20 footprints are fixed in placements.json -> buildings. Place them exactly.
- Chapel and fenced graveyard north-west of the square with a stone stair down
  to it, cottage rows NW, NE and south, the inn, the bakery on the east road,
  the forge in the south-east, the watermill east of the stream with its wheel
  in the water, the windmill west on higher ground, three hobbit-hole mounds,
  the barn, the dojo hall and pagoda in the north-east, and the demon door in
  the west forest.
- Each entry gives x0,y0,x1,y1 and a door tile. Colliders inset 1 tile, drop
  shadow under each, y-sort by sprite baseline.
- The graveyard is a fenced yard, not a collider. The dojo sand yard is
  walkable; the hall, pagoda, walls and koi pond are not.
- Do not move a door. Each one already has a path to a road in the terrain
  grid, so moving a building strands it.
CHECK: every structure sits on its exact rect, every door tile is walkable and
connected to the square, nothing overlaps water, road or another footprint.
renders/phase03_buildings.png.

=====================================================================
PHASE 4 - THE PLAYER   *** PLAYABLE CHECKPOINT ***
=====================================================================
- Slice player_sheet.png: front idle, 8-frame side walk, back frames. Mirror
  the side walk for the opposite direction.
- WASD/arrow movement, 4-directional, walk animation driven by movement,
  idle when still.
- Collision against building, fence, water and tree colliders.
- Camera follows the player, clamped to the map bounds.
- An interact key. Interactables highlight subtly when in range.
- Spawn the player at the south road mouth so the first thing they do is walk
  up into the square.
CHECK: I can walk from the south edge to the square, around every building,
over the bridge, and cannot enter water or walls. Capture a 10-second walk to
renders/phase04_walk.gif.
After this phase the game must be playable. Commit it as a working milestone.

=====================================================================
PHASE 5 - VILLAGERS   *** THE HEART OF THIS ***
=====================================================================
The town must feel crowded and busy, not decorated. Spend real effort here.
- Spawn 24-30 villagers from the human, elf, halfling and children sheets.
  Mix races and ages the way the rosters are built - young and old, male and
  female, and plenty of kids.
- Every villager gets: a name, a home building, a work anchor (stall, forge,
  field, chapel, inn, mill, orchard, well), and a patrol between home, work
  and the square.
- Animate them. The villager sheet has one idle pose per character, so build
  motion yourself: a 2-frame step bob with a small vertical offset and mirrored
  limbs, mirrored horizontally for direction. Note the gap in ASSET_GAPS.md.
  They should be visibly moving around the town at all times, not standing
  still.
- Density targets: 6-8 in and around the square, 3-4 at the market stalls,
  2 at the forge, 3-4 in the fields, 4-5 children playing near the well and
  the orchard, the rest walking the roads between.
- Spawn only on path, square or plot tiles. Never inside a collider. Minimum
  1 tile apart.
- Give each one a short line of dialogue on interact, written in character for
  their trade and age. No placeholder text - write real lines.
- Villagers path around the player and each other rather than clipping through.
CHECK: no entity inside a collider; every patrol route walkable end to end; a
10-second capture shows at least 15 villagers in motion.
renders/phase05_villagers.gif.

=====================================================================
PHASE 6 - THE WIZARD AND THE DOJO MASTERS
=====================================================================
These five are the characters I want to notice immediately.

The wizard:
- Slice wizard_keith_sheet.png the same way as the player. He wears a black
  robe with silver star trim, a crimson slouched pointed hat, a cigarette, and
  carries a crystal staff.
- Place him somewhere deliberate and readable - the edge of the market square,
  or leaning against the chapel wall - with clear space around him so he
  doesn't blend into the crowd.
- He does not patrol. He stays put, idles, and occasionally puffs his
  cigarette.
- Give him a short multi-line conversation on interact, written with a dry,
  world-weary, faintly rock-and-roll cadence. He should sound like he has been
  here a very long time and finds the whole thing mildly amusing. Do not make
  him a quest-giver or an exposition dump - 4 to 6 lines, with personality.
- A faint warm glow from his staff crystal so the eye goes to him.

The four wise men of the dojo, from dojo_masters_sheet.png:
- Place all four inside the dojo compound, spaced so each is separately
  approachable: the Abbot on the hall porch, the Scribe under the pine with his
  scroll, the Wild One loose in the middle of the training yard, the Chef by
  the gate.
- They do not patrol the town. The Wild One paces the yard in a small loop; the
  other three hold position and idle, cycling between their idle and stance
  frames.
- Each gets 4 to 6 lines on interact, in a distinct voice, using the portrait
  bust from their row in the dialogue box:
    * the Abbot - measured, strategic, talks about the whole before the parts
    * the Scribe - spare and precise, one sharp line where others use five
    * the Wild One - loud, tangential, delighted by his own jokes
    * the Chef - vivid and streetwise, everything explained through food
  Write real lines with personality. They are not quest-givers, and none of
  them explains the plot.

The demon door, at (5,19)-(8,21) in the west forest:
- Slice demon_door_states.png into its 4 states: dormant with cold braziers,
  awake with both braziers lit and white eyes, speaking with the mouth open and
  blue sparks, and open with the doors parted over a blue portal swirl.
- Dormant until the player comes within 3 tiles along the trail, then it wakes.
  Interact to make it speak. It only opens once the player answers it.
- Ancient, imperious, a bit bored of being a door. 4 to 6 lines, one of them a
  question it actually waits for. When it opens, spill faint blue light onto
  the ground and leave the portal swirling; it does not need to lead anywhere
  yet.
- The two braziers at (4,22) and (9,22) light with it, and the torch posts on
  the trail flicker warm.
CHECK: the wizard is visible and distinct in a screenshot of the square; all
four masters are reachable inside the dojo and each conversation runs start to
finish; the demon door cycles dormant -> awake -> speaking -> open.
renders/phase06_wizard.png, renders/phase06_dojo.png and
renders/phase06_demon_door.png.

=====================================================================
PHASE 7 - ANIMALS, PLOTS AND PROPS
=====================================================================
Everything here is listed in placements.json. Place it at the given tiles.
- 96 props: the well dead centre of the square, 4 stalls facing inward, crates,
  barrels, benches, notice board and signpost, lantern posts along the main
  roads, braziers and torch posts on the demon door trail, stone lanterns and
  the training kit in the dojo yard, anvil and bellows and woodpile at the
  forge, hay cart, haystack, troughs, laundry lines, flower planters, beehives,
  gravestones behind the chapel, and ground detail - wildflowers, mushrooms,
  boulders, stumps - heavier at the forest edge, sparse on the roads.
- 4 pens with rects: sheep pasture, chicken run, pig pen, cow paddock by the
  mill. Fence them - split-rail for fields, picket for gardens, stone for the
  chapel and forge yards.
- 40 animals, each with a pen or a roam behavior. Livestock stay inside their
  pen collider with a small bounded random walk; dogs and cats roam the paths
  and square; ducks and fish stay in the pond; birds perch on roofs.
- A prop with a note belongs to its structure. Do not relocate it.
CHECK: every prop and animal sits on its listed tile, nothing overlaps a
collider or blocks a doorway, no livestock outside its pen.
renders/phase07_props.png.

=====================================================================
PHASE 8 - AMBIENT LIFE
=====================================================================
- Chimney smoke from every occupied house.
- Stream shimmer, mill wheel turning, windmill sails turning.
- Forge fire flicker with a warm pool of light on the ground.
- Tree canopies with a slow 2-frame sway; laundry and banners swaying.
- Butterflies over the flower beds, bees at the hives, birds on the roofs.
- Chickens peck, cows flick their tails, dogs wag.
- If audio is trivial to add: birdsong, a distant hammer, water, market
  murmur. Otherwise stub the hooks and note it in ASSET_GAPS.md.
CHECK: a 5-second capture shows at least 10 distinct moving elements beyond
the villagers. renders/phase08_life.gif.

=====================================================================
PHASE 9 - POLISH AND REPORT
=====================================================================
- Confirm the frame reads as bright midday: warm ground, saturated greens,
  crisp shadows down-right, no dusk-blue cast.
- Snap every rendered pixel to palette_day.json; write a checker that reports
  outliers.
- Density check: if any 8x8 tile region inside the settlement is bare grass,
  dress it or tighten the layout.
- Write docs/REPORT.md: what each phase produced with its screenshot, every
  DECISIONS.md call, every BLOCKERS.md item with your recommended fix,
  ASSET_GAPS.md, and the 5 highest-impact things to do next.
- Final screenshot: renders/final.png, plus renders/final_walk.gif showing the
  player walking through a crowded square.
- Push everything to main and leave the README pointing at docs/REPORT.md and
  renders/final.png.
