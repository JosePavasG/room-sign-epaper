"""
SSD1683 ePaper display driver for MicroPython.

Supports: 4.2" Monochrome ePaper (400x300 pixels)
Interface: 4-wire SPI
Reference: SSD1683 datasheet (Solomon Systech)

Based on CrowPanel MicroPython library (MIT License)
and adapted for XIAO ESP32-S3 Plus (EE02 board).
"""

from micropython import const
from machine import SPI, Pin
from time import sleep_ms
import framebuf

from pins import (
    PIN_SPI_CLK,
    PIN_SPI_MOSI,
    PIN_EPD_CS,
    PIN_EPD_DC,
    PIN_EPD_BUSY,
    PIN_EPD_RST,
    SPI_BAUDRATE,
    SPI_BUS_ID,
)

# ── Display Constants ────────────────────────────────────────────────
EPD_WIDTH = const(400)
EPD_HEIGHT = const(300)
EPD_WIDTH_BYTES = const(50)  # 400 / 8

# ── Colors ───────────────────────────────────────────────────────────
BLACK = const(0)
WHITE = const(1)

# ── SSD1683 Command Registers ───────────────────────────────────────
_CMD_DRIVER_CONTROL = const(0x01)
_CMD_DEEP_SLEEP = const(0x10)
_CMD_DATA_MODE = const(0x11)
_CMD_SW_RESET = const(0x12)
_CMD_TEMP_CONTROL = const(0x18)
_CMD_MASTER_ACTIVATE = const(0x20)
_CMD_DISP_CTRL2 = const(0x22)
_CMD_WRITE_RAM = const(0x24)
_CMD_WRITE_ALTRAM = const(0x26)
_CMD_WRITE_BORDER = const(0x3C)
_CMD_RAM_X_POS = const(0x44)
_CMD_RAM_Y_POS = const(0x45)
_CMD_RAM_X_COUNT = const(0x4E)
_CMD_RAM_Y_COUNT = const(0x4F)

# ── Update Modes ─────────────────────────────────────────────────────
UPDATE_FULL = const(0xF7)
UPDATE_FAST = const(0xC7)
UPDATE_PARTIAL = const(0xDC)


class EPD42(framebuf.FrameBuffer):
    """Driver for 4.2 inch monochrome ePaper display (400x300, SSD1683).

    Inherits from framebuf.FrameBuffer, providing drawing primitives:
      fill, pixel, hline, vline, line, rect, fill_rect, text, blit

    Usage:
        from ssd1683 import EPD42

        epd = EPD42()
        epd.fill(1)              # white background
        epd.text("Hello", 10, 10, 0)
        epd.show()               # full refresh
        epd.sleep()
    """

    def __init__(self):
        self._buf = bytearray(EPD_WIDTH_BYTES * EPD_HEIGHT)
        super().__init__(self._buf, EPD_WIDTH, EPD_HEIGHT, framebuf.MONO_HLSB)

        self._init_spi()
        self._hw_reset()
        self._init_display()
        self._clear_ram()

    # ── SPI Setup ────────────────────────────────────────────────────

    def _init_spi(self):
        """Initialize SPI bus and control pins."""
        self._cs = Pin(PIN_EPD_CS, Pin.OUT, value=1)
        self._dc = Pin(PIN_EPD_DC, Pin.OUT, value=1)
        self._rst = Pin(PIN_EPD_RST, Pin.OUT, value=1)
        self._busy = Pin(PIN_EPD_BUSY, Pin.IN)

        self._spi = SPI(
            SPI_BUS_ID,
            baudrate=SPI_BAUDRATE,
            sck=Pin(PIN_SPI_CLK),
            mosi=Pin(PIN_SPI_MOSI),
            polarity=0,
            phase=0,
            firstbit=SPI.MSB,
        )

    # ── Low-level SPI Communication ─────────────────────────────────

    def _cmd(self, command, data=None):
        """Send a command byte, optionally followed by one data byte."""
        self._cs(0)
        self._dc(0)
        self._spi.write(bytearray([command]))
        self._cs(1)
        if data is not None:
            self._data(data)

    def _data(self, value):
        """Send a single data byte."""
        self._cs(0)
        self._dc(1)
        self._spi.write(bytearray([value]))
        self._cs(1)

    def _data_bulk(self, buf):
        """Send a buffer of data bytes."""
        self._cs(0)
        self._dc(1)
        self._spi.write(buf)
        self._cs(1)

    def _wait_busy(self, timeout_ms=10000):
        """Block until the BUSY pin goes low or timeout is reached."""
        elapsed = 0
        while self._busy.value() == 1:
            sleep_ms(10)
            elapsed += 10
            if elapsed >= timeout_ms:
                print("[EPD42] WARNING: busy timeout ({} ms)".format(timeout_ms))
                return False
        return True

    # ── Hardware Reset ───────────────────────────────────────────────

    def _hw_reset(self):
        """Perform hardware reset via RST pin."""
        self._rst(1)
        sleep_ms(10)
        self._rst(0)
        sleep_ms(10)
        self._rst(1)
        sleep_ms(10)
        self._wait_busy()

    # ── Display Initialization ───────────────────────────────────────

    def _init_display(self):
        """Initialize SSD1683 for 4.2 inch 400x300 monochrome display."""
        # Software reset
        self._cmd(_CMD_SW_RESET)
        self._wait_busy()

        # Driver output control: 300 gates (0x012B = 299)
        self._cmd(_CMD_DRIVER_CONTROL)
        self._data(0x2B)  # MUX[7:0] = 0x2B (low byte of 299)
        self._data(0x01)  # MUX[8] = 0x01
        self._data(0x00)  # Gate scan direction: GD=0, SM=0, TB=0

        # Data entry mode: X increment, Y increment
        self._cmd(_CMD_DATA_MODE, 0x03)

        # RAM X address range: 0 to 49 (50 bytes = 400 pixels)
        self._cmd(_CMD_RAM_X_POS)
        self._data(0x00)  # X start = 0
        self._data(0x31)  # X end = 49

        # RAM Y address range: 0 to 299
        self._cmd(_CMD_RAM_Y_POS)
        self._data(0x00)  # Y start low = 0
        self._data(0x00)  # Y start high = 0
        self._data(0x2B)  # Y end low = 0x2B
        self._data(0x01)  # Y end high = 0x01

        # Border waveform control
        self._cmd(_CMD_WRITE_BORDER, 0x01)

        # Temperature sensor: use internal
        self._cmd(_CMD_TEMP_CONTROL, 0x80)

        # Load temperature value
        self._cmd(_CMD_DISP_CTRL2, 0xB1)
        self._cmd(_CMD_MASTER_ACTIVATE)
        self._wait_busy()

        # Set RAM address counters to origin
        self._set_cursor(0, 0)

    def _set_cursor(self, x, y):
        """Set RAM address counter position.

        Args:
            x: Column in bytes (0-49 for 400px wide display).
            y: Row (0-299).
        """
        self._cmd(_CMD_RAM_X_COUNT, x)
        self._cmd(_CMD_RAM_Y_COUNT)
        self._data(y & 0xFF)
        self._data((y >> 8) & 0xFF)

    # ── RAM Operations ───────────────────────────────────────────────

    def _clear_ram(self):
        """Fill both RAM and alternate RAM for clean startup."""
        size = EPD_WIDTH_BYTES * EPD_HEIGHT
        white = b"\xFF" * size
        black = b"\x00" * size

        # Main RAM -> white
        self._set_cursor(0, 0)
        self._cmd(_CMD_WRITE_RAM)
        self._data_bulk(white)

        # Alternate RAM -> black (for diff-based refresh)
        self._set_cursor(0, 0)
        self._cmd(_CMD_WRITE_ALTRAM)
        self._data_bulk(black)

    # ── Display Update ───────────────────────────────────────────────

    def show(self, mode=UPDATE_FULL):
        """Transfer framebuffer to display and trigger refresh.

        Args:
            mode: Update mode constant.
                UPDATE_FULL (default) - Cleanest image, slowest (~4s).
                UPDATE_FAST           - Faster refresh, some ghosting.
                UPDATE_PARTIAL        - Fastest, only changed pixels.
        """
        self._set_cursor(0, 0)
        self._cmd(_CMD_WRITE_RAM)
        self._data_bulk(self._buf)

        self._cmd(_CMD_DISP_CTRL2, mode)
        self._cmd(_CMD_MASTER_ACTIVATE)
        self._wait_busy()

    def show_full(self):
        """Full refresh (cleanest, ~4 seconds)."""
        self.show(UPDATE_FULL)

    def show_fast(self):
        """Fast refresh (some ghosting)."""
        self.show(UPDATE_FAST)

    def show_partial(self):
        """Partial refresh (fastest, only changed pixels)."""
        self.show(UPDATE_PARTIAL)

    def show_region(self, x, y, w, h, mode=UPDATE_FAST):
        """Refresh only a rectangular region of the display.

        Sets the SSD1683 RAM window to the region, writes only
        those bytes from the framebuffer, then triggers refresh.
        Example: 400x8 region = 400 bytes vs 15,000 full buffer.

        Args:
            x: Left edge in pixels (rounded to byte boundary).
            y: Top edge in pixels.
            w: Width in pixels (rounded to byte boundary).
            h: Height in pixels.
            mode: Update waveform (default UPDATE_FAST).
        """
        # Byte-align X
        x0 = x // 8
        x1 = (x + w - 1) // 8
        bw = x1 - x0 + 1
        y1 = y + h - 1

        # Set RAM window to region
        self._cmd(_CMD_RAM_X_POS)
        self._data(x0)
        self._data(x1)

        self._cmd(_CMD_RAM_Y_POS)
        self._data(y & 0xFF)
        self._data((y >> 8) & 0xFF)
        self._data(y1 & 0xFF)
        self._data((y1 >> 8) & 0xFF)

        self._set_cursor(x0, y)

        # Extract region bytes from framebuffer
        region = bytearray(bw * h)
        for row in range(h):
            src = (y + row) * EPD_WIDTH_BYTES + x0
            dst = row * bw
            region[dst:dst + bw] = self._buf[src:src + bw]

        self._cmd(_CMD_WRITE_RAM)
        self._data_bulk(region)

        # Trigger refresh
        self._cmd(_CMD_DISP_CTRL2, mode)
        self._cmd(_CMD_MASTER_ACTIVATE)
        self._wait_busy()

        # Restore full RAM window for subsequent operations
        self._cmd(_CMD_RAM_X_POS)
        self._data(0x00)
        self._data(0x31)

        self._cmd(_CMD_RAM_Y_POS)
        self._data(0x00)
        self._data(0x00)
        self._data(0x2B)
        self._data(0x01)

        self._set_cursor(0, 0)

    # ── Power Management ─────────────────────────────────────────────

    def sleep(self):
        """Enter deep sleep mode to save power.

        Call wake() or re-instantiate EPD42 to restore.
        """
        self._cmd(_CMD_DEEP_SLEEP, 0x01)
        sleep_ms(5)

    def wake(self):
        """Wake from deep sleep by performing full re-initialization."""
        self._hw_reset()
        self._init_display()

