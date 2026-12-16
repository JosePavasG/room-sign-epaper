# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Run the sign on a PC: the same app/main.py as the board, in a window.

Usage:
    uv run tools/simulate.py                            # the live calendar, or samples without sign_secrets.py
    uv run tools/simulate.py --demo                     # sample bookings
    uv run tools/simulate.py --at "2026-12-22 10:55"    # start the sign's clock at another time
    uv run tools/simulate.py --states                   # every state of the sign, one by one
    uv run tools/simulate.py --save sign.png            # save the first picture, without a window
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "app"
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "tools" / "sim"), str(APP_DIR / "lib")]

from virtual_board import VirtualBoard  # noqa: E402


def sample_feed() -> dict:
    """The bookings of tools/preview.py, around 10:30 of the day the simulator starts."""
    import clock
    import preview

    return {"room": "SALA TECH", "events": preview.sample(clock.now())}


def pick_feed(args: argparse.Namespace):
    """Where the bookings come from: None lets the sign ask the address in sign_secrets.py."""
    if args.events:
        data = json.loads(args.events.read_text(encoding="utf-8"))
        return lambda: data
    if args.demo or not (APP_DIR / "lib" / "sign_secrets.py").exists():
        if not args.demo:
            print("app/lib/sign_secrets.py not found: showing sample bookings")
        cached: list[dict] = []

        def feed() -> dict:
            if not cached:
                cached.append(sample_feed())
            return cached[0]
        return feed
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the room sign on a PC, in a window.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="sample bookings instead of the live calendar")
    source.add_argument("--states", action="store_true", help="show every state the sign can be in")
    source.add_argument("--events", type=Path, help="JSON file with the answer of the feed")
    parser.add_argument("--at", type=datetime.datetime.fromisoformat, metavar="TIME", help='local time to start at, "2026-12-22 10:55"')
    parser.add_argument("--battery", type=float, default=4.05, metavar="VOLTS", help="cell voltage, 0 for none (default 4.05)")
    parser.add_argument("--scale", type=int, default=2, choices=(1, 2, 3), help="size of every pixel (default 2)")
    parser.add_argument("--save", type=Path, metavar="FILE", help="save the first picture (or all the states) as PNG and leave")
    args = parser.parse_args()

    feed = (lambda: {}) if args.states else pick_feed(args)
    if feed and not (APP_DIR / "lib" / "sign_secrets.py").exists():
        import sign_secrets_example
        sys.modules["sign_secrets"] = sign_secrets_example
    target = args.save.resolve() if args.save else None
    start = args.at.timestamp() if args.at else None
    settings = {"feed": feed, "start": start, "battery_mv": int(args.battery * 1000)}

    with tempfile.TemporaryDirectory() as name:
        for folder in ("fonts", "assets"):
            shutil.copytree(APP_DIR / folder, Path(name) / folder)
        os.chdir(name)  # the files of the virtual board: what it writes never reaches the repository
        try:
            if args.states:
                import states

                pictures = list(states.all_states(APP_DIR))
                if target:
                    states.sheet(pictures).save(target)
                    print("saved", target)
                else:
                    from window import StatesViewer

                    StatesViewer(pictures, args.scale).run()
            elif target:
                pictures: list = []
                board = VirtualBoard(APP_DIR, pictures.append, refresh_s=0, **settings)
                while not pictures:
                    board.cycle()
                pictures[0].resize((pictures[0].width * args.scale, pictures[0].height * args.scale), 0).save(target)
                print("saved", target)
            else:
                from window import Simulator

                window = Simulator(args.scale)
                window.run(VirtualBoard(APP_DIR, window.frames.put, **settings))
        finally:
            os.chdir(ROOT)


if __name__ == "__main__":
    main()
