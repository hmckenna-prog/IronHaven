"""Assemble the world.

Each phase adds systems here; the loop in game/app.py never changes. Draw order
is Ground Rule 8, and everything between decor and entity goes through the one
y-sorted pass in game/render.py.
"""
from .buildings import Buildings
from .forest import Forest
from .render import Renderer
from .terrain import Terrain


def build_world(app):
    app.terrain = Terrain(app)
    app.renderer = Renderer(app)

    # phase 2: the canopy standing on the F tiles
    app.forest = Forest(app.scene, app.assets)
    app.renderer.add_static(list(app.forest.items()))

    # phase 3: the 20 structures, exactly on their supplied footprints
    app.buildings = Buildings(app)
    app.renderer.add_static(app.buildings.items())

    app.systems.append(app.renderer)
