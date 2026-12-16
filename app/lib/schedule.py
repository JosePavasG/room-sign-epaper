"""Turns the list of bookings into what the sign has to say. No hardware, no drawing.

An event is a dict: {"title", "start", "end", "organizer", "guests"} with start and
end in Unix seconds; whole-day bookings run from local midnight to local midnight.
"""

from clock import DAY_S, day_label, hhmm, local, midnight, span

BUSY, SOON, FREE = "Ocupada", "Pronto", "Libre"

# MicroPython has no str.title(), and its upper() and lower() only know ASCII letters.
_ACCENTS_LOWER = "áéíóúüñ"
_ACCENTS_UPPER = "ÁÉÍÓÚÜÑ"


def _swap(letter, source, target):
    place = source.find(letter) if letter else -1
    return target[place] if place >= 0 else letter


def title_case(text):
    """Capital letter at the start of every word, the rest in lower case."""
    words = []
    for word in text.split(" "):
        first = _swap(word[:1].upper(), _ACCENTS_LOWER, _ACCENTS_UPPER)
        rest = "".join(_swap(letter, _ACCENTS_UPPER, _ACCENTS_LOWER) for letter in word[1:].lower())
        words.append(first + rest)
    return " ".join(words)


def tidy(events):
    """Sort bookings and give lower-case names (built from e-mail addresses) capital letters."""
    cleaned = []
    for event in events:
        guests = [title_case(name) if name.islower() else name for name in event.get("guests", [])]
        organizer = event.get("organizer", "")
        cleaned.append({
            "title": event.get("title") or "Reservada",
            "start": int(event["start"]),
            "end": int(event["end"]),
            "organizer": title_case(organizer) if organizer.islower() else organizer,
            "guests": guests,
        })
    cleaned.sort(key=lambda event: event["start"])
    return cleaned


def whole_days(event):
    """True for bookings that start and end at local midnight."""
    return event["start"] == midnight(event["start"]) and event["end"] == midnight(event["end"])


def moment(stamp, now, is_end=False):
    """A time for today, a day and a time for any other day."""
    if is_end and stamp == midnight(stamp):
        stamp -= 1  # a booking that ends at midnight belongs to the day before
        return day_label(stamp) if midnight(stamp) != midnight(now) else "medianoche"
    if midnight(stamp) == midnight(now):
        return hhmm(stamp)
    if stamp == midnight(stamp):
        return day_label(stamp)
    return "{} {}".format(day_label(stamp), hhmm(stamp))


def period(event, now):
    """Start and end of a booking without repeating the day when both fall on the same one."""
    if whole_days(event):
        first, last = day_label(event["start"]), day_label(event["end"] - 1)
        return first if first == last else "{} – {}".format(first, last)
    if midnight(event["start"]) == midnight(event["end"] - 1):
        day = "" if midnight(event["start"]) == midnight(now) else day_label(event["start"]) + " "
        return day + span(event["start"], event["end"])
    return "{} – {}".format(moment(event["start"], now), moment(event["end"], now, True))


def agenda_when(event, now):
    """Compact (day, time) for the list of later bookings; the time is empty for whole days."""
    if whole_days(event):
        first, last = day_label(event["start"], False), day_label(event["end"] - 1, False)
        return (first if first == last else "{} – {}".format(first, last)), ""
    if midnight(event["start"]) == midnight(now):
        return "hoy", hhmm(event["start"])
    other_month = local(event["start"])[1] != local(now)[1]  # "mar 5" alone would read as this month
    return day_label(event["start"], other_month), hhmm(event["start"])


def describe(events, now, warn_s, room, online=True):
    """Everything the dashboard shows at `now`, as plain strings and numbers."""
    events = [event for event in tidy(events) if event["end"] > now]
    current = None
    coming = None
    for event in events:
        if event["start"] <= now and current is None:
            current = event
        elif event["start"] > now and coming is None:
            coming = event
    if current:
        # Bookings that overlap the one in progress keep the room busy until the last of them ends.
        state, shown = BUSY, current
        end, together = current["end"], 1
        for event in events:
            if event is not current and event["start"] < end:
                end = max(end, event["end"])
                together += event["start"] <= now
        if midnight(end) != midnight(now) and end != midnight(end):  # day and time do not fit on one line
            until = ("hasta", day_label(end), hhmm(end))
        else:
            until = ("hasta", moment(end, now, True), "{} reservas a la vez".format(together) if together > 1 else "")
    elif coming and coming["start"] - now <= warn_s:
        state, shown = SOON, coming
        until = ("inicia", hhmm(coming["start"]), "")
    elif coming:
        state, shown = FREE, None
        same_day = midnight(coming["start"]) == midnight(now)
        clock_text = "todo el día" if coming["start"] == midnight(coming["start"]) else hhmm(coming["start"])
        note = "" if same_day or clock_text == "todo el día" else clock_text
        until = ("hasta", clock_text if same_day else day_label(coming["start"]), note)
    else:
        state, shown = FREE, None
        until = ("", "sin reservas", "")
    featured = shown or coming  # a free room still has something to show: its next booking
    return {
        "room": room,
        "date": day_label(now),
        "state": state,
        "until": until,
        "kicker": "" if featured is None else "En curso" if current else "A continuación" if shown else "Próxima reserva",
        "period": period(featured, now) if featured else "",
        "title": featured["title"] if featured else "",
        "organizer": featured["organizer"] if featured else "",
        "guests": featured["guests"] if featured else [],
        "online": online,
    }


def listing(events, now, limit):
    """Every booking that has not ended, as ((day, time), full when, title, organizer, guests) rows,
    and how many did not fit."""
    rows = []
    events = [event for event in tidy(events) if event["end"] > now]
    for event in events[:limit]:
        if event["start"] <= now:
            full = "ahora – " + moment(event["end"], now, True)
            short = ("ahora", "– " + hhmm(event["end"])) if midnight(event["end"]) == midnight(now) else (full, "")
        else:
            short, full = agenda_when(event, now), period(event, now)
        rows.append((short, full, event["title"], event["organizer"], event["guests"]))
    return rows, max(0, len(events) - limit)


def signature(model):
    """Text that changes exactly when the picture on the panel has to change."""
    return repr(sorted(model.items()))


def next_change(events, now, warn_s):
    """Unix time of the next moment the picture changes by itself: a warning, a start, an end or midnight."""
    moments = [midnight(now) + DAY_S]
    for event in events:
        for stamp in (int(event["start"]) - warn_s, int(event["start"]), int(event["end"])):
            if stamp > now:
                moments.append(stamp)
    return min(moments)
