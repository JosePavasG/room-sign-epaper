"""Pin map of the XIAO ePaper Display Board EE04 (XIAO ESP32-S3 Plus).

Every GPIO used by the project is declared here and nowhere else.

Buses and timing
----------------
SPI bus 1 drives the SSD1683 controller of the 4.2" panel: mode 0, MSB first,
4 MHz, write only (the panel has no MISO line). BUSY is high while the panel
is working; a full refresh keeps it high for about 4 s.

The battery is read through a divider that is only powered while
PIN_BATT_ADC_EN is high, so the divider does not drain the cell during sleep.
"""

# --- SPI bus 1 (ePaper, write only) ---
PIN_SPI_CLK = 7
PIN_SPI_MOSI = 9
SPI_BUS_ID = 1
SPI_BAUDRATE = 4_000_000  # 4 MHz

# --- ePaper control ---
PIN_EPD_CS = 44   # chip select, active low
PIN_EPD_DC = 10   # low = command, high = data
PIN_EPD_BUSY = 4  # high while the panel is busy
PIN_EPD_RST = 38  # hardware reset, active low

# --- User buttons (active low, need the internal pull-up). Names as printed on the board. ---
PIN_KEY_REFRESH = 2  # KEY1: ask the calendar now and redraw the sign
PIN_KEY_AGENDA = 3   # KEY2: show every coming booking for a minute
PIN_KEY_INFO = 5     # KEY3: show how to book and the state of the sign for a minute

# --- Battery monitor ---
PIN_BATT_VOLTAGE = 1  # ADC input, after the divider
PIN_BATT_ADC_EN = 6   # drive high to power the divider, low again afterwards
