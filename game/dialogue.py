"""The dialogue box: a portrait, a name, and one line at a time.

Interact advances; the last line closes it. The player is frozen while a
conversation is open so you cannot walk away mid-sentence.
"""
import pygame

from . import config

BOX_H = 118
PAD = 12
INK = (14, 13, 20)
PARCHMENT = (238, 226, 196)
PARCHMENT_EDGE = (176, 156, 118)
NAME_COL = (92, 62, 36)
TEXT_COL = (44, 36, 28)


class Dialogue(object):
    def __init__(self, app):
        self.app = app
        self.active = False
        self.speaker = ""
        self.lines = []
        self.index = 0
        self.portrait = None
        self.reveal = 0.0
        self.font = pygame.font.SysFont("georgia,times,serif", 15)
        self.name_font = pygame.font.SysFont("georgia,times,serif", 15, bold=True)
        self.hint_font = pygame.font.SysFont("menlo,monospace", 10)
        self.on_close = None
        self.on_advance = None

    # ------------------------------------------------------------------
    def open(self, speaker, lines, portrait=None, on_close=None, on_advance=None):
        self.active = True
        self.speaker = speaker
        self.lines = list(lines)
        self.index = 0
        self.portrait = portrait
        self.reveal = 0.0
        self.on_close = on_close
        self.on_advance = on_advance
        if hasattr(self.app, "player"):
            self.app.player.frozen = True

    def advance(self):
        """Next line, or close on the last one. Returns True if still open."""
        if not self.active:
            return False
        # if the line is still typing out, finish it instead of skipping
        if self.reveal < len(self.current()):
            self.reveal = float(len(self.current()))
            return True
        self.index += 1
        self.reveal = 0.0
        if self.index >= len(self.lines):
            self.close()
            return False
        if self.on_advance:
            self.on_advance(self.index)
        return True

    def close(self):
        self.active = False
        self.lines = []
        self.index = 0
        if hasattr(self.app, "player"):
            self.app.player.frozen = False
        if self.on_close:
            cb, self.on_close = self.on_close, None
            cb()

    def current(self):
        if 0 <= self.index < len(self.lines):
            return self.lines[self.index]
        return ""

    # ------------------------------------------------------------------
    def update(self, dt):
        if self.active:
            self.reveal = min(len(self.current()), self.reveal + dt * 52.0)

    def wrap(self, text, width):
        words = text.split()
        out = []
        line = ""
        for w in words:
            t = (line + " " + w).strip()
            if self.font.size(t)[0] <= width:
                line = t
            else:
                if line:
                    out.append(line)
                line = w
        if line:
            out.append(line)
        return out

    def draw(self, surf):
        if not self.active:
            return
        w = config.SCREEN_W - 2 * PAD
        x = PAD
        y = config.SCREEN_H - BOX_H - PAD

        panel = pygame.Surface((w, BOX_H), pygame.SRCALPHA)
        panel.fill(PARCHMENT + (246,))
        pygame.draw.rect(panel, PARCHMENT_EDGE, panel.get_rect(), 2)
        pygame.draw.rect(panel, INK, panel.get_rect(), 1)
        surf.blit(panel, (x, y))

        tx = x + 14
        if self.portrait is not None:
            # Frame the portrait at its own size and centre it vertically, rather
            # than stretching a fixed-height frame around it. Every portrait is
            # 76px tall by design (tools/scaling.PORTRAIT_H) while the box is
            # taller, so a fixed frame left a band of dead parchment above each
            # bust. Scaling the art to fill instead would mean a 1.34x runtime
            # upscale of pixel art, which Ground Rule 6 rules out.
            pw, ph = self.portrait.get_width(), self.portrait.get_height()
            fy = y + (BOX_H - ph) // 2
            frame = pygame.Rect(x + 8, fy, pw, ph)
            pygame.draw.rect(surf, (206, 190, 156), frame)
            surf.blit(self.portrait, (frame.x, frame.y))
            pygame.draw.rect(surf, NAME_COL, frame, 2)
            tx = frame.right + 14

        avail = x + w - tx - 14
        nm = self.name_font.render(self.speaker, True, NAME_COL)
        surf.blit(nm, (tx, y + 10))

        shown = self.current()[:int(self.reveal)]
        ty = y + 34
        for ln in self.wrap(shown, avail):
            surf.blit(self.font.render(ln, True, TEXT_COL), (tx, ty))
            ty += 19

        if self.reveal >= len(self.current()):
            more = "more" if self.index < len(self.lines) - 1 else "done"
            hint = self.hint_font.render("[E] %s   %d/%d" % (
                more, self.index + 1, len(self.lines)), True, (128, 110, 84))
            surf.blit(hint, (x + w - hint.get_width() - 12, y + BOX_H - 18))
