"""One place that hands out fonts.

`pygame.font.SysFont` looks up fonts installed on the host. There are none in
WebAssembly, so every SysFont call in a browser build silently falls back to
something arbitrary or renders nothing at all - the game's text simply vanishes.

So everything goes through `pygame.font.Font(None, size)` instead: pygame's own
bundled default face, which is present on the desktop and inside a pygbag build
alike. That also means the text is pixel-identical on every platform, which the
SysFont version never was - "georgia,times,serif" resolved to a different face on
each machine.

The default face renders larger than a named face at the same nominal size, so
the sizes here are re-tuned rather than carried over. It is also already a *bold*
face (freesansbold), so calling `set_bold` on it stacks a synthetic bold on top
and everything comes out looking shouted - emphasis is done with size instead.

A hand-authored bitmap font would be better still - crisper against pixel art at
these sizes, and in keeping with the authored tiles, trees and gorilla - but that
is ~95 glyphs of work and this is not the moment. Noted in the report.
"""
import pygame

# name -> (point size, bold). Named roles rather than raw numbers so the sizes
# stay consistent wherever they are used.
ROLES = {
    "dialogue": 19,
    "speaker": 22,      # the speaker's name stands out by size, not by weight
    "hint": 14,
    "label": 16,
    "hud": 16,
    "title": 30,
}

_cache = {}


def font(role):
    """The font for a named role. Cached: constructing a Font is not free and
    these are asked for every frame."""
    if role in _cache:
        return _cache[role]
    f = pygame.font.Font(None, ROLES.get(role, 16))
    _cache[role] = f
    return f


def clear():
    """Drop the cache. Only needed if the display is re-initialised."""
    _cache.clear()
