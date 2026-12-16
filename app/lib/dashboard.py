"""What the sign paints on its 400 x 300 black and white panel. Nothing moves.

Three screens share the header (logo, Wi-Fi state, battery, room, date), a top card with one big word
and a tall second card, always in the same places:

    SENTO         wifi✓  [▮▮▮ ] 85%  ( Sala Tech )  jue 10 dic
    ╭────────────────────────────────────────────────────╮
    │  Ocupada                           hasta 10:55 am  │   top card
    ╰────────────────────────────────────────────────────╯
    ╭────────────────────────────────────────────────────╮
    │ (En curso)  jue 10 · 10:15 – 10:55 am              │
    │ Title of the meeting, up to four lines             │   second card
    │ ────────────────────────────────────────────────── │
    │ Reservó   Jose Pavas                               │
    │ Con       Ana, Carlos, Laura …                     │
    ╰────────────────────────────────────────────────────╯

draw         the room right now (KEY1): the state is told by shape as well as by word, so it
             reads from across a corridor: solid black is busy, striped is about to be used,
             outlined is free. Bookings that clash are an alert: a warning triangle and their list.
draw_unknown the sign could not get the bookings, so it does not say whether the room is free.
draw_agenda  every coming booking (KEY2).
draw_info    a QR code to book the room, and the state of the sign (KEY3).
"""

import framebuf

from bitfont import Font

BLACK, WHITE = 0, 1  # same values as the SSD1683 driver
WIDTH, HEIGHT = 400, 300
LEFT, RIGHT = 12, 388
_fonts = {}
_bitmaps = {}


def font(name):
    if name not in _fonts:
        _fonts[name] = Font("fonts/" + name + ".fnt")
    return _fonts[name]


def bitmap(target, path, x, y, colour):
    """Draw a 1-bit picture made by tools/build_logo.py or build_qr.py; returns (width, height), or None if absent.
    With `colour` None nothing is painted: the call only measures the picture."""
    if path not in _bitmaps:
        try:
            with open(path, "rb") as source:
                data = bytearray(source.read())
        except OSError:
            _bitmaps[path] = None
            return None
        width, height = data[0] | (data[1] << 8), data[2] | (data[3] << 8)
        _bitmaps[path] = (framebuf.FrameBuffer(memoryview(data)[4:], width, height, framebuf.MONO_HLSB), width, height)
    if _bitmaps[path] is None:
        return None
    picture, width, height = _bitmaps[path]
    if colour is None:
        return width, height
    palette = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)
    palette.pixel(1, 0, colour)
    palette.pixel(0, 0, 1 - colour)
    target.blit(picture, x, y, 1 - colour, palette)  # key = translated background, see bitfont
    return width, height


WIFI_WIDTH = 32


def wifi(target, x, y, online):
    """The Wi-Fi fan with a tick beside it when the last calendar check worked, a cross when it failed."""
    for row in range(15):
        for column in range(21):
            across, up = column - 10, 14 - row
            reach = across * across + up * up
            arc = 25 <= reach <= 42 or 81 <= reach <= 110 or 156 <= reach <= 196
            if reach <= 3 or (arc and abs(across) <= up + 1):
                target.pixel(x + column, y + row, BLACK)
    mark_x, mark_y = x + 24, y + 7
    for shift in range(2):  # two passes make the strokes 2 px thick
        if online:
            target.line(mark_x, mark_y + 3 + shift, mark_x + 2, mark_y + 5 + shift, BLACK)
            target.line(mark_x + 2, mark_y + 5 + shift, mark_x + 7, mark_y + shift, BLACK)
        else:
            target.line(mark_x + shift, mark_y, mark_x + 6 + shift, mark_y + 6, BLACK)
            target.line(mark_x + 6 + shift, mark_y, mark_x + shift, mark_y + 6, BLACK)


def guests_rows(names, limit, lines, face):
    """Everybody if they fit in `lines` rows; otherwise as many as fit and how many more ("... y 3 más")."""
    if not names:
        return ["nadie más"]
    for shown in range(len(names), 0, -1):
        rest = len(names) - shown
        rows = face.wrap(", ".join(names[:shown]) + (" y {} más".format(rest) if rest else ""), limit)
        if len(rows) <= lines:
            return rows
    return [face.clip(names[0], limit - face.width(" y 99 más")) + " y {} más".format(len(names) - 1)]


def frame(target):
    """A thin line around the whole panel, marking where the screen ends."""
    target.rect(0, 0, WIDTH, HEIGHT, BLACK)


def _inset(radius, row):
    """How far a rounded corner of `radius` cuts into row `row` (0 = the outermost row)."""
    if row >= radius:
        return 0
    rise = 2 * (radius - row) - 1  # twice the distance from the corner's centre, to stay in whole numbers
    reach = int((4 * radius * radius - rise * rise) ** 0.5 + 1) // 2
    return radius - reach


def round_rect(target, x, y, width, height, radius, colour):
    """A filled rectangle with rounded corners."""
    radius = min(radius, width // 2, height // 2)
    for row in range(radius):
        inset = _inset(radius, row)
        target.hline(x + inset, y + row, width - 2 * inset, colour)
        target.hline(x + inset, y + height - 1 - row, width - 2 * inset, colour)
    target.fill_rect(x, y + radius, width, height - 2 * radius, colour)


def round_frame(target, x, y, width, height, radius, thickness):
    """A rounded outline in black around a white inside."""
    round_rect(target, x, y, width, height, radius, BLACK)
    round_rect(target, x + thickness, y + thickness, width - 2 * thickness, height - 2 * thickness, radius - thickness, WHITE)


def pill(target, face, text, x, y, right=False, width=0):
    """White text on a black capsule, at least `width` wide; returns the x where the capsule ends (or starts, if `right`)."""
    width, height = max(width, face.width(text) + 16), face.height + 2
    if right:
        x -= width
    round_rect(target, x, y, width, height, height // 2, BLACK)
    face.draw(target, text, x + (width - face.width(text)) // 2, y + 1, WHITE)
    return x if right else x + width


def warning(target, x, y):
    """A white warning triangle, 42 x 38, with its exclamation mark."""
    for row in range(38):
        half = 1 + row * 20 // 37
        target.hline(x + 21 - half, y + row, 2 * half, WHITE)
    for row in range(14):  # the mark narrows towards its dot
        target.hline(x + 18 + row // 7, y + 13 + row, 6 - 2 * (row // 7), BLACK)
    target.fill_rect(x + 19, y + 30, 4, 4, BLACK)


CARD_LINE = 2  # outline of both cards, pixels


def slab(target, model):
    """The state, as big as the panel allows, and until when it lasts."""
    top, height, radius, busy = 32, 72, 14, model["state"] in ("Ocupada", "Cruce")
    width = RIGHT - LEFT
    ink = WHITE if busy else BLACK
    word_x = LEFT + 18
    if busy:
        round_rect(target, LEFT, top, width, height, radius, BLACK)
    else:
        round_frame(target, LEFT, top, width, height, radius, CARD_LINE)
    if model["state"] == "Pronto":  # diagonal stripes: something is about to happen
        band = 26
        for row in range(5, height - 5):
            edge = max(5, _inset(radius, min(row, height - 1 - row)) + 5)
            for column in range(edge, band):
                if (column + row) % 8 < 4:
                    target.pixel(LEFT + column, top + row, BLACK)
        word_x += band - 6
    if model["state"] == "Cruce":
        warning(target, LEFT + 16, top + 16)
        word_x += 50
    word_end = font("state").draw(target, model["state"], word_x, top + 10, ink)
    label, value, note = model["until"]
    suffix = ""
    if value[-3:] in (" am", " pm"):  # the hour big, am or pm small beside it
        value, suffix = value[:-3], value[-2:]
    space = RIGHT - 18 - word_end - 10  # what the word leaves free
    big = font("time")
    if big.width(value) > min(150, space):
        big = font("title") if font("title").width(value) <= space else font("title_small")
    middle = top + height // 2
    block = font("label").height + big.height - 6 + (font("label").height if note else 0)
    y = middle - block // 2
    right = RIGHT - 18
    if label:
        font("label").draw_right(target, label, right, y, ink)
    y += font("label").height - 4
    if suffix:
        right = font("strong").draw_right(target, suffix, right, y + big.height - font("strong").height - 3, ink) - font("strong").width(suffix) - 4
    big.draw_right(target, value, right, y, ink)
    if note:
        font("strong").draw_right(target, note, RIGHT - 18, y + big.height - 2, ink)


CARD_TOP, CARD_HEIGHT, CARD_PAD = 110, 180, 12  # the second card reaches the bottom of the panel


# Type for the booking card, biggest first: (title face, title pitch, most title lines, people face, people pitch).
BOOKING_SIZES = (
    ("headline", 31, 3, "title_small", 21),
    ("title", 24, 3, "title_small", 21),
    ("title", 24, 4, "body", 17),
    ("title_small", 19, 4, "body", 17),
)


KICKER_WIDTH = 72  # the same for "En curso" and "Próxima", so the date always starts at the same place


def message(target, title, lines):
    """A notice in the middle of the second card, when there is no booking to show."""
    big, small = font("headline"), font("body")
    y = CARD_TOP + (CARD_HEIGHT - big.height - 8 - 20 * len(lines)) // 2
    middle = (LEFT + RIGHT) // 2
    big.draw(target, title, middle - big.width(title) // 2, y, BLACK)
    y += big.height + 8
    for text in lines:
        small.draw(target, text, middle - small.width(text) // 2, y, BLACK)
        y += 20


def booking(target, model):
    """The booking in progress, about to start or next in line, in the biggest type that fits the card."""
    round_frame(target, LEFT, CARD_TOP, RIGHT - LEFT, CARD_HEIGHT, 12, CARD_LINE)
    left, limit = LEFT + CARD_PAD, RIGHT - LEFT - 2 * CARD_PAD
    top, bottom = CARD_TOP + 10, CARD_TOP + CARD_HEIGHT - 10
    if not model["title"]:
        message(target, "Sin reservas próximas", ("Puedes usarla ahora.", "Pulsa Reservar para apartarla."))
        return
    x = pill(target, font("strong"), model["kicker"], left, top - 1, width=KICKER_WIDTH)
    font("title_small").draw(target, model["period"], x + 10, top - 2, BLACK)
    top += 28
    names = [model["organizer"]] + model["guests"]
    for title_face, title_pitch, most, people_face, people_pitch in BOOKING_SIZES:
        face, people = font(title_face), font(people_face)
        rows = face.wrap(model["title"], limit)
        room = (bottom - top - min(len(rows), most) * title_pitch - 12) // people_pitch  # rows left for people
        whole = all(face.width(word) <= limit for word in model["title"].split())  # no word cut in two
        if whole and len(rows) <= most and room >= 2 and len(guests_rows(names, limit, room, people)) <= room:
            break
    if len(rows) > most:  # last resort: the last line ends in an ellipsis
        rows = rows[:most - 1] + [face.clip(" ".join(rows[most - 1:]), limit)]
        room = max(2, (bottom - top - most * title_pitch - 12) // people_pitch)
    # Who is in the meeting sits at the foot of the card, whoever booked it first; the title is
    # centred, across and down, in the space between the first line and them, whatever its length.
    listed = guests_rows(names, limit, room, people)
    foot = bottom - len(listed) * people_pitch
    y = top + max(0, (foot - 12 - top - len(rows) * title_pitch) // 2)
    for row in rows:
        face.draw(target, row, left + (limit - face.width(row)) // 2, y, BLACK)
        y += title_pitch
    y = foot
    target.hline(left, y - 7, limit, BLACK)
    for text in listed:
        people.draw(target, text, left + (limit - people.width(text)) // 2, y, BLACK)
        y += people_pitch


BATTERY_BODY, BATTERY_HEIGHT = 22, 11


def battery(target, right, y, level, charging):
    """A phone-style battery ending at `right`, with the charge left (0-100) beside it. It is filled
    up to that level, or carries a lightning bolt while it charges, from an adapter or a computer. Returns where it starts."""
    text = "{}%".format(level)
    x = font("label").draw_right(target, text, right, y + 1, BLACK) - font("label").width(text) - 5 - BATTERY_BODY - 2
    target.rect(x, y + 2, BATTERY_BODY, BATTERY_HEIGHT, BLACK)
    target.fill_rect(x + BATTERY_BODY, y + 5, 2, BATTERY_HEIGHT - 6, BLACK)  # the positive end
    if charging:
        for shift in range(2):  # a small bolt that stays clear of the outline
            target.line(x + 12 + shift, y + 4, x + 9 + shift, y + 7, BLACK)
            target.line(x + 12 + shift, y + 7, x + 9 + shift, y + 10, BLACK)
        target.hline(x + 8, y + 7, 7, BLACK)
    elif level:
        target.fill_rect(x + 2, y + 4, max(1, (BATTERY_BODY - 4) * level // 100), BATTERY_HEIGHT - 4, BLACK)
    return x


def header(target, room, date, online, level=(None, False)):
    """Logo, Wi-Fi state, battery, room and date. `level` is (charge left in percent,
    charging); without a battery the charge is None and "USB" is written instead."""
    bitmap(target, "assets/logo.bin", LEFT + 2, 6, BLACK)
    date_x = font("label").draw_right(target, date, RIGHT - 4, 8, BLACK) - font("label").width(date)
    x = pill(target, font("strong"), room, date_x - 8, 7, right=True)
    if level[0] is None:  # no cell: the sign runs from its USB socket
        x = font("label").draw_right(target, "USB", x - 10, 8, BLACK) - font("label").width("USB")
    else:
        x = battery(target, x - 10, 7, level[0], level[1])
    wifi(target, x - 10 - WIFI_WIDTH, 7, online)


def draw(target, model):
    """Paint the main screen on a 400 x 300 one-bit frame buffer."""
    target.fill(WHITE)
    frame(target)
    header(target, model["room"], model["date"], model["online"], model.get("battery", (None, False)))
    slab(target, model)
    if model["clash"]:
        clash(target, model["clash"])
    else:
        booking(target, model)


def draw_unknown(target, room, date, level=(None, False)):
    """When the sign never got the bookings, or does not know the time: it must not say the room is free."""
    target.fill(WHITE)
    frame(target)
    header(target, room, date, False, level)
    slab(target, {"state": "Sin conexión", "until": ("", "", "")})
    round_frame(target, LEFT, CARD_TOP, RIGHT - LEFT, CARD_HEIGHT, 12, CARD_LINE)
    message(target, "Reservas no disponibles", ("No se pudo consultar el calendario de la sala.", "El letrero lo seguirá intentando."))


LIST_ROWS = 9    # bookings that fit on the agenda screen, one line each
ROOMY_ROWS = 4   # up to this many, each booking gets several lines


def _roomy_list(target, rows, left, right, top, pitch, three_lines):
    """Bookings on two or three lines each (what, when, who), with a line between them."""
    width, what, when, who = right - left, font("title_small"), font("strong"), font("label")
    for row, (_short, full, title, organizer, guests) in enumerate(rows):
        y = top + row * pitch
        if row:
            target.hline(left, y - (3 if pitch < 60 else 8), width, BLACK)
        people = organizer + (" con " + ", ".join(guests) if guests else "")
        what.draw(target, what.clip(title, width), left, y, BLACK)
        x = when.draw(target, full, left, y + 17, BLACK)
        if three_lines:
            who.draw(target, who.clip(people, width), left, y + 32, BLACK)
        else:
            who.draw(target, who.clip(people, right - x - 12), x + 12, y + 17, BLACK)


CLASH_ROWS = 3


def clash(target, rows):
    """The alert: every booking that wants the room at the same time."""
    round_frame(target, LEFT, CARD_TOP, RIGHT - LEFT, CARD_HEIGHT, 12, CARD_LINE)
    left, right, top = LEFT + CARD_PAD, RIGHT - CARD_PAD, CARD_TOP + 10
    x = pill(target, font("strong"), "{} reservas a la vez".format(len(rows)), left, top - 1)
    if len(rows) > CLASH_ROWS:
        font("strong").draw(target, "{} más en la agenda".format(len(rows) - CLASH_ROWS), x + 10, top, BLACK)
    two = len(rows) == 2
    _roomy_list(target, rows[:CLASH_ROWS], left, right, top + 30, 70 if two else 45, two)


COLUMN_GAP, WHO_WIDTH = 8, 84


def _short_name(name):
    """First name and initial: "German Suarez" -> "German S."."""
    words = name.split()
    return "{} {}.".format(words[0], words[1][0]) if len(words) > 1 else name


def _compact_list(target, rows, left, right, top):
    """One line per booking in four columns (day, time, title, who), every one starting at the same x.
    Day and time are never cut: the columns are as wide as their longest text and the title gets the rest."""
    when, text = font("strong"), font("label")
    people = [row[3] for row in rows]
    if max(text.width(name) for name in people) > WHO_WIDTH:
        people = [_short_name(name) for name in people]
    people = [text.clip(name, WHO_WIDTH) for name in people]
    day_width = max(when.width(row[0][0]) for row in rows)
    when_width = day_width + 6 + max(when.width(row[0][1]) for row in rows)
    title_x = left + when_width + COLUMN_GAP
    who_x = right - max(text.width(name) for name in people)
    for row, ((day, hour), _full, title, _organizer, _guests) in enumerate(rows):
        y = top + row * 18
        when.draw(target, day, left, y, BLACK)
        when.draw(target, hour, left + day_width + 6, y, BLACK)
        text.draw(target, text.clip(title, who_x - COLUMN_GAP - title_x), title_x, y, BLACK)
        text.draw(target, people[row], who_x, y, BLACK)


def draw_agenda(target, room, date, online, rows, more, level=(None, False)):
    """Screen of KEY2: every coming booking inside one tall card under the usual header and top card."""
    target.fill(WHITE)
    frame(target)
    header(target, room, date, online, level)
    total = len(rows) + more
    count = ("", "sin reservas", "") if not total else ("en 30 días", "1 reserva" if total == 1 else "{} reservas".format(total), "")
    slab(target, {"state": "Agenda", "until": count})
    round_frame(target, LEFT, CARD_TOP, RIGHT - LEFT, CARD_HEIGHT, 12, CARD_LINE)
    left, right = LEFT + CARD_PAD, RIGHT - CARD_PAD
    top = CARD_TOP + 8
    if not rows:
        message(target, "Sin reservas próximas", ("No hay reservas en los próximos 30 días.",))
    elif len(rows) <= ROOMY_ROWS:
        three_lines = len(rows) <= 3  # what, when, who; with four bookings when and who share a line
        pitch = 164 // max(len(rows), 2) if three_lines else 41
        _roomy_list(target, rows, left, right, top, pitch, three_lines)
    else:
        _compact_list(target, rows, left, right, top)


def draw_info(target, room, date, online, advice, facts, level=(None, False)):
    """Screen of KEY3: a QR code that opens a new calendar event with the room already invited,
    and under the instructions how the sign itself is doing."""
    target.fill(WHITE)
    frame(target)
    header(target, room, date, online, level)
    slab(target, {"state": "Reservar", "until": ("escanea el", "código", "")})
    round_frame(target, LEFT, CARD_TOP, RIGHT - LEFT, CARD_HEIGHT, 12, CARD_LINE)
    left = LEFT + CARD_PAD
    limit = RIGHT - LEFT - 2 * CARD_PAD
    code = bitmap(target, "assets/qr.bin", 0, 0, None)
    if code:
        code_x = RIGHT - CARD_PAD - code[0]
        bitmap(target, "assets/qr.bin", code_x, CARD_TOP + (CARD_HEIGHT - code[1]) // 2, BLACK)
        limit = code_x - left - 10
    y = CARD_TOP + 10
    for paragraph in advice:
        for text in font("label").wrap(paragraph, limit):
            font("label").draw(target, text, left, y, BLACK)
            y += 16
        y += 4
    y = CARD_TOP + CARD_HEIGHT - 8 - 14 * len(facts)
    target.hline(left, y - 4, limit, BLACK)
    for name, value in facts:
        font("tiny").draw(target, font("tiny").clip(name + ": " + value, limit), left, y, BLACK)
        y += 14
