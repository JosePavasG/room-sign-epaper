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
from config import ROOM_LABEL, WARN_MINUTES  # noqa: E402

OUTPUT = ROOT / "docs" / "screenshots"


def render(events, now, name, room=ROOM_LABEL, online=True, scale=2, level=(85, False)):
    buffer = bytearray(dashboard.WIDTH * dashboard.HEIGHT // 8)
    target = framebuf.FrameBuffer(buffer, dashboard.WIDTH, dashboard.HEIGHT, framebuf.MONO_HLSB)
    model = schedule.describe(events, now, WARN_MINUTES * 60, room, online)
    model["battery"] = level
    dashboard.draw(target, model)
    image = Image.frombytes("1", (dashboard.WIDTH, dashboard.HEIGHT), bytes(buffer))
    paper = Image.new("RGB", image.size, (222, 222, 214))  # ePaper white is a light grey
    paper.paste((28, 28, 28), mask=image.point(lambda value: 0 if value else 255))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    paper.resize((image.width * scale, image.height * scale), Image.NEAREST).save(OUTPUT / (name + ".png"))
    print("saved", OUTPUT / (name + ".png"))


def render_side(name, paint, scale=2):
    buffer = bytearray(dashboard.WIDTH * dashboard.HEIGHT // 8)
    target = framebuf.FrameBuffer(buffer, dashboard.WIDTH, dashboard.HEIGHT, framebuf.MONO_HLSB)
    paint(target)
    image = Image.frombytes("1", (dashboard.WIDTH, dashboard.HEIGHT), bytes(buffer))
    paper = Image.new("RGB", image.size, (222, 222, 214))
    paper.paste((28, 28, 28), mask=image.point(lambda value: 0 if value else 255))
    paper.resize((image.width * scale, image.height * scale), Image.NEAREST).save(OUTPUT / (name + ".png"))
    print("saved", OUTPUT / (name + ".png"))


def sample(now):
    """Bookings around 10:30 today, one of them lasting whole days."""
    day, hour = clock.midnight(now), 3600
    return [
        {"title": "Revisión trimestral de firmware de la báscula SmartWeight", "start": day + 10.25 * hour, "end": day + 10.92 * hour,
         "organizer": "Jose Pavas", "guests": ["Ana María Restrepo", "Carlos Mesa", "Laura Ríos", "Sergio Luna", "Camilo Vargas"]},
        {"title": "Planeación sprint 48", "start": day + 11.17 * hour, "end": day + 12.17 * hour, "organizer": "Ana Gómez", "guests": ["Jose", "Carlos"]},
        {"title": "Auditoría de calidad", "start": day + 2 * 86400, "end": day + 5 * 86400, "organizer": "Laura Ríos", "guests": []},
        {"title": "Demo cliente", "start": day + 6 * 86400 + 9 * hour, "end": day + 6 * 86400 + 10.5 * hour, "organizer": "Carlos Mesa", "guests": ["Jose"]},
    ]


def main():
    now = clock.now()
    if "--feed" in sys.argv:
        import net
        data = net.get_json(sys.argv[sys.argv.index("--feed") + 1])
        render(data["events"], now, "live", schedule.title_case(data.get("room", ROOM_LABEL)))
        return
    day = clock.midnight(now)
    events = sample(now)
    render(events, day + 10.5 * 3600, "busy")
    clash = [dict(events[0]), {"title": "Entrevista candidato firmware", "start": day + 10.5 * 3600, "end": day + 11.5 * 3600, "organizer": "Marta Vélez", "guests": ["Ana Gómez"]}] + events[1:]
    render(clash, day + 10.6 * 3600, "busy_two_at_once")
    crowd = [dict(events[0], guests=["Ana María Restrepo", "Carlos Mesa", "Laura Ríos", "Sergio Luna", "Camilo Vargas", "Marta Vélez", "Camila Restrepo", "Daniel Ospina", "Lucía Franco", "Andrés Zapata", "Paula Giraldo", "Mateo Cardona", "Juliana Torres", "Felipe Gómez", "Natalia Henao", "Santiago Mejía", "Valentina Rojas", "David Castaño"])] + events[1:]
    render(crowd, day + 10.5 * 3600, "busy_many_guests")
    crowd[0]["title"] = "Comité"
    render(crowd, day + 10.5 * 3600, "busy_many_guests_short_title")
    render(events, day + 11.07 * 3600, "soon", level=(60, True))
    render(events, day + 14 * 3600, "free")
    short = [dict(events[0], title="Hola", guests=["Sofía Torres"])]
    render(short, day + 9 * 3600, "free_short_title")
    render([], day + 14 * 3600, "free_no_bookings", level=(None, False))
    render(events, day + 10.5 * 3600, "offline", online=False, level=(10, False))
    today = clock.day_label(now)
    many = events + [dict(events[3], start=events[3]["start"] + extra * 86400, end=events[3]["end"] + extra * 86400, title="Comité semanal") for extra in range(1, 10)]
    for name, source in (("key2_agenda_many", many), ("key2_agenda_few", events), ("key2_agenda_two", events[2:]), ("key2_agenda_none", [])):
        rows, more = schedule.listing(source, day + 10.5 * 3600, dashboard.LIST_ROWS)
        render_side(name, lambda target: dashboard.draw_agenda(target, ROOM_LABEL, today, True, rows, more, (100, False)))
    advice = ("Escanea el código: se abre Google Calendar con la sala ya agregada.", "Usa tu cuenta de Sento, pon el nombre y los invitados, y guarda.")
    facts = (("Wi-Fi", "Oficina"), ("Batería", "4.1 V"))
    render_side("key3_help", lambda target: dashboard.draw_info(target, ROOM_LABEL, today, True, advice, facts, (45, False)))
    # the largest real booking seen on the room calendar (4 guests, 21-character title) plus a 50 % margin
    margin = [{"title": "Follow-up SmartWeight con campo", "start": day + 10.25 * 3600, "end": day + 11.25 * 3600, "organizer": "Marta Vélez",
               "guests": ["Camila Restrepo", "Daniel Ospina", "Lucía Franco", "Andrés Zapata", "Paula Giraldo", "Mateo Cardona"]}]
    render(margin + events[1:], day + 10.5 * 3600, "busy_six_guests")


if __name__ == "__main__":
    main()
