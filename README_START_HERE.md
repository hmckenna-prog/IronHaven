# IronHaven — Claude Code drop-in bundle

Everything the build prompt asks for, at the paths the prompt expects.

## Run it

```bash
unzip ironhaven_claude_code_bundle.zip -d ironhaven
cd ironhaven
claude
```

Then paste the contents of `PROMPT.md` as your first message. It is the prompt
verbatim from the Notion page — unchanged.

If you'd rather not paste, pipe it in:

```bash
claude "$(cat PROMPT.md)"
```

Before you start, confirm Claude Code can push to
`github.com/hmckenna-prog/IronHaven` — the prompt commits and pushes after
every phase, and Phase 0's check fails if it can't.

## What's in here

```
PROMPT.md                                  the paste block, verbatim
data/terrain.json                          60x60 ground grid + legend + features
data/placements.json                       20 structures, 4 pens, 40 animals,
                                           96 props, 6 characters, 2 interactables
village_assets/manifest.json               sheet inventory + slicing instructions
village_assets/style/palette.json          source palette sampled from the sheets
village_assets/characters/player_sheet.png
village_assets/characters/villagers_sheet.png
village_assets/characters/wizard_keith_sheet.png
village_assets/characters/dojo_masters_sheet.png
village_assets/buildings/buildings_sheet.png
village_assets/buildings/dojo_sheet.png
village_assets/fauna/fauna_sheet.png
village_assets/props/props_sheet.png
village_assets/props/demon_door_states.png
docs/reference/ironhaven_terrain_map.png   the annotated terrain map
docs/reference/ironhaven_placement_map.png the annotated placement map
```

## Three things worth knowing

**1. `reference_style.png` is not in here.** It wasn't attached to the Notion
page. Ground Rule 1 points at it for resolving ambiguity, so drop your
establishing shot into the bundle root before you start. If you don't have it
handy, `manifest.json` already tells the agent to fall back to the sheets plus
the two reference maps and log the substitution — it won't stall.

**2. The sheets were JPEGs; they're PNGs now.** JPEG compression left a 1–2px
magenta halo around every sprite, so an exact `== #FF00FF` key would leave pink
fringing on grass. `manifest.json` specifies a tolerance key plus a 1px alpha
erode. The demon door sheet arrived on a slate background instead of magenta and
has been re-keyed by border flood fill, which preserves the glowing eyes and
blue sparks — a naive threshold key erases them.

**3. Most sprites have a baked purple shadow ellipse.** Phase 1 adds its own
global shadow. `manifest.json` tells the agent to strip the baked ones during
slicing so you don't get doubled shadows.

## Verified before packing

- `terrain.json`: 60 rows, 60 chars each.
- `placements.json`: 20 buildings, 4 pens, 40 fauna, 96 props, 6 characters,
  2 interactables — matches the prompt's counts.
- All nine sheets open cleanly as PNG with an exact `#FF00FF` key present.
- `sliced/` and `sliced_day/` are intentionally absent; Phases 0 and 1 build them.
