"""The player: WASD/arrow movement, four-directional, animation driven by
movement, and the interact key.

Spawns at the south road mouth so the first thing you do is walk north into the
square, which is what placements.json's player_spawn note asks for.
"""
import pygame

from . import config
from .entity import SpriteSet, Walker
from .light import warm_glow

IDLE_CYCLE = 2.4     # seconds per front-idle pose (pipe, staff, puff)


class Player(Walker):
    def __init__(self, app):
        self.app = app
        scene = app.scene
        sx, sy = scene.spawn_of("player_spawn") or (30, 57)
        t = scene.tile
        Walker.__init__(self, scene, (sx + 0.5) * t, (sy + 0.7) * t,
                        speed=config.PLAYER_SPEED)
        p = scene.by_id.get("player_spawn", {})
        self.sprites = SpriteSet(
            app.assets, "player", p.get("size"),
            idle=["idle_front_0", "idle_front_1", "idle_front_2", "idle_front_3"],
            walk=["walk_side_0", "walk_side_1", "walk_side_2", "walk_side_3"],
            back=["back_0", "back_1", "back_2", "back_3"],
            portraits=["portrait_neutral", "portrait_talking", "portrait_grinning"])
        self.idle_t = 0.0
        self.frozen = False      # true while a conversation is open
        self.scripted = False    # true when a --script capture drives movement

    # ------------------------------------------------------------------
    def update(self, dt):
        if self.scripted:
            return       # game/scripted.py calls apply() for us
        keys = pygame.key.get_pressed()
        dx = dy = 0.0
        if not self.frozen:
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                dx -= 1.0
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                dx += 1.0
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                dy -= 1.0
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                dy += 1.0
        if dx and dy:
            k = 0.7071      # no diagonal speed bonus
            dx *= k
            dy *= k
        self.apply(dx, dy, dt)

    def apply(self, dx, dy, dt):
        """Movement, split out so a scripted walk can drive it for captures."""
        self.face_from(dx, dy)
        if dx or dy:
            self.moving = self.try_move(dx * self.speed, dy * self.speed)
        else:
            self.moving = False
        self.advance_anim(dt, rate=10.0)
        self.idle_t += dt
        # clamp inside the map
        w, h = self.scene.pixel_bounds()
        self.x = max(8.0, min(self.x, w - 8.0))
        self.y = max(12.0, min(self.y, h - 4.0))

    # ------------------------------------------------------------------
    def image(self):
        phase = self.idle_t / IDLE_CYCLE
        return self.sprites.frame(self.facing, self.moving, self.anim, phase)

    def items(self):
        img = self.image()
        if img is None:
            return []
        bx, by = int(self.x), int(self.y)
        it = {
            "img": img,
            "x": bx - img.get_width() // 2,
            "y": by - img.get_height(),
            "baseline": by,
            "layer": "entity",
            "shadow": True,
            "id": "player",
        }
        # the staff crystal throws a faint blue light
        gr = 20
        it["glow"] = (warm_glow(gr, (150, 200, 255), 60), gr)
        it["glow_y"] = by - img.get_height() + img.get_height() // 4
        return [it]
