"""Assemble the world.

Each phase adds systems here; the loop in game/app.py never changes. Draw order
is Ground Rule 8, and everything between decor and entity goes through the one
y-sorted pass in game/render.py.
"""
from .buildings import Buildings
from .dialogue import Dialogue
from .forest import Forest
from .interact import Interactables
from .pathing import Pathfinder
from .player import Player
from .render import Renderer
from .terrain import Terrain


def build_world(app):
    app.terrain = Terrain(app)
    app.renderer = Renderer(app)
    # bake the static ground now; see Terrain.bake for why
    app.terrain.bake()
    app.dialogue = Dialogue(app)
    app.interact = Interactables(app)

    # phase 2: the canopy standing on the F tiles.
    # A provider rather than static items, because Phase 8 gives every canopy a
    # slow 2-frame sway on its own phase, and the provider culls to the view.
    app.forest = Forest(app.scene, app.assets)
    app.renderer.add_provider(app.forest.provider(app))

    # phase 3: the 20 structures, exactly on their supplied footprints
    app.buildings = Buildings(app)
    app.renderer.add_static(app.buildings.items())

    # phase 4: the player
    app.player = Player(app)
    app.renderer.add_provider(app.player.items)

    # phase 5: the crowd
    app.pathfinder = Pathfinder(app.scene)
    from .villagers import Crowd
    app.crowd = Crowd(app)
    app.renderer.add_provider(app.crowd.items)
    app.crowd.register_interactions()

    # phase 7: the 96 props, the 4 fenced pens and the 40 animals
    from .animals import Menagerie
    from .props import Props
    app.props = Props(app)
    app.renderer.add_static(app.props.items())
    app.menagerie = Menagerie(app)
    app.renderer.add_provider(app.menagerie.items)

    # phase 6: the wizard, the four masters, the door in the west woods
    from .characters import Notables
    from .demondoor import DemonDoor
    app.notables = Notables(app)
    app.renderer.add_provider(app.notables.items)
    app.notables.register_interactions()

    app.demon_door = DemonDoor(app)
    app.renderer.add_provider(lambda: [i for i in [app.demon_door.item()] if i]
                              + app.demon_door.brazier_items()
                              + app.demon_door.light_items())
    app.demon_door.register_interactions()

    # phase 9: ground dressing on the thinnest grass
    from .dressing import Dressing
    app.dressing = Dressing(app)
    app.renderer.add_static(app.dressing.items())

    # phase 8: ambient life
    from .ambient import Ambient
    app.ambient = Ambient(app)
    app.renderer.add_provider(app.ambient.items)

    # the well is an interactable from the start - it is the centre of the town
    well = app.scene.by_id.get("interact_well")
    if well:
        app.interact.register(
            "well", (well["rect"][0] + well["rect"][2] + 1) / 2.0,
            well["rect"][3] + 1, "the old well", lambda: _use_well(app),
            height=34)

    # update order: player, then the systems that watch it, then the renderer
    app.systems.append(app.player)
    app.systems.append(app.crowd)
    app.systems.append(app.menagerie)
    app.systems.append(app.notables)
    app.systems.append(app.demon_door)
    app.systems.append(app.ambient)
    app.systems.append(app.interact)
    app.systems.append(app.dialogue)
    app.systems.append(app.renderer)

    # HUD-ish overlays draw after the world, in this order
    app.renderer.add_overlay(app.interact.draw)
    app.renderer.add_overlay(app.dialogue.draw)

    if getattr(app.args, "talk", None):
        # capture support: open a named NPC's conversation and hold it there
        want = app.args.talk
        for n in app.notables.npcs:
            if n.pid == want:
                n.talk()
                for _ in range(max(0, getattr(app.args, "talk_line", 0))):
                    app.dialogue.reveal = float(len(app.dialogue.current()))
                    app.dialogue.advance()
                app.dialogue.reveal = float(len(app.dialogue.current()))
                break

    if getattr(app.args, "script", None):
        from .scripted import ScriptedWalk
        app.script = ScriptedWalk(app, app.args.script)
        # the script drives the player, so it must run before the player's own
        # input read; inserting at 0 puts it there
        app.systems.insert(0, app.script)
        app.player.scripted = True


def _use_well(app):
    app.dialogue.open("the old well", [
        "You lower the bucket. It comes up cold, and tasting faintly of stone.",
        "Someone has scratched a tally into the rim. Forty-one marks.",
    ], portrait=None)
