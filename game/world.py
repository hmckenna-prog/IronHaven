"""Assemble the world's systems in draw order.

Phase 0 has only the placeholder, which proves the window, the scene load and
the camera clamp all work. Later phases append the terrain renderer, the
buildings, the player, the crowd and the ambient life.
"""
from . import config


def build_world(app):
    app.systems.append(Placeholder(app))


class Placeholder(object):
    """Phase 0: an empty window that has genuinely loaded the scene."""

    def __init__(self, app):
        self.app = app

    def draw(self, surf):
        a = self.app
        s = a.scene
        surf.fill((30, 40, 33))
        lines = [
            "IronHaven",
            "",
            "scene.json loaded: %dx%d tiles at %dpx" % (s.w, s.h, s.tile),
            "%d placements  %s" % (
                len(s.placements),
                "  ".join("%s:%d" % (k, len(v)) for k, v in sorted(s.by_kind.items()))),
            "camera clamped to %dx%d px" % s.pixel_bounds(),
            "",
            "phase 0 - scaffold. terrain lands in phase 2.",
        ]
        y = config.SCREEN_H // 2 - 70
        for i, t in enumerate(lines):
            if not t:
                y += 10
                continue
            font = a.big if i == 0 else a.font
            img = font.render(t, True, (222, 214, 190) if i == 0 else (150, 160, 148))
            surf.blit(img, ((config.SCREEN_W - img.get_width()) // 2, y))
            y += img.get_height() + 6
