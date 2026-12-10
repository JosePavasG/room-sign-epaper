"""Turns the list of bookings into what the sign has to say. No hardware, no drawing.

An event is a dict: {"title", "start", "end", "organizer", "guests"} with start and
end in Unix seconds; whole-day bookings run from local midnight to local midnight.
"""

from clock import DAY_LETTERS, DAY_S, day_label, hhmm, local, midnight
from config import DAY_END_HOUR, DAY_START_HOUR

BUSY, SOON, FREE = "Ocupada", "Pronto", "Libre"


def tidy(events):
    """Sort bookings and give lower-case names (built from e-mail addresses) capital letters."""
    cleaned = []
    for event in events:
        guests = [name.title() if name.islower() else name for name in event.get("guests", [])]
        organizer = event.get("organizer", "")
        cleaned.append({
            "title": event.get("title") or "Reservada",
            "start": int(event["start"]),
            "end": int(event["end"]),
            "organizer": organizer.title() if organizer.islower() else organizer,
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
        return day_label(stamp) if midnight(stamp) != midnight(now) else "24:00"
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
    start = moment(event["start"], now)
    if midnight(event["start"]) == midnight(event["end"] - 1):
        return "{} – {}".format(start, hhmm(event["end"]))
    return "{} – {}".format(start, moment(event["end"], now, True))


def agenda_when(event, now):
    """Compact date for the list of later bookings."""
    if whole_days(event):
        first, last = day_label(event["start"], False), day_label(event["end"] - 1, False)
        return first if first == last else "{} – {}".format(first, last)
    if midnight(event["start"]) == midnight(now):
        return "hoy {} – {}".format(hhmm(event["start"]), hhmm(event["end"]))
    other_month = local(event["start"])[1] != local(now)[1]  # "mar 5" alone would read as this month
    return "{} {}".format(day_label(event["start"], other_month), hhmm(event["start"]))


def week(events, now):
    """Seven days from today: (letter, day number, [(from, to) as fractions of the visible day])."""
    span = (DAY_END_HOUR - DAY_START_HOUR) * 3600
    days = []
    for index in range(7):
        day = midnight(now) + index * DAY_S
        opens = day + DAY_START_HOUR * 3600
        blocks = []
        for event in events:
            start = max(0, min(span, event["start"] - opens))
            end = max(0, min(span, event["end"] - opens))
            if end > start:
                blocks.append((start / span, end / span))
        fields = local(day)
        days.append((DAY_LETTERS[fields[6]], fields[2], blocks))
    return days


def describe(events, now, warn_s, room, notice=""):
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
        state, shown = BUSY, current
        until = ("hasta", moment(current["end"], now, True), "")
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
    later = [event for event in events if event is not featured]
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
        "agenda": [(agenda_when(event, now), event["title"], event["organizer"]) for event in later[:3]],
        "more": max(0, len(later) - 3),
        "week": week(events, now),
        "notice": notice,
    }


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
