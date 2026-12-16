"""Meeting-room door sign on ePaper.

One cycle, then deep sleep:

    wake -> Wi-Fi -> clock -> calendar feed -> has the picture changed? -> redraw -> sleep

The panel keeps its picture without power, so the board is asleep almost all the
time. It wakes every POLL_MINUTES to ask for changes, every LOOK_MINUTES to look at its battery, exactly when a booking is
about to start, starts or ends, at midnight, and when a key is pressed. The panel
is only refreshed when what it shows would be different.

The three keys choose what the sign shows, and it stays there until another key is pressed
(names as printed on the board):
    KEY1  the room right now; pressing it also asks the calendar at once
    KEY2  every coming booking
    KEY3  the QR code to book the room, and the state of the sign
"""

import json
import time

import esp32
import machine

import clock
import power
import schedule
from config import BATTERY_DIVIDER, LOOK_MINUTES, POLL_MINUTES, ROOM_LABEL, WARN_MINUTES
from pins import PIN_BATT_ADC_EN, PIN_BATT_VOLTAGE, PIN_KEY_AGENDA, PIN_KEY_INFO, PIN_KEY_REFRESH

CACHE_FILE = "cache.json"   # last good answer of the feed; rewritten only when it changes
MIN_SLEEP_S = 20
RETRY_SECONDS = 60  # wait before trying again while the clock has never been set
CLOCK_VALID_FROM = 1767225600  # 2026-01-01: an earlier clock means it was never set
# ESP32-S3 register RTC_CNTL_EXT_WAKEUP1_STATUS_REG: one bit per GPIO that caused an EXT1 wake.
EXT1_STATUS_REGISTER = 0x600080E4
KEY_NONE, KEY_REFRESH, KEY_AGENDA, KEY_INFO = 0, 1, 2, 3
LIST_ROWS = 9  # bookings the agenda screen has room for (dashboard.LIST_ROWS)
VIEW_ROOM, VIEW_AGENDA, VIEW_INFO = 0, 1, 2  # what the sign shows; KEY1, KEY2 and KEY3 choose it


def load_state():
    """What survives deep sleep in RTC memory: last picture, failed checks in a row, last good check,
    the Wi-Fi network and signal of the last connection, and the screen chosen with the keys."""
    state = {"signature": "", "fails": 0, "synced": 0, "wifi": "", "rssi": 0, "view": VIEW_ROOM}
    try:
        state.update(json.loads(machine.RTC().memory()))
    except ValueError:
        pass
    return state


KEY_PINS = ((PIN_KEY_REFRESH, KEY_REFRESH), (PIN_KEY_AGENDA, KEY_AGENDA), (PIN_KEY_INFO, KEY_INFO))
SETTLE_MS = 700  # after a wake, a new edge of the same key is the finger letting go, not a new press
_awake = {"state": None, "key": KEY_NONE, "hold": False, "pending": KEY_NONE}


def pressed_key(state):
    """Which key started this cycle, or KEY_NONE after a timer wake or a power-up."""
    key = state.pop("key", KEY_NONE)  # pressed while the board was awake: see watch_keys
    if key:
        return key
    reason = machine.wake_reason()
    if reason == machine.EXT0_WAKE:
        return KEY_REFRESH
    if reason == machine.EXT1_WAKE:
        status = machine.mem32[EXT1_STATUS_REGISTER]
        if status & (1 << PIN_KEY_INFO):
            return KEY_INFO
        if status & (1 << PIN_KEY_AGENDA):
            return KEY_AGENDA
        # The register did not say: the key is most likely still held down.
        return KEY_INFO if machine.Pin(PIN_KEY_INFO, machine.Pin.IN, machine.Pin.PULL_UP).value() == 0 else KEY_AGENDA
    return KEY_NONE


def restart_with(key):
    """Start a new cycle at once as if `key` had woken the board. Used for keys pressed while awake."""
    state = _awake["state"]
    state["key"] = key
    machine.RTC().memory(json.dumps(state))
    machine.deepsleep(20)


def on_key(pin):
    """Interrupt of a key pressed while the board is awake."""
    for number, pressed in KEY_PINS:
        if pin is _pins.get(number):
            break
    else:
        return
    if pressed == _awake["key"] and time.ticks_ms() < SETTLE_MS:
        return
    if _awake["hold"]:
        _awake["pending"] = pressed
    else:
        restart_with(pressed)


def watch_keys(state, key):
    """While the board is awake (up to ten seconds when it asks the calendar) the keys cannot wake
    it, so they are watched with interrupts: a press drops what the board is doing and starts over
    with that key. While the panel is refreshed or a file is written the press waits (see hold)."""
    _awake["state"], _awake["key"] = state, key
    for number, _pressed in KEY_PINS:
        _pins[number] = machine.Pin(number, machine.Pin.IN, machine.Pin.PULL_UP)
        _pins[number].irq(on_key, machine.Pin.IRQ_FALLING)


def hold(busy):
    """Between hold(True) and hold(False) a key press is remembered instead of restarting at once."""
    _awake["hold"] = busy
    if not busy and _awake["pending"]:
        _awake["state"]["signature"] = ""  # whatever was being painted is not what the sign will show
        restart_with(_awake["pending"])


_pins = {}


def load_cache():
    try:
        with open(CACHE_FILE) as source:
            return json.load(source)
    except (OSError, ValueError):
        return {"room": ROOM_LABEL, "events": [], "unknown": True}  # the calendar never answered


def battery_mv():
    """Battery voltage in millivolts, or 0 when no cell is connected. The divider is powered only
    while it is being read.

    Without a cell the charger of the board keeps switching on and off, so the voltage jumps by more
    than a volt (measured: 2.9 to 4.6 V within 300 ms). A cell holds it steady, so the spread of the
    readings tells the two cases apart."""
    enable = machine.Pin(PIN_BATT_ADC_EN, machine.Pin.OUT, value=1)
    adc = machine.ADC(machine.Pin(PIN_BATT_VOLTAGE), atten=machine.ADC.ATTN_11DB)
    time.sleep_ms(10)  # Seeed's note: the reading is more precise after a short wait
    readings = []
    for _ in range(power.SAMPLES):
        readings.append(adc.read_uv() / 1000 * BATTERY_DIVIDER)
        time.sleep_ms(2)
    enable.value(0)
    return power.cell_mv(readings)


# ESP32-S3 register USB_OTG DSTS: bits 8-21 count the frames a USB host sends, one every millisecond.
USB_FRAME_REGISTER = 0x60080808
USB_WAIT_MS = 200


def usb_host():
    """True while a computer is connected to the USB socket (a plain charger sends no frames).
    Just after waking the computer may not have greeted the board yet, so a counter still at zero
    is given a moment."""
    deadline = time.ticks_add(time.ticks_ms(), USB_WAIT_MS)
    before = machine.mem32[USB_FRAME_REGISTER] >> 8 & 0x3FFF
    while True:
        time.sleep_ms(3)
        frames = machine.mem32[USB_FRAME_REGISTER] >> 8 & 0x3FFF
        if frames != before:
            return True
        if frames or time.ticks_diff(deadline, time.ticks_ms()) <= 0:
            return False


def battery_level(state, now):
    """What the header shows: (millivolts, level, charging). Level is None without a battery, else
    the charge left in percent, which power.track() keeps honest while the cell charges."""
    millivolts = battery_mv()
    if not millivolts:
        state["battery"] = state["charge"] = None
        return 0, None, False
    state["charge"], charging = power.track(state.get("charge"), now - state.get("charge_at", now), power.percent(millivolts))
    state["charge_at"] = now
    state["battery"] = power.shown_level(state["charge"], state.get("battery"))
    return millivolts, state["battery"], charging or usb_host()


def check_calendar(state):
    """Ask the feed for the bookings. Returns (feed, connected)."""
    import net  # only needed on the cycles that go on line: a key press answers faster without it

    try:
        from sign_secrets import FEED_URL, WIFI_NETWORKS
    except ImportError:
        return load_cache(), False
    feed = load_cache()
    state["wifi"] = ""  # the screen of KEY3 names the network of this check, not of an older one
    try:
        for joined in net.connections(WIFI_NETWORKS):
            state["wifi"], state["rssi"] = joined, net.signal_dbm()
            try:
                fresh = ask(net, FEED_URL)
            except (OSError, ValueError, KeyError) as error:
                print("calendar check failed on", joined, error)  # no internet there: try the next network
                continue
            if fresh != feed:
                hold(True)
                with open(CACHE_FILE, "w") as target:
                    json.dump(fresh, target)
                hold(False)
            state["fails"], state["synced"] = 0, clock.now()
            return fresh, True
    except OSError as error:
        print("calendar check failed:", error)
    finally:
        net.disconnect_wifi()
    state["fails"] += 1
    return feed, False


def ask(net, url):
    """Set the clock and get the bookings over the network the board is on."""
    try:
        net.sync_clock()
    except OSError:
        if clock.now() < CLOCK_VALID_FROM:  # a clock that was set before keeps good time through sleep
            raise
    fresh = net.get_json(url)
    return {"room": fresh["room"], "events": fresh["events"]}


def wifi_fact(state):
    """The network the last check used, and whether the calendar answered through it."""
    if not state["wifi"]:
        return "sin conexión"
    return state["wifi"] + (", sin datos" if state["fails"] else "")


def show(paint):
    """Full refresh of the panel, then put the panel to sleep. `paint(dashboard, panel)` draws the picture."""
    import gc

    import dashboard  # loaded only on the cycles that paint
    from ssd1683 import EPD42

    gc.collect()  # the frame buffer needs 15 kB in one piece
    hold(True)
    panel = EPD42()
    paint(dashboard, panel)
    panel.show_full()
    panel.sleep()
    hold(False)


def start_over(state, flag):
    """End this cycle and begin another at once with `flag` set. Asking the calendar and painting
    do not fit in memory together, so each one gets a cycle of its own."""
    state[flag] = 1
    machine.RTC().memory(json.dumps(state))
    machine.deepsleep(20)


def sleep_for(seconds):
    """Deep sleep until the time is up or a key is pressed."""
    for pin in _pins.values():
        pin.irq(None)
    pull_up = machine.Pin.PULL_UP
    esp32.wake_on_ext0(machine.Pin(PIN_KEY_REFRESH, machine.Pin.IN, pull_up), esp32.WAKEUP_ALL_LOW)
    # On the ESP32-S3 "all low" means any of the listed pins going low.
    others = (machine.Pin(PIN_KEY_AGENDA, machine.Pin.IN, pull_up), machine.Pin(PIN_KEY_INFO, machine.Pin.IN, pull_up))
    esp32.wake_on_ext1(others, esp32.WAKEUP_ALL_LOW)
    machine.deepsleep(int(max(MIN_SLEEP_S, seconds)) * 1000)


def picture(view, state, feed, now, online):
    """What the chosen screen shows: (signature that changes when the picture has to, function that
    paints it, given the dashboard module and the panel)."""
    room, date = schedule.title_case(feed["room"]), clock.day_label(now)
    millivolts, level, charging = battery_level(state, now)
    level = (level, charging)  # what dashboard.header draws
    if view != VIEW_INFO and (now < CLOCK_VALID_FROM or feed.get("unknown")):
        date = date if now >= CLOCK_VALID_FROM else ""  # a clock that was never set gives a false date
        return repr((view, "unknown", room, date, level)), lambda dashboard, panel: dashboard.draw_unknown(panel, room, date, level)
    if view == VIEW_AGENDA:
        rows, more = schedule.listing(feed["events"], now, LIST_ROWS)
        return repr((view, room, date, online, rows, more, level)), lambda dashboard, panel: dashboard.draw_agenda(panel, room, date, online, rows, more, level)
    if view == VIEW_INFO:
        advice = ("Escanea el código: se abre Google Calendar con la sala ya agregada.",
                  "Usa tu cuenta de Sento, pon el nombre y los invitados, y guarda.")
        # One decimal of the battery, so the screen is not redrawn for every small change.
        facts = (("Wi-Fi", wifi_fact(state)), ("Batería", "{:.1f} V{}".format(millivolts / 1000, ", cargando" if charging else "") if millivolts else "sin batería"))
        return repr((view, room, date, online, facts, level)), lambda dashboard, panel: dashboard.draw_info(panel, room, date, online, advice, facts, level)
    model = schedule.describe(feed["events"], now, WARN_MINUTES * 60, room, online)
    model["battery"] = level
    return repr(view) + schedule.signature(model), lambda dashboard, panel: dashboard.draw(panel, model)


def main():
    """One cycle. The file main.py of the board only calls this, so that this module can be precompiled."""
    state = load_state()
    asked = state.pop("check", None)        # flags left by the cycle before this one: see start_over
    repaint = state.pop("paint", None)
    key = pressed_key(state)
    watch_keys(state, key)
    if key:
        state["view"] = key - 1
    now = clock.now()
    if (key or repaint) and now >= CLOCK_VALID_FROM:
        # A painting cycle: a key answers at once with what the sign already knows.
        feed, connected = load_cache(), state["fails"] == 0
        state["signature"], paint = picture(state["view"], state, feed, now, connected)
        show(paint)
        if key == KEY_REFRESH:
            start_over(state, "check")  # KEY1 also asks the calendar
    elif CLOCK_VALID_FROM <= now < state.get("due", 0) and not asked:
        # A look between two calendar checks, without Wi-Fi: the battery was plugged or unplugged,
        # a booking started or ended, or the day changed.
        feed, connected = load_cache(), state["fails"] == 0
        signature, paint = picture(state["view"], state, feed, now, connected)
        if signature != state["signature"]:
            show(paint)
            state["signature"] = signature
    else:
        # An asking cycle: if what it learns changes the picture, a painting cycle follows.
        feed, connected = check_calendar(state)
        now = clock.now()
        state["due"] = now + POLL_MINUTES * 60
        signature, paint = picture(state["view"], state, feed, now, connected)
        if key or signature != state["signature"]:
            if now >= CLOCK_VALID_FROM:
                start_over(state, "paint")
            show(paint)  # without the time there is no painting cycle: say so on the panel now
            state["signature"] = signature
    machine.RTC().memory(json.dumps(state))
    if now < CLOCK_VALID_FROM:  # without the time nothing on the sign can be trusted: try again soon
        sleep_for(RETRY_SECONDS)
    sleep_for(min(LOOK_MINUTES * 60, state.get("due", now) - now,
                  schedule.next_change(feed["events"], now, WARN_MINUTES * 60) - now + 2))
