VENV = .venv/bin
.PHONY: play art scene validate check clean

art:            ## slice the sheets, author tiles, apply the daylight LUT
	$(VENV)/python tools/slice_sheets.py --report
	$(VENV)/python tools/make_tiles.py
	$(VENV)/python tools/make_trees.py
	$(VENV)/python tools/make_gorilla.py
	$(VENV)/python tools/daylight.py

scene:          ## merge the supplied layout files into data/scene.json
	$(VENV)/python tools/build_scene.py

validate:       ## prove the scene still matches the supplied layout
	$(VENV)/python tools/validate_scene.py

check: scene validate
	$(VENV)/python tools/verify_key.py

play: scene
	$(VENV)/python -m game.main

clean:
	rm -rf sliced tiles sliced_day data/scene.json
