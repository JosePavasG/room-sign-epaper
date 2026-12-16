# Room sign (ePaper)

![Render of the sign on the wall, with the button label beside it](case/renders/wall.jpg)

Meeting-room door sign on a 4.2" ePaper panel. It reads the bookings of one Google
Calendar room and shows whether the room is free, about to be used or busy, who
booked it, who is invited, the next bookings and the coming seven days.

ePaper keeps its picture without power. The board sleeps almost all the time and
only refreshes the panel when what it shows would be different, so it can run from
a battery.

![The main screens of the sign](docs/overview.png)

![Busy](docs/screenshots/busy.png)

| Free | About to be used |
| --- | --- |
| ![Free](docs/screenshots/free.png) | ![Soon](docs/screenshots/soon.png) |

> **Status:** the drawing code, the scheduling logic and the calendar download have
> been run on a PC (simulator and tests). The complete cycle has **not yet been run
> on the board**.

## Hardware

| Part | Detail |
| --- | --- |
| Board | Seeed Studio XIAO ePaper Display Board EE04 (XIAO ESP32-S3 Plus, 8 MB PSRAM, 16 MB flash) |
| Panel | 4.2" monochrome ePaper, 400 x 300 px, SSD1683, 24-pin FPC (jumper on "24 Pin") |
| Power | USB-C or a 3.7 V Li-Ion cell on the JST connector |
| Buttons | Three screens, one per key, and the sign stays on the chosen one: KEY1 the room right now (and an immediate refresh), KEY2 every coming booking, KEY3 a QR code to book the room (names as printed on the board) |

Pins, buses and timing are documented in [`app/lib/pins.py`](app/lib/pins.py) and
[`docs/hardware_reference.md`](docs/hardware_reference.md).

## How it works

```
wake -> Wi-Fi -> clock (NTP) -> calendar feed -> has the picture changed? -> redraw -> deep sleep
```

The board wakes:

- every `POLL_MINUTES` (15 by default) to ask the calendar for changes;
- every `LOOK_MINUTES` (2 by default) for a moment, without Wi-Fi, to notice the battery or USB changing;
- exactly when a booking is about to start (`WARN_MINUTES` before), starts or ends;
- at midnight, because the date and the week strip change;
- when a key is pressed, to change screen.

A full refresh of the panel (about 4 s) happens only when the text or the shapes on
it would change. Between checks the board is in deep sleep.

If the calendar cannot be reached, the sign keeps working from the last answer it
saved and, after `STALE_AFTER_FAILS` failed checks in a row, says since when it has
been offline.

## Repository layout

```
room-sign-epaper/
├── app/                      # copied to the board
│   ├── boot.py
│   ├── main.py               # calls lib/sign.py: one wake-check-draw-sleep cycle
│   ├── lib/
│   │   ├── pins.py           # every GPIO, bus and timing
│   │   ├── config.py         # settings that are safe to commit
│   │   ├── sign_secrets_example.py   # template of the private settings
│   │   ├── clock.py          # time helpers (Unix time, local time)
│   │   ├── schedule.py       # bookings -> what the sign says (no hardware)
│   │   ├── dashboard.py      # draws the screen on a frame buffer
│   │   ├── bitfont.py        # bitmap font renderer
│   │   ├── net.py            # Wi-Fi, NTP and HTTPS download
│   │   └── ssd1683.py        # panel driver
│   ├── fonts/                # Visby CF as bitmap fonts (built by tools/build_fonts.py)
│   └── assets/logo.bin       # SENTO wordmark, 1 bit
├── calendar_feed/            # Google Apps Script that publishes the bookings
├── case/                     # printed case (STEP and 3MF), renders and button label
├── tools/                    # run on a PC: simulator and asset builders
├── tests/                    # tests of the scheduling logic
├── docs/                     # hardware reference and screenshots
└── firmware/                 # where the MicroPython binary goes (not versioned)
```

## Setting up a sign

1. Flash MicroPython: see [`firmware/README.md`](firmware/README.md).
2. Copy `app/lib/sign_secrets_example.py` to `app/lib/sign_secrets.py` and fill in
   the Wi-Fi networks and the address of the calendar feed. Git ignores that file.
3. Copy the application to the board:

   ```sh
   pip install mpremote
   cd app
   mpremote connect PORT cp -r lib fonts assets : + cp boot.py main.py :
   mpremote connect PORT reset
   ```

While the board is in deep sleep it does not answer on USB. Press **RESET** and
connect within the first seconds, or press KEY1 and connect while it is awake.

## Calendar feed

`calendar_feed/room_sign_feed.gs` is a Google Apps Script web app that returns the
bookings of the room for the next 30 days. One deployment serves any number of
signs. To deploy it: add the room to "Other calendars", paste the script at
script.google.com, set `KEY`, run `testFeed` once, then *Deploy > New deployment >
Web app*, executing as you, with access for anyone.

```json
{"room": "SALA TECH", "events": [{"title": "...", "start": 1796900000, "end": 1796903600, "organizer": "...", "guests": ["..."]}]}
```

`start` and `end` are Unix seconds. Whole-day bookings run from midnight to midnight.

## Working on a PC

```sh
pip install Pillow
python tools/preview.py                 # sample bookings -> docs/screenshots/
python tools/preview.py --feed "URL"    # the live calendar -> docs/screenshots/live.png
python -m unittest discover tests
```

The simulator runs the same `dashboard.py` the board runs; only MicroPython's
`framebuf` module is replaced by `tools/sim/framebuf.py`.

To rebuild the fonts and the logo:

```sh
python tools/build_fonts.py FOLDER_WITH_VISBY_CF_FILES
python tools/build_logo.py LOGO.png 20
```

To rebuild the printable button label:

```sh
pip install pymupdf playwright && playwright install chromium
python tools/build_label.py FOLDER_WITH_VISBY_CF_FILES
```

## Known limits

- The server certificate of the feed is not verified (no certificate store on the board).
- "Who is in the meeting" are the guests who did not decline, not who actually joined.
- The battery divider ratio (`BATTERY_DIVIDER`) is an assumption; measure it before
  trusting the low-battery notice.
- Visby CF is a licensed typeface. The repository holds only bitmap renderings of
  the characters the sign needs, and the outlines of the words on the button label; check the licence before making the repository public.

## Credits

Panel driver based on the CrowPanel MicroPython library (MIT) as adapted in
[ePaper_seeed_studio](https://github.com/JosePavasG/ePaper_seeed_studio).

## Case

The final case (STEP of the assembly, 3MF of the printed parts) and the printable
button label are in [`case/`](case/README.md).

![Exploded view of the case](case/renders/exploded.jpg)
