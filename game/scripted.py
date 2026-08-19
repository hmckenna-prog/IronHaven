"""Scripted walks, so a capture is reproducible and shows what it is meant to.

A route is a list of tile waypoints; the walker steers toward each in turn and
the camera follows exactly as it does in play. Used only by --script captures;
it never touches the interactive path.
"""
import math

ROUTES = {
    # phase 4: south edge -> up the south road -> into the square -> round the
    # well -> east over the bridge and back
    "walk": [(30, 57), (30, 50), (30, 44), (30, 38), (30, 34), (29, 32),
             (26, 30), (26, 27), (31, 26), (33, 29), (38, 30), (43, 30),
             (48, 30), (44, 31), (38, 31), (33, 33), (30, 35)],
    # phase 9: through the crowded square
    "square": [(30, 40), (30, 36), (30, 33), (28, 31), (26, 29), (27, 26),
               (30, 25), (33, 26), (34, 28), (33, 31), (30, 33), (30, 37)],
    # phase 6: the dojo
    "dojo": [(31, 22), (33, 19), (35, 18), (36, 16), (36, 13), (38, 13),
             (39, 15), (37, 17), (35, 17)],
    # phase 6: down the west trail to the demon door
    "demon": [(18, 30), (13, 29), (9, 28), (7, 26), (6, 24), (6, 23), (6, 22)],
}


class ScriptedWalk(object):
    def __init__(self, app, name):
        self.app = app
        self.route = [tuple(p) for p in ROUTES.get(name, ROUTES["walk"])]
        self.i = 1
        self.done = False
        if self.route:
            t = app.scene.tile
            sx, sy = self.route[0]
            app.player.x = (sx + 0.5) * t
            app.player.y = (sy + 0.7) * t

    def update(self, dt):
        p = self.app.player
        if self.done or self.i >= len(self.route):
            p.apply(0.0, 0.0, dt)
            return
        t = self.app.scene.tile
        tx, ty = self.route[self.i]
        gx, gy = (tx + 0.5) * t, (ty + 0.7) * t
        dx, dy = gx - p.x, gy - p.y
        d = math.hypot(dx, dy)
        if d < 5.0:
            self.i += 1
            if self.i >= len(self.route):
                self.done = True
            p.apply(0.0, 0.0, dt)
            return
        p.apply(dx / d, dy / d, dt)
