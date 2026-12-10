"""Draw the sign on a PC exactly as the board would, and save it as PNG.

Usage:
    python tools/preview.py                 # sample bookings, the three states
    python tools/preview.py --feed URL      # the live calendar feed

The drawing code in app/lib runs unchanged; only MicroPython's framebuf module is
replaced by tools/sim/framebuf.py. Needs Pillow. Images go to docs/screenshots/.
"""

import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools" / "sim"), str(ROOT / "app" / "lib")]
os.chdir(ROOT / "app")  # the sign opens fonts/ and assets/ relative to its own root

from PIL import Image  # noqa: E402

import clock  # noqa: E402
import dashboard  # noqa: E402
import framebuf  # noqa: E402
import schedule  # noqa: E402
from config import POLL_MINUTES, ROOM_LABEL, WARN_MINUTES  # noqa: E402

OUTPUT = ROOT / "docs" / "screenshots"
NOTICE = "Se revisa cada {} min".format(POLL_MINUTES)


def render(events, now, name, room=ROOM_LABEL, notice=NOTICE, scale=2):
    buffer = bytearray(dashboard.WIDTH * dashboard.HEIGHT // 8)
    target = framebuf.FrameBuffer(buffer, dashboard.WIDTH, dashboard.HEIGHT, framebuf.MONO_HLSB)
    dashboard.draw(target, schedule.describe(events, now, WARN_MINUTES * 60, room, notice))
    image = Image.frombytes("1", (dashboard.WIDTH, dashboard.HEIGHT), bytes(buffer))
    paper = Image.new("RGB", image.size, (222, 222, 214))  # ePaper white is a light grey
    paper.paste((28, 28, 28), mask=image.point(lambda value: 0 if value else 255))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    paper.resize((image.width * scale, image.height * scale), Image.NEAREST).save(OUTPUT / (name + ".png"))
    print("saved", OUTPUT / (name + ".png"))


def sample(now):
    """Bookings around 10:30 today, one of them lasting whole days."""
    day, hour = clock.midnight(now), 3600
    return [
        {"title": "Revisión trimestral de firmware de la báscula SmartWeight", "start": day + 10.25 * hour, "end": day + 10.92 * hour,
         "organizer": "Jose Pavas", "guests": ["Ana María Restrepo", "Carlos Mesa", "Laura Ríos", "Sergio Arias", "Cristian Acevedo"]},
        {"title": "Planeación sprint 48", "start": day + 11.17 * hour, "end": day + 12.17 * hour, "organizer": "Ana Gómez", "guests": ["Jose", "Carlos"]},
        {"title": "Auditoría de calidad", "start": day + 2 * 86400, "end": day + 5 * 86400, "organizer": "Laura Ríos", "guests": []},
        {"title": "Demo cliente", "start": day + 6 * 86400 + 9 * hour, "end": day + 6 * 86400 + 10.5 * hour, "organizer": "Carlos Mesa", "guests": ["Jose"]},
    ]


def main():
    now = clock.now()
    if "--feed" in sys.argv:
        import net
        data = net.get_json(sys.argv[sys.argv.index("--feed") + 1])
        render(data["events"], now, "live", data.get("room", ROOM_LABEL).title())
        return
    day = clock.midnight(now)
    events = sample(now)
    render(events, day + 10.5 * 3600, "busy")
    render(events, day + 11.07 * 3600, "soon")
    render(events, day + 14 * 3600, "free")
    render([], day + 14 * 3600, "free_no_bookings")
    render(events, day + 10.5 * 3600, "offline", notice="Sin conexión desde 09:40")
    # the largest real booking seen on the room calendar (4 guests, 21-character title) plus a 50 % margin
    margin = [{"title": "Follow-up SmartWeight con campo", "start": day + 10.25 * 3600, "end": day + 11.25 * 3600, "organizer": "Marta Vélez",
               "guests": ["Camila Restrepo", "Daniel Ospina", "Lucía Franco", "Andrés Zapata", "Paula Giraldo", "Mateo Cardona"]}]
    render(margin + events[1:], day + 10.5 * 3600, "busy_six_guests")


if __name__ == "__main__":
    main()
