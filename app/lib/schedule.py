"""Turns the list of bookings into what the sign has to say. No hardware, no drawing.

An event is a dict: {"title", "start", "end", "organizer", "guests"} with start and
end in Unix seconds; whole-day bookings run from local midnight to local midnight.
"""

from clock import DAY_S, day_label, hhmm, midnight, span

BUSY, SOON, FREE, CLASH = "Ocupada", "Pronto", "Libre", "Cruce"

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


def day_and_hours(event):
    """When a booking is, always as (day, hours): ("mar 22", "11:00 am – 12:00 pm"). One that lasts
    several days is said with its first and last day alone: ("vie 18 – dom 20", "")."""
    first, last = day_label(event["start"], False), day_label(event["end"] - 1, False)
    if midnight(event["start"]) != midnight(event["end"] - 1):
        return "{} – {}".format(first, last), ""
    return first, "todo el día" if whole_days(event) else span(event["start"], event["end"])


def period(event):
    """day_and_hours() on one line: "mar 22 · 11:00 am – 12:00 pm"."""
    day, hours = day_and_hours(event)
    return day + " · " + hours if hours else day


def until_end(stamp, now):
    """(value, note) of the moment the room is free again: a time today, or a day with the time under it."""
    if midnight(stamp - 1) == midnight(now):
        return "medianoche" if stamp == midnight(stamp) else hhmm(stamp), ""
    if stamp == midnight(stamp):
        return day_label(stamp - 1, False), ""  # ends at midnight: the last day is the one before
    return day_label(stamp, False), hhmm(stamp)


def clashing(events, now, warn_s):
    """The bookings in progress or about to start that want the room at the same time as another of them."""
    near = [event for event in events if event["start"] - warn_s <= now < event["end"]]
    return [event for event in near
            if any(other is not event and other["start"] < event["end"] and event["start"] < other["end"] for other in near)]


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
    clash = clashing(events, now, warn_s)
    if current:
        # Bookings that overlap the one in progress keep the room busy until the last of them ends.
        state, shown = BUSY, current
        end = current["end"]
        for event in events:
            if event is not current and event["start"] < end:
                end = max(end, event["end"])
        until = ("hasta",) + until_end(end, now)
        if not any(event is current for event in clash):
            clash = []  # the clash is between later ones: it is told when their turn comes
    elif coming and coming["start"] - now <= warn_s:
        state, shown = SOON, coming
        until = ("inicia", hhmm(coming["start"]), "")
    elif coming:
        state, shown = FREE, None
        same_day = midnight(coming["start"]) == midnight(now)
        clock_text = "todo el día" if coming["start"] == midnight(coming["start"]) else hhmm(coming["start"])
        note = "" if same_day or clock_text == "todo el día" else clock_text
        until = ("hasta", clock_text if same_day else day_label(coming["start"], False), note)
    else:
        state, shown = FREE, None
        until = ("", "sin reservas", "")
    if clash:
        state = CLASH
        if current:
            until = ("ocupada hasta",) + until[1:]
    featured = shown or coming  # a free room still has something to show: its next booking
    return {
        "room": room,
        "date": day_label(now),
        "state": state,
        "until": until,
        "kicker": "" if featured is None else "En curso" if current else "Próxima",
        "period": period(featured) if featured else "",
        "title": featured["title"] if featured else "",
        "organizer": featured["organizer"] if featured else "",
        "guests": featured["guests"] if featured else [],
        "clash": [listed(event) for event in clash],
        "online": online,
    }


def listed(event):
    """A booking as a row of a list: ((day, start time), when in full, title, organizer, guests)."""
    day, hours = day_and_hours(event)
    return (day, hhmm(event["start"]) if hours and not whole_days(event) else ""), period(event), event["title"], event["organizer"], event["guests"]


def listing(events, now, limit):
    """The rows of every booking that has not ended, and how many did not fit."""
    events = [event for event in tidy(events) if event["end"] > now]
    return [listed(event) for event in events[:limit]], max(0, len(events) - limit)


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
