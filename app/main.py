"""Meeting-room door sign on ePaper.

One cycle, then deep sleep:

    wake -> Wi-Fi -> clock -> calendar feed -> has the picture changed? -> redraw -> sleep

The panel keeps its picture without power, so the board is asleep almost all the
time. It wakes every POLL_MINUTES to ask for changes, exactly when a booking is
about to start, starts or ends, at midnight, and when KEY0 is pressed. The panel
is only refreshed when what it shows would be different.
"""

import json

import esp32
import machine

import clock
import dashboard
import net
import schedule
from config import (BATTERY_DIVIDER, BATTERY_LOW_MV, POLL_MINUTES, ROOM_LABEL, STALE_AFTER_FAILS, WARN_MINUTES)
from pins import PIN_BATT_ADC_EN, PIN_BATT_VOLTAGE, PIN_BTN_REFRESH

CACHE_FILE = "cache.json"   # last good answer of the feed; rewritten only when it changes
MIN_SLEEP_S = 20
CLOCK_VALID_FROM = 1767225600  # 2026-01-01: an earlier clock means it was never set


def load_state():
    """What survives deep sleep in RTC memory: last picture, failed checks in a row, last good check."""
    try:
        return json.loads(machine.RTC().memory())
    except ValueError:
        return {"signature": "", "fails": 0, "synced": 0}


def load_cache():
    try:
        with open(CACHE_FILE) as source:
            return json.load(source)
    except (OSError, ValueError):
        return {"room": ROOM_LABEL, "events": []}


def battery_mv():
    """Battery voltage in millivolts. The divider is powered only while it is being read."""
    enable = machine.Pin(PIN_BATT_ADC_EN, machine.Pin.OUT, value=1)
    adc = machine.ADC(machine.Pin(PIN_BATT_VOLTAGE), atten=machine.ADC.ATTN_11DB)
    millivolts = sum(adc.read_uv() for _ in range(8)) / 8 / 1000 * BATTERY_DIVIDER
    enable.value(0)
    return int(millivolts)


def check_calendar(state):
    """Ask the feed for the bookings. Returns (feed, connected)."""
    try:
        from sign_secrets import FEED_URL, WIFI_NETWORKS
    except ImportError:
        return load_cache(), False
    feed = load_cache()
    try:
        if not net.connect_wifi(WIFI_NETWORKS):
            raise OSError("no Wi-Fi")
        net.sync_clock()
        fresh = net.get_json(FEED_URL)
        fresh = {"room": fresh["room"], "events": fresh["events"]}
        if fresh != feed:
            with open(CACHE_FILE, "w") as target:
                json.dump(fresh, target)
        state["fails"], state["synced"] = 0, clock.now()
        return fresh, True
    except (OSError, ValueError, KeyError) as error:
        print("calendar check failed:", error)
        state["fails"] += 1
        return feed, False
    finally:
        net.disconnect_wifi()


def notice(state):
    """The small status text at the bottom right of the sign."""
    if clock.now() < CLOCK_VALID_FROM:
        return "Sin conexión: hora desconocida"
    if state["fails"] >= STALE_AFTER_FAILS:
        return "Sin conexión desde " + (clock.hhmm(state["synced"]) if state["synced"] else "el inicio")
    if battery_mv() < BATTERY_LOW_MV:
        return "Batería baja"
    return "Se revisa cada {} min".format(POLL_MINUTES)


def show(model):
    """Full refresh of the panel (about 4 s), then put the panel to sleep."""
    from ssd1683 import EPD42

    panel = EPD42()
    dashboard.draw(panel, model)
    panel.show_full()
    panel.sleep()


def main():
    state = load_state()
    pressed = machine.wake_reason() == machine.EXT0_WAKE
    feed, _connected = check_calendar(state)
    now = clock.now()
    warn_s = WARN_MINUTES * 60
    model = schedule.describe(feed["events"], now, warn_s, feed["room"].title(), notice(state))
    signature = schedule.signature(model)
    if pressed or signature != state["signature"]:
        show(model)
        state["signature"] = signature
    machine.RTC().memory(json.dumps(state))
    wait_s = min(POLL_MINUTES * 60, schedule.next_change(feed["events"], now, warn_s) - now + 2)
    esp32.wake_on_ext0(machine.Pin(PIN_BTN_REFRESH, machine.Pin.IN, machine.Pin.PULL_UP), esp32.WAKEUP_ALL_LOW)
    machine.deepsleep(int(max(MIN_SLEEP_S, wait_s)) * 1000)


main()
