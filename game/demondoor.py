# -*- coding: utf-8 -*-
"""The demon door in the west forest, at (5,19)-(8,21).

Four states, in order, driven by the player:

  dormant   eyes closed, braziers cold. Where it starts.
  awake     the player comes within 3 tiles along the trail. Braziers light,
            eyes open white, and it watches.
  speaking  interact. It delivers its lines, one of which is a question it
            actually waits for - the dialogue holds on that line until you
            answer, and only then does it move on.
  open      the doors part over a blue portal swirl, faint blue light spills on
            the ground. It does not lead anywhere yet.

The two braziers at (4,22) and (9,22) light with it, and the torch posts along
the trail at (6,25) and (7,27) flicker warm once it wakes.
"""
import math

from . import config
from .light import warm_glow

DORMANT, AWAKE, SPEAKING, OPEN = "dormant", "awake", "speaking", "open"

WAKE_RANGE = 3.0        # tiles, as the prompt specifies

NAME = "the door"
LINES = [
    "So. Something walks the west trail again. It has been a long while since "
    "anything did that on purpose.",
    "I have been a door for nine hundred years. Before that I was a hillside, "
    "which was, frankly, less work.",
    "They carved a face on me so I would have something to do. It has not "
    "helped.",
    # index 3 is the question: the door waits here
    "Answer me this and I will open. Not a riddle — I am too old for riddles. "
    "Simply: do you intend to come back out?",
    "Hm. Everyone says that.",
    "Very well. Mind the step. There is always a step.",
]
QUESTION_INDEX = 3

# the answer prompt shown while it waits
ANSWER_HINT = "[E] yes"


class DemonDoor(object):
    def __init__(self, app):
        self.app = app
        s = app.scene
        self.b = s.by_id.get("demon_door")
        self.meta = s.by_id.get("interact_demon_door")
        self.state = DORMANT
        self.answered = False
        self.t = 0.0
        self.open_t = 0.0
        f = self.b["footprint"] if self.b else [5, 19, 8, 21]
        self.footprint = f
        self.cx = (f[0] + f[2] + 1) / 2.0
        self.cy = f[3] + 1
        ap = (self.meta or {}).get("approach_tile", [6, 22])
        self.approach = tuple(ap)
        self.size = self.b.get("size") if self.b else None
        # the braziers and torch posts that light with it, from placements
        self.braziers = [p for p in s.kind("prop") if p["asset"] == "brazier"]
        self.torches = [p for p in s.kind("prop") if p["asset"] == "torch_post"]

    # ------------------------------------------------------------------
    @property
    def lit(self):
        return self.state != DORMANT

    def distance_to_player(self):
        t = self.app.scene.tile
        p = self.app.player
        return math.hypot(self.cx - p.x / t, self.cy - p.y / t)

    def update(self, dt):
        self.t += dt
        if self.state == DORMANT and self.distance_to_player() <= WAKE_RANGE:
            self.state = AWAKE
        if self.state == OPEN:
            self.open_t += dt

    # ------------------------------------------------------------------
    def sprite_name(self):
        return {DORMANT: "door_dormant", AWAKE: "door_awake",
                SPEAKING: "door_speaking", OPEN: "door_open"}[self.state]

    def item(self):
        img = self.app.assets.sprite("demon_door/%s.png" % self.sprite_name(),
                                     self.size)
        if img is None:
            return None
        t = self.app.scene.tile
        bx = int(self.cx * t)
        by = int(self.cy * t)
        it = {"img": img, "x": bx - img.get_width() // 2,
              "y": by - img.get_height(), "baseline": by,
              "layer": "building", "shadow": True, "id": "demon_door"}
        if self.state == OPEN:
            # faint blue light spilling out of the portal onto the ground
            r = 62 + int(6 * math.sin(self.open_t * 1.7))
            it["glow"] = (warm_glow(r, (90, 150, 255), 78), r)
            it["glow_y"] = by - img.get_height() // 3
        elif self.state in (AWAKE, SPEAKING):
            r = 34
            k = 0.7 + 0.3 * math.sin(self.t * 3.1)
            it["glow"] = (warm_glow(r, (120, 190, 255), int(52 * k)), r)
            it["glow_y"] = by - int(img.get_height() * 0.62)
        return it

    def brazier_items(self):
        """The two braziers that flank the door on its island, drawn here rather
        than as ordinary props so they can be cold while the door sleeps and lit
        once it wakes. Both sprites come off the sheet: the cold one out of the
        dormant state, the lit one out of the awake state."""
        out = []
        t = self.app.scene.tile
        name = "brazier" if self.lit else "brazier_cold"
        for p in self.braziers:
            img = self.app.assets.sprite("demon_door/%s.png" % name,
                                         p.get("size"))
            if img is None:
                continue
            bx = int((p["tile_x"] + 0.5) * t)
            by = int((p["tile_y"] + 1) * t)
            out.append({
                "img": img,
                "x": bx - img.get_width() // 2,
                "y": by - img.get_height(),
                "baseline": by,
                "layer": "decor", "shadow": True,
                "id": p["id"],
            })
        return out

    def light_items(self):
        """Warm flicker on the braziers and the trail torches once it is awake."""
        if not self.lit:
            return []
        t = self.app.scene.tile
        out = []
        for p in self.braziers:
            r = 40
            k = 0.72 + 0.28 * math.sin(self.t * 7.3 + p["tile_x"])
            out.append({
                "img": warm_glow(r, (255, 176, 84), int(120 * k)),
                "x": int((p["tile_x"] + 0.5) * t) - r,
                "y": int((p["tile_y"] + 0.35) * t) - r,
                "baseline": int((p["tile_y"] + 1) * t) - 1,
                "layer": "decor", "shadow": False,
                "id": "brazier_glow_%s" % p["id"],
            })
        for p in self.torches:
            r = 30
            k = 0.68 + 0.32 * math.sin(self.t * 9.1 + p["tile_y"] * 1.7)
            out.append({
                "img": warm_glow(r, (255, 190, 110), int(96 * k)),
                "x": int((p["tile_x"] + 0.5) * t) - r,
                "y": int((p["tile_y"] - 0.1) * t) - r,
                "baseline": int((p["tile_y"] + 1) * t) - 1,
                "layer": "decor", "shadow": False,
                "id": "torch_glow_%s" % p["id"],
            })
        return out

    # ------------------------------------------------------------------
    def talk(self):
        if self.state == DORMANT:
            self.state = AWAKE
        if self.state == OPEN:
            self.app.dialogue.open(NAME, [
                "The portal turns. It is not in a hurry and neither, "
                "apparently, are you."], portrait=self._portrait())
            return
        self.state = SPEAKING

        def on_advance(i):
            # It only opens once its question has actually been answered - the
            # player pressing on past QUESTION_INDEX is the answer.
            if i > QUESTION_INDEX:
                self.answered = True

        def on_close():
            self.state = OPEN if self.answered else AWAKE

        self.app.dialogue.open(NAME, LINES, portrait=self._portrait(),
                               on_close=on_close, on_advance=on_advance)

    def _portrait(self):
        """Its own face, cropped from the speaking state, is the portrait."""
        img = self.app.assets.sprite("demon_door/door_speaking.png", None)
        return img

    def register_interactions(self):
        app = self.app
        app.interact.register("demon_door", self.cx, self.cy + 0.6,
                             "the door", self.talk, radius=3.0, height=44)
