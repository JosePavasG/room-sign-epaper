"""Time helpers that behave the same on MicroPython and on a PC.

All timestamps in the project are Unix seconds (UTC). The ESP32 port of
MicroPython counts from 2000-01-01 instead of 1970-01-01, so the difference is
handled here and nowhere else.
"""

import time

from config import UTC_OFFSET_HOURS

EPOCH_OFFSET = 946684800 if time.gmtime(0)[0] == 2000 else 0
UTC_OFFSET_S = UTC_OFFSET_HOURS * 3600
DAY_S = 86400

DAYS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
MONTHS = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def now():
    """Current time as Unix seconds."""
    return time.time() + EPOCH_OFFSET


def local(stamp):
    """Local calendar fields of a Unix timestamp: (year, month, day, hour, minute, second, weekday, yearday)."""
    return time.gmtime(int(stamp) - EPOCH_OFFSET + UTC_OFFSET_S)


def midnight(stamp):
    """Unix timestamp of the local midnight that starts the day of `stamp`."""
    stamp = int(stamp)
    return stamp - (stamp + UTC_OFFSET_S) % DAY_S


def hhmm(stamp, suffix=True):
    """Time of day on a 12-hour clock: "3:15 pm", or "3:15" without the suffix."""
    fields = local(stamp)
    text = "{}:{:02d}".format(fields[3] % 12 or 12, fields[4])
    return text + (" pm" if fields[3] >= 12 else " am") if suffix else text


def span(start, end):
    """Two times of the same day; am or pm is said once when both share it: "10:15 – 10:55 am"."""
    same_half = (local(start)[3] >= 12) == (local(end)[3] >= 12)
    return "{} – {}".format(hhmm(start, not same_half), hhmm(end))


def day_label(stamp, with_month=True):
    """Short date such as "mar 15 dic" (or "mar 15")."""
    fields = local(stamp)
    text = "{} {}".format(DAYS[fields[6]], fields[2])
    if with_month:
        text += " " + MONTHS[fields[1] - 1]
    return text
