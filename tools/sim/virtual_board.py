"""Virtual EE04 board: stands in for the MicroPython modules the sign uses, on a PC.

The program in app/ runs unchanged. The panel decodes the SPI traffic as an SSD1683 would, so
wrong commands, sizes or pin levels show up here as they would on the board. Deep sleep ends the
program, and a timer or a key starts it again from main.py with only the RTC memory kept.
"""

from __future__ import annotations

import runpy
import sys
import threading
import time
import types
from collections.abc import Callable
from pathlib import Path

from PIL import Image

import pins

SIZE = (400, 300)
PAPER = (222, 222, 214)  # ePaper white is a light grey
INK = (28, 28, 28)
REFRESH_MODES = (0xF7, 0xC7, 0xDC)  # full, fast and partial; 0xB1 only loads the temperature
EXT1_STATUS_REGISTER = 0x600080E4
USB_FRAME_REGISTER = 0x60080808
PWRON_RESET, EXT0_WAKE, EXT1_WAKE, TIMER_WAKE = 0, 2, 3, 4
KEY_PINS = {1: pins.PIN_KEY_REFRESH, 2: pins.PIN_KEY_AGENDA, 3: pins.PIN_KEY_INFO}


class DeepSleep(BaseException):
    """Raised by machine.deepsleep(); the board starts again when the time is up."""

    def __init__(self, milliseconds: int) -> None:
        super().__init__(milliseconds)
        self.seconds = milliseconds / 1000


class PowerCycle(BaseException):
    """Raised inside the program when the reset button is pressed."""


class VirtualPanel:
    """State of the SSD1683. on_refresh receives every finished picture."""

    def __init__(self, on_refresh: Callable[[Image.Image], None], refresh_s: float) -> None:
        self.on_refresh, self.refresh_s = on_refresh, refresh_s
        self.levels: dict[int, int] = {}
        self.ram = bytearray(b"\xff" * (SIZE[0] // 8 * SIZE[1]))
        self.asleep = False
        self._busy_until = 0.0
        self._clear()

    def _clear(self) -> None:
        self._command, self._data = 0, bytearray()
        self._mode = 0
        self._window = [0, SIZE[0] // 8 - 1, 0, SIZE[1] - 1]
        self._x = self._y = 0

    def busy(self) -> int:
        return int(time.monotonic() < self._busy_until)

    def set_pin(self, number: int, value: int) -> None:
        """Change a pin; a low level on RST resets the controller."""
        self.levels[number] = value
        if number == pins.PIN_EPD_RST and not value:
            self.asleep = False
            self._clear()

    def write(self, data: bytes) -> None:
        """Receive SPI bytes as a command or as data, depending on DC."""
        if self.levels[pins.PIN_EPD_CS]:
            raise RuntimeError("SPI write while CS is high")
        if self.asleep:
            return  # the real controller ignores everything until a reset
        if self.busy():
            raise RuntimeError("SPI write while the panel is busy")
        for value in data:
            if self.levels[pins.PIN_EPD_DC]:
                self._receive_data(value)
            else:
                self._receive_command(value)

    def _receive_command(self, command: int) -> None:
        self._command, self._data = command, bytearray()
        if command == 0x12:
            self._clear()
        elif command == 0x20 and self._mode in REFRESH_MODES:
            self._busy_until = time.monotonic() + self.refresh_s
            self.on_refresh(self.picture())

    def _receive_data(self, value: int) -> None:
        if self._command in (0x24, 0x26):
            self._store(value)
            return
        self._data.append(value)
        data, size = self._data, len(self._data)
        if self._command == 0x10 and value:
            self.asleep = True
        elif self._command == 0x11 and value != 0x03:
            raise RuntimeError("only the X and Y increment entry mode is simulated")
        elif self._command == 0x22:
            self._mode = value
        elif self._command == 0x44 and size == 2:
            self._window[:2] = data
        elif self._command == 0x45 and size == 4:
            self._window[2:] = data[0] | data[1] << 8, data[2] | data[3] << 8
        elif self._command == 0x4E:
            self._x = value
        elif self._command == 0x4F and size == 2:
            self._y = data[0] | data[1] << 8

    def _store(self, value: int) -> None:
        """One byte into the RAM window; the address moves on by itself."""
        if self._command == 0x24:
            self.ram[self._y * (SIZE[0] // 8) + self._x] = value
        left, right, top, bottom = self._window
        self._x += 1
        if self._x > right:
            self._x = left
            self._y = top if self._y >= bottom else self._y + 1

    def picture(self) -> Image.Image:
        """What the panel shows: a 1 bit is white."""
        white = Image.frombytes("1", SIZE, bytes(self.ram))
        picture = Image.new("RGB", SIZE, INK)
        picture.paste(PAPER, mask=white)
        return picture


class VirtualBoard:
    """Runs app/main.py over and over, as the board does. The window talks to it from another thread."""

    def __init__(self, app_dir: Path, on_refresh: Callable[[Image.Image], None], feed: Callable[[], dict] | None = None,
                 start: float | None = None, battery_mv: int = 4050, refresh_s: float = 4.0) -> None:
        self.app_dir, self.feed, self.battery_mv = app_dir, feed, battery_mv
        self.panel = VirtualPanel(on_refresh, refresh_s)
        self.ahead = start - time.time() if start else 0.0  # seconds between the sign's clock and the real one
        self.usb = False  # True while a computer is connected
        self.wakes_at = 0.0
        self.sleeping = False
        self._rtc = b""
        self._reason, self._ext1 = PWRON_RESET, 0
        self._handlers: dict[int, Callable] = {}
        self._events: list[str | int] = []
        self._changed = threading.Condition()
        self._booted = time.monotonic()
        self._program = {path.stem for path in (app_dir / "lib").glob("*.py")}
        self._install()

    # --- what the person in front of the sign does (called from the window) ---

    def now(self) -> float:
        return time.time() + self.ahead

    def press(self, key: int) -> None:
        """Press KEY1, KEY2 or KEY3."""
        self._send(key)

    def reset(self) -> None:
        self._send("reset")

    def skip(self) -> None:
        """Move the sign's clock to its next wake."""
        self._send("skip")

    def _send(self, event: str | int) -> None:
        with self._changed:
            self._events.append(event)
            self._changed.notify()

    # --- the program ---

    def cycle(self) -> None:
        """One wake of the board, from main.py to deep sleep."""
        for name in self._program:
            sys.modules.pop(name, None)  # the RAM does not survive deep sleep
        self._handlers.clear()
        self._booted = time.monotonic()
        import clock
        import net

        clock.now = lambda: int(self.now())
        net.connections = lambda _networks: iter(("PC",))  # the sign goes on line through the computer
        if self.feed:
            net.get_json = lambda _url: self.feed()
        try:
            runpy.run_path(str(self.app_dir / "main.py"))
            raise RuntimeError("main.py ended without going to sleep")
        except DeepSleep as sleep:
            self.wakes_at = self.now() + sleep.seconds
        except PowerCycle:
            self._power_up()

    def run(self) -> None:
        """Wake, sleep, wake... for ever."""
        while True:
            self.cycle()
            self.wait_for_wake()

    def _power_up(self) -> None:
        self._rtc, self._reason, self._ext1, self.wakes_at = b"", PWRON_RESET, 0, 0.0

    def wait_for_wake(self) -> None:
        """Wait for the timer, a key or the reset button."""
        self.sleeping = self.wakes_at - self.now() > 1
        with self._changed:
            while self.wakes_at and not self._events and self.now() < self.wakes_at:
                self._changed.wait(min(1.0, max(0.0, self.wakes_at - self.now())))
            event = self._events.pop(0) if self._events and self.wakes_at else None
        self.sleeping = False
        if event == "reset":
            self._power_up()
        elif event in KEY_PINS:
            self._reason, self._ext1 = (EXT0_WAKE, 0) if event == 1 else (EXT1_WAKE, 1 << KEY_PINS[event])
        elif self.wakes_at:
            if event == "skip":
                self.ahead += max(0.0, self.wakes_at - self.now())
            self._reason, self._ext1 = TIMER_WAKE, 0

    def _interrupts(self) -> None:
        """Deliver what was pressed while the program is running."""
        with self._changed:
            events, self._events = self._events, []
        for event in events:
            if event == "reset":
                raise PowerCycle
            handler = self._handlers.get(KEY_PINS.get(event, -1))
            if handler:
                handler()

    # --- the MicroPython modules ---

    def _install(self) -> None:
        board, panel, real_sleep = self, self.panel, time.sleep

        class Pin:
            OUT, IN, PULL_UP, IRQ_FALLING = 0, 1, 2, 4

            def __init__(self, number: int, mode: int = IN, _pull: int = 0, value: int | None = None) -> None:
                self.number = number
                if mode == self.OUT and value is not None:
                    panel.set_pin(number, value)

            def value(self, value: int | None = None) -> int | None:
                if value is not None:
                    return panel.set_pin(self.number, value)
                board._interrupts()
                return panel.busy() if self.number == pins.PIN_EPD_BUSY else 1  # keys rest high

            __call__ = value

            def irq(self, handler: Callable | None, _trigger: int = 0) -> None:
                board._handlers.pop(self.number, None)
                if handler:
                    board._handlers[self.number] = lambda: handler(self)

        class SPI:
            MSB = 0

            def __init__(self, *_args: object, **_settings: object) -> None:
                self.write = panel.write

        class ADC:
            ATTN_11DB = 3

            def __init__(self, *_args: object, **_settings: object) -> None:
                pass

            def read_uv(self) -> int:
                return board.battery_mv * 500  # half of the cell, in microvolts

        class RTC:
            def memory(self, data: str | None = None) -> bytes | None:
                if data is None:
                    return board._rtc
                board._rtc = data.encode()
                return None

        class Registers:
            def __getitem__(self, address: int) -> int:
                if address == USB_FRAME_REGISTER and board.usb:
                    return time.ticks_ms() << 8  # the computer sends a frame every millisecond
                return board._ext1 if address == EXT1_STATUS_REGISTER else 0

        class WLAN:
            def __init__(self, _interface: int) -> None:
                pass

            def active(self, _on: bool) -> None:
                pass

            def status(self, _what: str) -> int:
                return -50

        def deepsleep(milliseconds: int = 0) -> None:
            raise DeepSleep(milliseconds)

        def sleep(seconds: float) -> None:
            real_sleep(seconds)
            board._interrupts()

        sys.modules["machine"] = types.SimpleNamespace(
            Pin=Pin, SPI=SPI, ADC=ADC, RTC=RTC, mem32=Registers(), deepsleep=deepsleep, wake_reason=lambda: board._reason,
            PWRON_RESET=PWRON_RESET, EXT0_WAKE=EXT0_WAKE, EXT1_WAKE=EXT1_WAKE, TIMER_WAKE=TIMER_WAKE)
        sys.modules["micropython"] = types.SimpleNamespace(const=lambda value: value)
        sys.modules["esp32"] = types.SimpleNamespace(
            WAKEUP_ALL_LOW=0, wake_on_ext0=lambda *_args: None, wake_on_ext1=lambda *_args: None)
        sys.modules["network"] = types.SimpleNamespace(WLAN=WLAN, STA_IF=0)
        sys.modules["ntptime"] = types.SimpleNamespace(host="", settime=lambda: None)  # the PC is on time already
        time.sleep_ms = lambda milliseconds: sleep(milliseconds / 1000)
        time.ticks_ms = lambda: int((time.monotonic() - board._booted) * 1000)
        time.ticks_add = lambda ticks, delta: ticks + delta
        time.ticks_diff = lambda end, start: end - start
