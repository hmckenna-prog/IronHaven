# -*- coding: utf-8 -*-
"""The notable characters: the wizard, the four masters of the dojo, and the
gorilla who does business at the demon door.

The wizard stands at the east edge of the square where placements.json puts him,
with clear space around him. He does not patrol: he idles, works his way through
a cigarette, and his staff crystal throws a faint warm glow so the eye goes to
him in a crowd.

The four masters hold the dojo compound. The Wild One paces the training yard in
a small loop; the other three hold position and cycle between their idle and
martial-stance frames. Each speaks in a distinct voice, with their own portrait
bust in the dialogue box.

Nobody here is a quest-giver and nobody explains a plot.
"""
import math

from . import config
from .entity import SpriteSet, Walker
from .light import warm_glow

# ---------------------------------------------------------------------------
# the wizard
# ---------------------------------------------------------------------------
WIZARD_NAME = "the wizard"
WIZARD_LINES = [
    "Don't mind me. I'm just having a smoke and watching the light move.",
    "I came through here for one night. That was a while back now. "
    "Nice enough. Bread's good.",
    "People keep asking me to fix things. Roof, weather, someone's knee. "
    "I tell them I'm retired. Mostly true.",
    "You've got that look. Off to poke at something ancient in the woods, "
    "I expect.",
    "Go on then. I'll be here. I'm always here — it's the one trick I've "
    "properly mastered.",
]

# ---------------------------------------------------------------------------
# the business gorilla
# ---------------------------------------------------------------------------
# He stands on the demon door's island in the pond - silverback grey, shirtsleeves
# and a regimental tie, a navy folder under one arm - and treats a
# nine-hundred-year-old talking portal as an underperforming asset. The
# joke only works if he plays it completely straight, so he never winks at it.
# Not a quest-giver, and he explains nothing.
GORILLA_NAME = "Barnaby Knuckle"
GORILLA_LINES = [
    "Barnaby Knuckle. Acquisitions. Mind the stones on your way back — "
    "no handrail, no rail of any kind. I have filed twice.",
    "Nine hundred years that face has sat on this rock and not one of them "
    "monetised. I intend to correct that.",
    "It will not negotiate. I have tried mornings. I have tried flattery. "
    "I have tried a hamper.",
    "Don't ask about the tie. Everyone asks about the tie. "
    "It is regimental, and I have earned it.",
    "If it ever opens properly, I would like first refusal on whatever is "
    "through there. In writing, ideally.",
]

MASTERS = {
    "master_abbot": {
        "name": "the Abbot",
        "sheet_prefix": "abbot",
        "lines": [
            "Before the strike, the stance. Before the stance, the ground. "
            "Before the ground, the reason you are standing on it at all.",
            "The village is one body. The forge is its hands, the well its "
            "throat, the square its open face. We are somewhere behind the ribs.",
            "Most who come here want to be taught a movement. A movement is the "
            "last thing you learn and the first thing you forget.",
            "You are not late. You have simply arrived, which is different.",
        ],
    },
    "master_scribe": {
        "name": "the Scribe",
        "sheet_prefix": "scribe",
        "lines": [
            "You're holding your shoulders wrong.",
            "Two blades. One question. Fewer answers than you'd like.",
            "The Abbot would say all of that in ninety words. I've said it.",
            "Go and practise. Come back when something hurts.",
        ],
    },
    "master_wild_one": {
        "name": "the Wild One",
        "sheet_prefix": "wild_one",
        "lines": [
            "HA! Look at you! Standing there like a fencepost with ambitions!",
            "So there I am, right, upside down in the koi pond, and the Chef "
            "says — he says — 'that's not how you catch them.' HAH!",
            "Which reminds me of nothing at all. I just wanted to say it again.",
            "The Scribe hates this story. That's most of why I tell it.",
            "Tell you what. You stand still, I'll run at you, and we'll both "
            "learn something. No? NO? Fine, fine.",
        ],
    },
    "master_chef": {
        "name": "the Chef",
        "sheet_prefix": "chef",
        "lines": [
            "Everything worth knowing, you learn at a low heat.",
            "You want to fight like a man in a hurry. That's a hot pan and no "
            "oil in it. Smoke, noise, ruined dinner.",
            "Balance is salt. You don't taste it when it's right. You only ever "
            "notice the day somebody forgot it.",
            "The Abbot talks about the whole body. Fine. A stew is a whole body. "
            "Take one thing out and it's just wet vegetables.",
            "Come by later. I'm doing the pork with the bitter greens. "
            "Bring your own bowl, we're not made of bowls.",
        ],
    },
}


class StandingNpc(object):
    """Holds position, cycles frames, optional glow, talks when interacted."""

    def __init__(self, app, pid, name, sprites, lines, idle_names,
                 glow=None, cycle=3.0, nudge_x=0):
        self.app = app
        self.pid = pid
        self.name = name
        self.sprites = sprites
        self.lines = lines
        self.idle_names = idle_names
        self.glow = glow
        self.glow_dx = 0
        self.cycle = cycle
        p = app.scene.by_id.get(pid, {})
        tx, ty = app.scene.spawn_of(pid) or (30, 30)
        t = app.scene.tile
        # nudge_x shifts the sprite within its own tile, for the one case where a
        # tile-centred sprite collides with a neighbouring prop: the gorilla's
        # right shoulder ended up behind the brazier's iron cage, which read as a
        # z-order bug rather than as depth. The tile he occupies is unchanged.
        self.x = (tx + 0.5) * t + nudge_x
        self.y = (ty + 0.85) * t
        self.tile_x, self.tile_y = tx, ty
        self.size = p.get("size")
        self.t = 0.0
        self.talking = False

    def update(self, dt):
        self.t += dt

    def image(self):
        i = int(self.t / self.cycle) % len(self.idle_names)
        return self.sprites._get(self.idle_names[i])

    def item(self):
        img = self.image()
        if img is None:
            return None
        bx, by = int(self.x), int(self.y)
        it = {"img": img, "x": bx - img.get_width() // 2,
              "y": by - img.get_height(), "baseline": by,
              "layer": "entity", "shadow": True, "id": self.pid}
        if self.glow:
            radius, colour, peak, frac = self.glow
            # a slow breath on the glow, so it reads as alive
            k = 0.82 + 0.18 * math.sin(self.app.time * 1.5)
            it["glow"] = (warm_glow(radius, colour, int(peak * k)), radius)
            it["glow_y"] = by - int(img.get_height() * frac)
            # the crystal is on the staff, off to his right, not in his chest
            it["glow_dx"] = self.glow_dx
        return it

    def talk(self):
        self.talking = True

        def done():
            self.talking = False
        self.app.dialogue.open(self.name, self.lines,
                               portrait=self.sprites.portrait(0),
                               on_close=done)


class PacingNpc(StandingNpc, object):
    """The Wild One: a small loop around the training yard."""

    def __init__(self, app, pid, name, sprites, lines, idle_names, loop):
        StandingNpc.__init__(self, app, pid, name, sprites, lines, idle_names,
                             cycle=1.6)
        self.loop = loop
        self.i = 0
        self.facing = "right"
        self.moving = False
        self.anim = 0.0
        self.walk_names = ["%s_walk" % sprites.sheet_prefix] \
            if hasattr(sprites, "sheet_prefix") else []

    def update(self, dt):
        self.t += dt
        if self.talking or not self.loop:
            self.moving = False
            return
        t = self.app.scene.tile
        tx, ty = self.loop[self.i]
        gx, gy = (tx + 0.5) * t, (ty + 0.85) * t
        dx, dy = gx - self.x, gy - self.y
        d = math.hypot(dx, dy)
        if d < 3.0:
            self.i = (self.i + 1) % len(self.loop)
            self.moving = False
            return
        sp = config.VILLAGER_SPEED * 1.15
        self.x += dx / d * sp
        self.y += dy / d * sp
        self.facing = "right" if dx > 0 else "left"
        self.moving = True
        self.anim += dt * 8.0
        self.tile_x, self.tile_y = int(self.x // t), int(self.y // t)

    def image(self):
        if self.moving and self.walk_names:
            img = self.sprites._get(self.walk_names[0])
            if img is not None and self.facing == "left":
                return self.app.assets.flip(img)
            return img
        return StandingNpc.image(self)


class Notables(object):
    def __init__(self, app):
        self.app = app
        self.npcs = []
        self._build()

    def _build(self):
        app = self.app
        s = app.scene

        # --- the wizard -------------------------------------------------
        wz = s.by_id.get("wizard_keith")
        if wz:
            sprites = SpriteSet(
                app.assets, "wizard", wz.get("size"),
                idle=["idle_front_0", "idle_front_1", "idle_front_2",
                      "idle_front_3"],
                walk=["walk_side_0", "walk_side_1", "walk_side_2", "walk_side_3"],
                back=["back_0"],
                portraits=["portrait_wry", "portrait_talking", "portrait_laughing"])
            # He works through the cigarette rather than looping evenly: the
            # drag and exhale frames hold briefly, the neutral one holds long.
            npc = StandingNpc(
                app, "wizard_keith", WIZARD_NAME, sprites, WIZARD_LINES,
                ["idle_front_0", "idle_front_0", "idle_front_1", "idle_front_2",
                 "idle_front_0", "idle_front_3"],
                glow=(30, (150, 205, 255), 150, 0.78), cycle=1.35)
            npc.glow_dx = 10
            self.npcs.append(npc)

        # --- the business gorilla ---------------------------------------
        gor = s.by_id.get("business_gorilla")
        if gor:
            sprites = SpriteSet(
                app.assets, "gorilla", gor.get("size"),
                idle=["idle_0", "idle_1", "idle_2"],
                portraits=["portrait"])
            # weighted so he mostly stands still: at rest, a breath, at rest,
            # then the tie. A flat cycle made him look like he was fidgeting.
            npc = StandingNpc(
                app, "business_gorilla", GORILLA_NAME, sprites, GORILLA_LINES,
                ["idle_0", "idle_1", "idle_0", "idle_0", "idle_2", "idle_0"],
                cycle=1.9, nudge_x=-12)
            self.npcs.append(npc)

        # --- the four masters -------------------------------------------
        yard = s.features.get("dojo_yard", {})
        for pid, spec in MASTERS.items():
            p = s.by_id.get(pid)
            if not p:
                continue
            pre = spec["sheet_prefix"]
            sprites = SpriteSet(
                app.assets, "dojo_masters", p.get("size"),
                idle=["%s_idle" % pre],
                walk=["%s_walk" % pre],
                portraits=["%s_portrait" % pre])
            sprites.sheet_prefix = pre
            idle_names = ["%s_idle" % pre, "%s_stance" % pre]
            if pid == "master_wild_one" and yard:
                # a small loop inside the sand yard, derived from the yard rect
                x0, y0 = yard["x0"] + 1, yard["y0"] + 1
                x1, y1 = yard["x1"] - 1, yard["y1"] - 1
                loop = [(x0 + 1, y0 + 1), (x1 - 1, y0 + 1),
                        (x1 - 1, y1 - 1), (x0 + 1, y1 - 1)]
                loop = [app.pathfinder.nearest_walkable(*t) for t in loop]
                npc = PacingNpc(app, pid, spec["name"], sprites, spec["lines"],
                                idle_names, loop)
            else:
                npc = StandingNpc(app, pid, spec["name"], sprites, spec["lines"],
                                  idle_names, cycle=3.4)
            self.npcs.append(npc)

    # ------------------------------------------------------------------
    def update(self, dt):
        for n in self.npcs:
            n.update(dt)

    def items(self):
        out = []
        for n in self.npcs:
            it = n.item()
            if it:
                out.append(it)
        return out

    def register_interactions(self):
        app = self.app
        for n in self.npcs:
            def make(nn):
                return lambda: nn.talk()

            def pos(nn=n):
                t = app.scene.tile
                return (nn.x / t, nn.y / t)
            app.interact.moving_target("npc_%s" % n.pid, pos, n.name,
                                       make(n), radius=2.4, height=38)
