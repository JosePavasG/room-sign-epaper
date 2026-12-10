"""The one screen of the sign: 400 x 300 pixels, black and white, nothing moves.

    +------------------------------------------------+
    | SENTO                      Sala Tech  jue 10 dic |
    | [ Ocupada                         hasta 10:55 ] |   state slab
    | En curso  10:15 – 10:55                          |
    | Title of the meeting, up to three lines          |   booking on screen
    | Reservó   Jose Pavas                             |
    | Con       Ana, Carlos y 2 más                    |
    | ------------------------------------------------ |
    | hoy 11:10 – 12:10   Planeación sprint  Ana Gómez |   next three bookings
    | ------------------------------------------------ |
    | J10 V11 S12 D13 L14 M15 X16        status notice |   seven days
    +------------------------------------------------+

The state is told by shape as well as by word, so it reads from across a corridor:
a solid black slab is busy, a striped one is about to be used, an outlined one is free.
"""

import framebuf

from bitfont import Font

BLACK, WHITE = 0, 1  # same values as the SSD1683 driver
WIDTH, HEIGHT = 400, 300
LEFT, RIGHT = 12, 388
_fonts = {}
_logo = []


def font(name):
    if name not in _fonts:
        _fonts[name] = Font("fonts/" + name + ".fnt")
    return _fonts[name]


def logo(target, x, y, colour):
    if not _logo:
        with open("assets/logo.bin", "rb") as source:
            data = bytearray(source.read())
        width, height = data[0] | (data[1] << 8), data[2] | (data[3] << 8)
        _logo.append(framebuf.FrameBuffer(memoryview(data)[4:], width, height, framebuf.MONO_HLSB))
    palette = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)
    palette.pixel(1, 0, colour)
    target.blit(_logo[0], x, y, 0, palette)


def guests_rows(names, limit, lines):
    """Everybody if they fit in `lines` rows; otherwise as many as fit and how many more ("... y 3 más")."""
    if not names:
        return ["nadie más"]
    body = font("body")
    for shown in range(len(names), 0, -1):
        rest = len(names) - shown
        rows = body.wrap(", ".join(names[:shown]) + (" y {} más".format(rest) if rest else ""), limit)
        if len(rows) <= lines:
            return rows
    return [body.clip(names[0], limit - body.width(" y 99 más")) + " y {} más".format(len(names) - 1)]


def slab(target, model):
    """The state, as big as the panel allows, and until when it lasts."""
    top, height, busy = 34, 70, model["state"] == "Ocupada"
    ink = WHITE if busy else BLACK
    word_x = LEFT + 16
    if busy:
        target.fill_rect(LEFT, top, RIGHT - LEFT, height, BLACK)
    else:
        for inset in range(3):
            target.rect(LEFT + inset, top + inset, RIGHT - LEFT - 2 * inset, height - 2 * inset, BLACK)
    if model["state"] == "Pronto":  # diagonal stripes: something is about to happen
        for offset in range(-height, 22, 6):
            for thickness in range(3):
                for row in range(3, height - 3):
                    column = offset + thickness + row * 22 // height
                    if 3 <= column < 22:
                        target.pixel(LEFT + column, top + height - 1 - row, BLACK)
        word_x += 20
    font("state").draw(target, model["state"], word_x, top + 10, ink)
    label, value, note = model["until"]
    big = font("time") if font("time").width(value) <= 150 else font("title")
    middle = top + height // 2
    block = font("label").height + big.height - 6 + (font("label").height if note else 0)
    y = middle - block // 2
    if label:
        font("label").draw_right(target, label, RIGHT - 16, y, ink)
    y += font("label").height - 4
    big.draw_right(target, value, RIGHT - 16, y, ink)
    if note:
        font("strong").draw_right(target, note, RIGHT - 16, y + big.height - 2, ink)


def booking(target, model):
    """The booking in progress, about to start or next in line; advice when there is none."""
    y = 112
    if not model["title"]:
        font("title").draw(target, "Sin reservas próximas", LEFT, y + 4, BLACK)
        for row, text in enumerate(("Puedes usarla ahora. Para reservarla, agrega la sala", "a tu evento de Google Calendar.")):
            font("label").draw(target, text, LEFT, y + 34 + row * 17, BLACK)
        return
    x = font("strong").draw(target, model["kicker"], LEFT, y, BLACK)
    font("label").draw(target, model["period"], x + 10, y, BLACK)
    y += 19
    limit = RIGHT - LEFT
    rows, face, pitch = font("title").wrap(model["title"], limit), font("title"), 23
    if len(rows) > 2:
        rows, face, pitch = font("title_small").wrap(model["title"], limit), font("title_small"), 18
    if len(rows) > 3:  # last resort: the third line ends in an ellipsis
        rows = rows[:2] + [face.clip(" ".join(rows[2:]), limit)]
    for row in rows:
        face.draw(target, row, LEFT, y, BLACK)
        y += pitch
    y += 4
    font("label").draw(target, "Reservó", LEFT, y + 1, BLACK)
    font("body").draw(target, font("body").clip(model["organizer"], limit - 64), LEFT + 64, y, BLACK)
    y += 17
    font("label").draw(target, "Con", LEFT, y + 1, BLACK)
    lines = 2 if y + 2 * 17 <= 221 else 1  # a second row when the title left room for it
    for row, text in enumerate(guests_rows(model["guests"], limit - 64, lines)):
        font("body").draw(target, text, LEFT + 64, y + row * 17, BLACK)


def agenda(target, model):
    """The next three bookings: when, what, who."""
    target.hline(LEFT, 223, RIGHT - LEFT, BLACK)
    if not model["agenda"]:
        font("label").draw(target, "Sin más reservas en los próximos 30 días", LEFT, 243, BLACK)
        return
    for row, (when, title, organizer) in enumerate(model["agenda"]):
        y = 227 + row * 16
        font("strong").draw(target, when, LEFT, y, BLACK)
        organizer = font("label").clip(organizer, 100)
        font("label").draw_right(target, organizer, RIGHT, y, BLACK)
        room = RIGHT - font("label").width(organizer) - 12 - (LEFT + 128)
        font("label").draw(target, font("label").clip(title, room), LEFT + 128, y, BLACK)


def week(target, model):
    """Seven days from today; a mark under each day shows when it is booked."""
    target.hline(LEFT, 277, RIGHT - LEFT, BLACK)
    cell = 26
    for index, (letter, number, blocks) in enumerate(model["week"]):
        x = LEFT + index * (cell + 4)
        text = "{}{}".format(letter, number)
        if index == 0:  # today
            target.fill_rect(x, 281, cell, 12, BLACK)
        font("tiny").draw(target, text, x + (cell - font("tiny").width(text)) // 2, 281, WHITE if index == 0 else BLACK)
        for start, end in blocks:
            target.fill_rect(x + int(start * cell), 295, max(2, int(end * cell) - int(start * cell)), 3, BLACK)
    font("tiny").draw_right(target, model["notice"], RIGHT, 283, BLACK)


def draw(target, model):
    """Paint the whole sign on a 400 x 300 one-bit frame buffer."""
    target.fill(WHITE)
    logo(target, LEFT, 8, BLACK)
    date_x = font("label").draw_right(target, model["date"], RIGHT, 10, BLACK) - font("label").width(model["date"])
    font("strong").draw_right(target, model["room"], date_x - 10, 10, BLACK)
    slab(target, model)
    booking(target, model)
    agenda(target, model)
    week(target, model)
