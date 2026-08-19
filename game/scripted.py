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
    # phase 6: round the pond's south shore and out along the stepping stones
    "demon": [(38, 33), (40, 38), (43, 44), (45, 46), (46, 46), (46, 45),
              (46, 43), (46, 41), (46, 40)],
}


class ScriptedWalk(object):
    """Drives the player along a route of tile waypoints.

    The legs are pathfound rather than walked in a straight line: once props
    gained colliders, lantern posts and market stalls stood in the middle of
    several straight legs and the walk stalled against them. Pathfinding also
    means a route stays valid if the layout changes.
    """

    def __init__(self, app, name):
        self.app = app
        self.route = [tuple(p) for p in ROUTES.get(name, ROUTES["walk"])]
        self.done = False
        self.leg = 0
        self.path = []
        self.step = 0
        if self.route:
            t = app.scene.tile
            sx, sy = app.pathfinder.nearest_walkable(*self.route[0])
            app.player.x = (sx + 0.5) * t
            app.player.y = (sy + 0.7) * t
        self._next_leg()

    def _next_leg(self):
        p = self.app.player
        while self.leg + 1 < len(self.route):
            self.leg += 1
            goal = self.app.pathfinder.nearest_walkable(*self.route[self.leg])
            self.path = self.app.pathfinder.path((p.tile_x, p.tile_y), goal)
            self.step = 1 if len(self.path) > 1 else 0
            if self.path:
                return
        self.done = True
        self.path = []

    def update(self, dt):
        p = self.app.player
        if self.done:
            p.apply(0.0, 0.0, dt)
            return
        if self.step >= len(self.path):
            self._next_leg()
            if self.done:
                p.apply(0.0, 0.0, dt)
                return
        t = self.app.scene.tile
        tx, ty = self.path[self.step]
        gx, gy = (tx + 0.5) * t, (ty + 0.7) * t
        dx, dy = gx - p.x, gy - p.y
        d = math.hypot(dx, dy)
        if d < 3.0:
            self.step += 1
            p.apply(0.0, 0.0, dt)
            return
        p.apply(dx / d, dy / d, dt)
