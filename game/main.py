"""IronHaven entry point.

    python -m game.main                     play it
    python -m game.main --headless --shot renders/x.png
    python -m game.main --headless --gif renders/x.gif --seconds 10

The headless paths exist so every phase can capture its own screenshot and GIF
deterministically, with no window manager and no ffmpeg (Pillow writes the GIF).
"""
import argparse
import os
import sys


def parse_args(argv=None):
    ap = argparse.ArgumentParser(prog="ironhaven")
    ap.add_argument("--headless", action="store_true",
                    help="render with the SDL dummy driver, no window")
    ap.add_argument("--shot", metavar="PATH", help="write one PNG and exit")
    ap.add_argument("--gif", metavar="PATH", help="write an animated GIF and exit")
    ap.add_argument("--map", metavar="PATH",
                    help="render the whole 60x60 map to one PNG and exit")
    ap.add_argument("--seconds", type=float, default=10.0,
                    help="GIF length in seconds (default 10)")
    ap.add_argument("--fps", type=int, default=10, help="GIF frame rate")
    ap.add_argument("--gif-scale", type=float, default=0.5,
                    help="scale GIF frames by this factor to keep the file small")
    ap.add_argument("--gif-colors", type=int, default=96,
                    help="GIF palette size")
    ap.add_argument("--warmup", type=float, default=0.0,
                    help="seconds of simulation to run before capturing")
    ap.add_argument("--at", metavar="X,Y",
                    help="centre the camera on this tile instead of the player")
    ap.add_argument("--script", metavar="NAME",
                    help="run a named scripted walk instead of reading input")
    ap.add_argument("--seed", type=int, default=1734,
                    help="RNG seed, so a capture is reproducible")
    ap.add_argument("--door", choices=["dormant", "awake", "speaking", "open"],
                    help="force the demon door into this state, for captures")
    ap.add_argument("--talk", metavar="NPC_ID",
                    help="open this NPC's conversation, for captures "
                         "(e.g. business_gorilla, wizard_keith, master_chef)")
    ap.add_argument("--talk-line", type=int, default=0,
                    help="advance the conversation to this line before capturing")
    ap.add_argument("--debug-collision", action="store_true",
                    help="tint blocked tiles red")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    # imported after the driver is set, because pygame reads it at init
    from .app import App
    app = App(args)
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
