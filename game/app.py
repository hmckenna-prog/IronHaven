"""The application: window, clock, update/draw loop, and capture.

Phases add systems to `self.systems`; the loop itself does not change.
"""
import os
import random

import pygame

from . import config, fonts
from .assets import Assets
from .camera import Camera
from .scene import Scene


class App(object):
    def __init__(self, args):
        self.args = args
        random.seed(args.seed)
        pygame.init()
        pygame.display.set_caption("IronHaven")
        flags = 0
        self.screen = pygame.display.set_mode((config.SCREEN_W, config.SCREEN_H), flags)
        self.clock = pygame.time.Clock()
        self.font = fonts.font("hud")
        self.big = fonts.font("title")

        self.scene = Scene()
        self.assets = Assets()
        self.camera = Camera(self.scene)
        self.frame = 0
        self.time = 0.0
        self.running = True
        self.systems = []
        self.build()

        # camera start: on the player if there is one, else the named tile
        if self.args.at:
            tx, ty = (float(v) for v in self.args.at.split(","))
            self.camera.centre_on(tx * config.TILE, ty * config.TILE)
        else:
            sp = self.scene.spawn_of("player_spawn")
            if sp:
                self.camera.centre_on((sp[0] + 0.5) * config.TILE,
                                      (sp[1] + 0.5) * config.TILE)

    # ------------------------------------------------------------------
    def build(self):
        """Assemble the world. Overridden as phases land; kept as a hook so the
        loop below never has to change."""
        from .world import build_world
        build_world(self)

    # ------------------------------------------------------------------
    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q):
                    if self.dialogue.active:
                        self.dialogue.close()
                    else:
                        self.running = False
                elif e.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                    if self.dialogue.active:
                        self.dialogue.advance()
                    else:
                        self.interact.fire()
                else:
                    for s in self.systems:
                        if hasattr(s, "keydown") and s.keydown(e):
                            break

    def update(self, dt):
        self.time += dt
        self.frame += 1
        for s in self.systems:
            if hasattr(s, "update"):
                s.update(dt)
        forced = getattr(self.args, "door", None)
        if forced and hasattr(self, "demon_door"):
            self.demon_door.state = forced
        # camera follows the player, clamped to the map (game/camera.py)
        if hasattr(self, "player") and not getattr(self.args, "at", None):
            self.camera.follow(self.player.x, self.player.y)

    def draw(self):
        self.screen.fill((32, 44, 36))
        for s in self.systems:
            if hasattr(s, "draw"):
                s.draw(self.screen)

    # ------------------------------------------------------------------
    async def run_async(self):
        """The browser loop.

        A browser build cannot spin a blocking `while` loop: the tab has one
        thread and never yields, so the page locks up and nothing is ever
        painted. pygbag's contract is to await once per frame, which hands
        control back to the event loop to actually present the canvas and
        deliver input. Everything else - update, draw, the whole system list -
        is exactly the desktop path.
        """
        import asyncio
        dt = 1.0 / config.FPS
        while self.running:
            self.handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()
            self.clock.tick(config.FPS)
            await asyncio.sleep(0)
        pygame.quit()
        return 0

    # ------------------------------------------------------------------
    def run(self):
        if getattr(self.args, "map", None):
            return self.capture_map(self.args.map)
        if self.args.shot:
            return self.capture_shot(self.args.shot)
        if self.args.gif:
            return self.capture_gif(self.args.gif)
        dt = 1.0 / config.FPS
        while self.running:
            self.handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()
            self.clock.tick(config.FPS)
        pygame.quit()
        return 0

    # ------------------------------------------------------------------
    def _warm(self):
        forced = getattr(self.args, "door", None)
        if forced and hasattr(self, "demon_door"):
            self.demon_door.state = forced
            self.demon_door.answered = (forced == "open")
        dt = 1.0 / config.FPS
        n = int(self.args.warmup * config.FPS)
        for _ in range(n):
            self.update(dt)

    def capture_shot(self, path):
        self._warm()
        dt = 1.0 / config.FPS
        self.update(dt)
        self.draw()
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        pygame.image.save(self.screen, path)
        print("wrote %s (%dx%d)" % (path, config.SCREEN_W, config.SCREEN_H))
        pygame.quit()
        return 0

    def capture_map(self, path):
        """Render the entire map to one image by panning a full-map surface.
        Used to verify the whole town at once rather than one 26x16 window."""
        self._warm()
        self.update(1.0 / config.FPS)
        w, h = self.scene.pixel_bounds()
        full = pygame.Surface((w, h))
        saved = (config.SCREEN_W, config.SCREEN_H)
        # temporarily widen the viewport so culling does not clip the pan
        config.SCREEN_W, config.SCREEN_H = w, h
        try:
            self.camera.world_w, self.camera.world_h = w, h
            self.camera.x = self.camera.y = 0.0
            for s in self.systems:
                if hasattr(s, "draw"):
                    s.draw(full)
        finally:
            config.SCREEN_W, config.SCREEN_H = saved
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        pygame.image.save(full, path)
        print("wrote %s (%dx%d, whole map)" % (path, w, h))
        pygame.quit()
        return 0

    def capture_gif(self, path):
        """Animated GIF, written by Pillow - there is no ffmpeg on this machine.

        Frames are downscaled with NEAREST (never a smooth filter, Ground Rule 6)
        and share one palette, so the animation does not dither-crawl between
        frames and the file stays small enough to live in the repo.
        """
        from PIL import Image
        self._warm()
        dt = 1.0 / config.FPS
        step = max(1, int(round(config.FPS / float(self.args.fps))))
        total = int(self.args.seconds * config.FPS)
        k = max(0.1, min(1.0, self.args.gif_scale))
        ow, oh = int(config.SCREEN_W * k), int(config.SCREEN_H * k)
        frames = []
        for i in range(total):
            self.update(dt)
            if i % step == 0:
                self.draw()
                raw = pygame.image.tostring(self.screen, "RGB")
                im = Image.frombytes("RGB", (config.SCREEN_W, config.SCREEN_H), raw)
                if k != 1.0:
                    im = im.resize((ow, oh), Image.NEAREST)
                frames.append(im)
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        # one shared palette built from a montage of sampled frames, so every
        # frame quantizes to the same colours and the GIF does not shimmer
        sample = frames[::max(1, len(frames) // 8)]
        montage = Image.new("RGB", (ow, oh * len(sample)))
        for i, f in enumerate(sample):
            montage.paste(f, (0, i * oh))
        pal = montage.quantize(colors=max(8, min(256, self.args.gif_colors)),
                              method=Image.MEDIANCUT)
        frames = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
        frames[0].save(path, save_all=True, append_images=frames[1:],
                       duration=int(1000.0 / self.args.fps), loop=0,
                       optimize=True, disposal=2)
        kb = os.path.getsize(path) / 1024.0
        print("wrote %s (%d frames, %dx%d, %.0f KB)"
              % (path, len(frames), ow, oh, kb))
        pygame.quit()
        return 0
