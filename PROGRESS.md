# PROGRESS

| phase | name | status | check | render |
|---|---|---|---|---|
| 0 | scaffold | done | window opens, validate_scene 312/312 | `renders/phase00.png` |
| 1 | sunny palette and ground tiles | pending | | |
| 2 | terrain, roads and the square | pending | | |
| 3 | buildings | pending | | |
| 4 | the player | pending | | |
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
