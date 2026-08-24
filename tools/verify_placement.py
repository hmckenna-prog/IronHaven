"""Draw every supplied footprint, door tile and collider over the rendered map,
so sprite alignment can be checked by eye against the layout data rather than
taken on trust.

Usage:  python tools/verify_placement.py renders/_placement_overlay.png
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "renders/_placement_overlay.png"
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from game.main import parse_args
    from game.app import App

    args = parse_args(["--headless"])
    app = App(args)
    w, h = app.scene.pixel_bounds()
    from game import config
    full = pygame.Surface((w, h))
    saved = (config.SCREEN_W, config.SCREEN_H)
    config.SCREEN_W, config.SCREEN_H = w, h
    try:
        app.camera.world_w, app.camera.world_h = w, h
        app.camera.x = app.camera.y = 0.0
        app.update(1.0 / 60)
        for s in app.systems:
            if hasattr(s, "draw"):
                s.draw(full)
    finally:
        config.SCREEN_W, config.SCREEN_H = saved

    t = app.scene.tile
    from game import fonts
    font = fonts.font("hint")
    for b in app.scene.kind("building"):
        x0, y0, x1, y1 = b["footprint"]
        r = pygame.Rect(x0 * t, y0 * t, (x1 - x0 + 1) * t, (y1 - y0 + 1) * t)
        pygame.draw.rect(full, (255, 220, 60), r, 2)
        if b.get("collider"):
            c = b["collider"]
            cr = pygame.Rect(c[0] * t, c[1] * t,
                             (c[2] - c[0] + 1) * t, (c[3] - c[1] + 1) * t)
            pygame.draw.rect(full, (255, 80, 80), cr, 1)
        if b.get("door"):
            dx, dy = b["door"]
            pygame.draw.rect(full, (80, 255, 120),
                             pygame.Rect(dx * t + 4, dy * t + 4, t - 8, t - 8), 3)
        lab = font.render(b["id"], True, (255, 255, 255), (0, 0, 0))
        full.blit(lab, (x0 * t + 2, y0 * t + 2))

    for p in app.scene.kind("prop"):
        pygame.draw.circle(full, (120, 200, 255),
                           (int(p["tile_x"] * t + t // 2), int(p["tile_y"] * t + t // 2)), 3)
    for f in app.scene.kind("fauna"):
        pygame.draw.circle(full, (255, 160, 60),
                           (int(f["tile_x"] * t + t // 2), int(f["tile_y"] * t + t // 2)), 3)
    for c in app.scene.kind("character"):
        pygame.draw.circle(full, (255, 60, 220),
                           (int(c["tile_x"] * t + t // 2), int(c["tile_y"] * t + t // 2)), 5)

    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    pygame.image.save(full, out)
    print("wrote %s" % out)
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
