# IronHaven

A small, living pixel-art town you can walk around: a compact sunny village
teeming with villagers, a wizard who looks suspiciously like Keith Richards
standing where you cannot miss him, and a dojo at the edge of town where four
wise men hold court.

Built from the supplied sprite pack in `village_assets/` and the authoritative
layout in `data/terrain.json` + `data/placements.json`. 60x60 tiles at 32px,
20 structures, 96 props, 40 animals, 26 villagers.

## Stack

**Python 3.9 + Pygame 2.6** — chosen for speed of getting running on this
machine and because it renders headlessly through SDL's dummy driver, which is
how every screenshot and GIF in `renders/` is captured deterministically with no
browser and no ffmpeg. Pillow does the offline art pipeline. Full reasoning in
[DECISIONS.md](DECISIONS.md) D03.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install pygame Pillow numpy
```

Then build the art and the scene once, and play:

```bash
.venv/bin/python tools/slice_sheets.py && .venv/bin/python tools/make_tiles.py && .venv/bin/python tools/daylight.py && .venv/bin/python tools/build_scene.py && .venv/bin/python -m game.main
```

Or just:

```bash
make play
```

### Controls

| key | does |
|---|---|
| `WASD` / arrows | walk |
| `E` / `space` | talk to whoever or whatever you are standing next to |
| `E` / `space` again | next line |
| `Esc` / `Q` | quit |

Interactables glow faintly when you are close enough to use them.

## Play it in a browser

The game also compiles to WebAssembly with [pygbag](https://pypi.org/project/pygbag/),
so it runs as a static site with no server.

```bash
.venv/bin/pip install pygbag && .venv/bin/python tools/build_web.py
```

That stages only what the game reads (1.9 MB), builds a 3.6 MB deployable into
`build/web/build/web/`, and serves it — **open the LAN URL it prints, not
localhost**. pygbag's runtime switches into a dev mode on localhost and hangs on
"Loading, please wait ..."; the built page is fine, the hostname is what trips it.
First load pulls ~12 MB of CPython/pygame wasm from the pygame-web CDN, cached
after that.

Pushing to `main` publishes it automatically via
[`.github/workflows/web.yml`](.github/workflows/web.yml) — enable it once under
**Settings → Pages → Source: GitHub Actions**, and it lands at
`https://hmckenna-prog.github.io/IronHaven/`. The workflow rebuilds the art from
the nine source sheets and runs the verification suite before it publishes, so a
broken build never goes live.

Status: built and deployable, **not yet seen running in a browser** — see
DECISIONS D20 for exactly what is and is not verified.

## Layout of the repo

```
village_assets/     the nine supplied sheets + manifest.json (inputs, untouched)
data/terrain.json   supplied 60x60 ground grid, legend, feature rects
data/placements.json supplied structures, pens, fauna, props, characters
data/scene.json     generated: the two above merged, the file the game reads
tools/              the art and data pipeline, all re-runnable
  slice_sheets.py     key the magenta, strip baked shadows, slice, index
  verify_key.py       prove no pink fringe survived, on green
  make_tiles.py       author the ground tiles and autotile sets (pack has none)
  daylight.py         dusk -> midday LUT, and resize to final size
  build_scene.py      merge the layout files, derive the collision grid
  validate_scene.py   prove the scene still matches the supplied layout
game/               the game itself
sliced_day/         generated sprites the game loads
tiles/              generated ground tiles
renders/            a screenshot or GIF per phase
docs/REPORT.md      what each phase produced, and what to do next
```

## Where to look first

- **[docs/REPORT.md](docs/REPORT.md)** — the full build report: what each phase
  produced, every decision and why, what could not be done, and the five
  highest-impact things to do next.
- **[renders/final.png](renders/final.png)** — the market square at midday.
- **[renders/final_map.png](renders/final_map.png)** — the whole 60x60 town in one
  image.
- **[renders/demon_door_crossing.gif](renders/demon_door_crossing.gif)** — crossing
  the stepping stones to the door on its island in the pond.
- **[renders/gorilla.png](renders/gorilla.png)** — Barnaby Knuckle, Acquisitions,
  doing business at the demon door.
- **[renders/final_walk.gif](renders/final_walk.gif)** — walking through the
  crowded square.

## Verifying it

Ten tools, each proving one phase's check. All ten pass:

```bash
for t in validate_scene verify_terrain verify_key verify_walk verify_crowd          verify_notables verify_props verify_ambient check_palette check_density; do
  .venv/bin/python tools/$t.py
done
```

## Docs

- [docs/REPORT.md](docs/REPORT.md) — the full build report
- [DECISIONS.md](DECISIONS.md) — every judgement call and why
- [BLOCKERS.md](BLOCKERS.md) — what could not be done, and the fix
- [ASSET_GAPS.md](ASSET_GAPS.md) — where the art did not cover the brief
- [PROGRESS.md](PROGRESS.md) — phase-by-phase status
