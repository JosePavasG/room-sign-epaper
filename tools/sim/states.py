"""Every state the sign can show, each one painted by the board's own program."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

from PIL import Image

from virtual_board import VirtualBoard

HOUR, DAY = 3600, 86400
MORNING = 1797433200  # Wednesday 16 December 2026, 10:00 in Bogota
MAX_CYCLES = 6


def booking(title: str, start_h: float, hours: float, organizer: str = "Ana Gómez", guests: tuple[str, ...] = ()) -> dict:
    """A booking that starts `start_h` hours after MORNING."""
    start = int(MORNING + start_h * HOUR)
    return {"title": title, "start": start, "end": int(start + hours * HOUR), "organizer": organizer, "guests": list(guests)}


TEAM = ("Carlos Mesa", "Laura Ríos", "Sergio Luna", "Camilo Vargas")
CROWD = TEAM + ("Marta Vélez", "Camila Restrepo", "Daniel Ospina", "Lucía Franco", "Andrés Zapata", "Paula Giraldo",
                "Mateo Cardona", "Juliana Torres", "Felipe Gómez", "Natalia Henao", "Santiago Mejía", "Valentina Rojas")
REVIEW = booking("Revisión de firmware", -0.5, 1.5, guests=TEAM)
LATER = booking("Planeación sprint 48", 4, 1, "Laura Ríos", TEAM[:1])
NEXT_WEEK = booking("Comité de producto", 6 * 24 + 1, 1, "Carlos Mesa", TEAM[1:])
WHOLE_DAYS = booking("Auditoría de calidad", 2 * 24 - 10, 72, "Laura Ríos")
MANY = [REVIEW, LATER, WHOLE_DAYS] + [booking("Seguimiento SmartWeight", 24 * day + 5.25, 1, "Marta Vélez") for day in range(6, 14)]

# name, bookings, and what differs from a connected sign with a charged battery that nobody touches
STATES: tuple[tuple[str, list[dict], dict], ...] = (
    ("Free, next booking today", [LATER], {}),
    ("Free, next booking another day", [NEXT_WEEK], {}),
    ("Free, next booking lasts whole days", [WHOLE_DAYS], {}),
    ("Free, no bookings", [], {}),
    ("About to start", [booking("Demo cliente", 0.1, 1, guests=TEAM[:2])], {}),
    ("Busy", [REVIEW], {}),
    ("Alert, two bookings at once", [REVIEW, booking("Entrevista candidato", -0.25, 2, "Marta Vélez")], {}),
    ("Alert, three bookings at once", [REVIEW, booking("Entrevista candidato", -0.25, 2, "Marta Vélez"), booking("Demo cliente", 0.1, 1, guests=TEAM[:2])], {}),
    ("Busy, booking of several days", [booking("Feria de ciencia", -1, 27, "Laura Ríos")], {}),
    ("Busy, long title and many guests", [booking("Revisión trimestral de firmware de la báscula SmartWeight", -0.5, 2, guests=CROWD)], {}),
    ("Agenda, many bookings", MANY, {"key": 2}),
    ("Agenda, up to four bookings", [REVIEW, LATER, WHOLE_DAYS, NEXT_WEEK], {"key": 2}),
    ("Agenda, up to three bookings", [REVIEW, LATER, NEXT_WEEK], {"key": 2}),
    ("Agenda, no bookings", [], {"key": 2}),
    ("Book the room", [LATER], {"key": 3}),
    ("No connection, last known bookings", [LATER], {"goes_offline": True}),
    ("First start without connection", [], {"offline": True, "start": MORNING - 27 * 365 * DAY}),
    ("No connection, the calendar never answered", [], {"offline": True}),
    ("Low battery", [LATER], {"battery_mv": 3550}),
    ("Charging, from an adapter or a computer", [LATER], {"battery_mv": 3800, "charger_mv": 4000}),
    ("No battery, powered by USB", [LATER], {"battery_mv": 0}),
)


def paint(app_dir: Path, bookings: list[dict], key: int = 0, offline: bool = False, goes_offline: bool = False,
          start: float = MORNING, battery_mv: int = 4050, charger_mv: int = 0) -> Image.Image:
    """Run the board until it shows the state."""
    line = {"down": offline}

    def feed() -> dict:
        if line["down"]:
            raise OSError("simulated: no connection")
        return {"room": "SALA TECH", "events": bookings}

    Path("cache.json").unlink(missing_ok=True)
    pictures: list[Image.Image] = []
    board = VirtualBoard(app_dir, pictures.append, feed, start, battery_mv, refresh_s=0)

    def until(count: int, before_wake: Callable[[], None]) -> None:
        for _ in range(MAX_CYCLES):
            board.cycle()
            if len(pictures) >= count:
                return
            before_wake()
            board.wait_for_wake()
        raise RuntimeError("the sign did not paint the state")

    until(1, lambda: None)
    if key:
        board.press(key)
        board.wait_for_wake()
        until(2, lambda: None)
    if goes_offline:
        line["down"] = True
        board.press(1)  # the key repaints at once and then asks the calendar
        board.wait_for_wake()
        until(3, lambda: None)
    if charger_mv:
        board.battery_mv = charger_mv  # plugging the charger lifts the voltage: that is how the sign notices
        board.skip()
        board.wait_for_wake()
        until(2, lambda: None)
    return pictures[-1]


def all_states(app_dir: Path) -> Iterator[tuple[str, Image.Image]]:
    """(name, picture) of every state. The working folder must be a scratch one with fonts/ and assets/."""
    if not Path("assets/qr.bin").exists():
        print("app/assets/qr.bin not found: the booking screen has no QR code (tools/build_qr.py makes it)")
    for name, bookings, settings in STATES:
        yield name, paint(app_dir, bookings, **settings)


def sheet(states: list[tuple[str, Image.Image]], columns: int = 4) -> Image.Image:
    """All the states on one picture, with their names."""
    from PIL import ImageDraw, ImageFont

    width, height, gap, line = 400, 300, 24, 30
    rows = -(-len(states) // columns)
    page = Image.new("RGB", (gap + columns * (width + gap), gap + rows * (height + line + gap)), "#3a3a3a")
    pen, face = ImageDraw.Draw(page), ImageFont.load_default(17)
    for index, (name, picture) in enumerate(states):
        x, y = gap + index % columns * (width + gap), gap + index // columns * (height + line + gap)
        pen.text((x, y), f"{index + 1}. {name}", "#ffffff", face)
        page.paste(picture, (x, y + line))
    return page
