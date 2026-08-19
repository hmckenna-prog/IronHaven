"""Interactables: what is in range, the subtle highlight, and the key.

Anything can register: it supplies a tile position, a radius, a label and a
callback. The nearest one in range is the candidate, gets a faint pulsing outline
and a small prompt above it, and the interact key fires it.
"""
import math

import pygame

from . import config


class Interactables(object):
    def __init__(self, app):
        self.app = app
        self.items = []
        self.candidate = None
        self.font = pygame.font.SysFont("georgia,times,serif", 12, bold=True)

    def register(self, ident, tile_x, tile_y, label, on_interact,
                 radius=None, height=40):
        self.items.append({
            "id": ident, "tx": float(tile_x), "ty": float(tile_y),
            "label": label, "fn": on_interact,
            "radius": radius if radius is not None else config.INTERACT_RANGE,
            "height": height,
        })

    def moving_target(self, ident, get_pos, label, on_interact,
                      radius=None, height=40):
        """For an interactable that walks around - a villager."""
        self.items.append({
            "id": ident, "pos": get_pos, "label": label, "fn": on_interact,
            "radius": radius if radius is not None else config.INTERACT_RANGE,
            "height": height,
        })

    # ------------------------------------------------------------------
    def _pos(self, it):
        if "pos" in it:
            return it["pos"]()
        return it["tx"], it["ty"]

    def update(self, dt):
        app = self.app
        if not hasattr(app, "player"):
            return
        if app.dialogue.active:
            self.candidate = None
            return
        t = app.scene.tile
        ptx, pty = app.player.x / t, app.player.y / t
        best = None
        best_d = None
        for it in self.items:
            tx, ty = self._pos(it)
            d = math.hypot(tx - ptx, ty - pty)
            if d <= it["radius"] and (best_d is None or d < best_d):
                best, best_d = it, d
        self.candidate = best

    def fire(self):
        if self.candidate and self.candidate["fn"]:
            self.candidate["fn"]()
            return True
        return False

    # ------------------------------------------------------------------
    def draw(self, surf):
        it = self.candidate
        if not it:
            return
        app = self.app
        t = app.scene.tile
        tx, ty = self._pos(it)
        cx = int(tx * t) - app.camera.ox
        cy = int(ty * t) - app.camera.oy
        pulse = 0.62 + 0.38 * math.sin(app.time * 4.2)

        # a subtle ring on the ground, not a hard outline
        ring = pygame.Surface((44, 20), pygame.SRCALPHA)
        a = int(70 + 60 * pulse)
        pygame.draw.ellipse(ring, (255, 240, 190, a), ring.get_rect(), 2)
        pygame.draw.ellipse(ring, (255, 250, 225, a // 3),
                            ring.get_rect().inflate(-8, -5), 1)
        surf.blit(ring, (cx - 22, cy - 10))

        lab = self.font.render(it["label"], True, (28, 24, 18))
        pad = 5
        bw, bh = lab.get_width() + pad * 2, lab.get_height() + pad
        box = pygame.Surface((bw, bh), pygame.SRCALPHA)
        box.fill((238, 226, 196, int(190 + 50 * pulse)))
        pygame.draw.rect(box, (120, 100, 70, 220), box.get_rect(), 1)
        bx = cx - bw // 2
        by = cy - it["height"] - bh
        surf.blit(box, (bx, by))
        surf.blit(lab, (bx + pad, by + pad // 2))
