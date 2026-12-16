# Room sign (ePaper)

Meeting-room door sign on a 4.2" ePaper panel, with its own 3D-printed case. It reads
the bookings of one Google Calendar room and shows whether the room is free, about to be
used or busy, who booked it and what comes next.

![Render of the sign on the wall, with the button label beside it](case/renders/wall.jpg)

ePaper keeps its picture without power. The board sleeps almost all the time and only
refreshes the panel when what it shows would be different, so it can run from a battery.

**Contents:** [Screens](#screens) · [Controls](#controls) · [Case](#case) ·
[Parts](#parts) · [Build a sign](#build-a-sign) · [How it works](#how-it-works) ·
[Calendar feed](#calendar-feed) · [Repository layout](#repository-layout) ·
[Working on a PC](#working-on-a-pc) · [Known limits](#known-limits)

## Screens

| Free | About to be used | Busy |
| --- | --- | --- |
| ![Free](docs/screenshots/free.png) | ![Soon](docs/screenshots/soon.png) | ![Busy](docs/screenshots/busy.png) |

| Agenda | No bookings, on USB power | Offline, battery low |
| --- | --- | --- |
| ![Agenda](docs/screenshots/key2_agenda_many.png) | ![No bookings](docs/screenshots/free_no_bookings.png) | ![Offline](docs/screenshots/offline.png) |

The names and meetings in the pictures are samples.

## Controls

All the controls are on the left side of the case. From top to bottom:

| Label on the wall | On the board | What it does |
| --- | --- | --- |
| Encendido | ON / OFF switch | Connects the battery. Up is ON. It does not cut the USB power |
| Reiniciar | RESET | Restarts the sign |
| Reservar | KEY3 | Shows a QR code to book the room |
| Agenda | KEY2 | Shows every coming booking |
| Inicio | KEY1 | Shows the room right now and asks the calendar for changes |
| Carga | USB-C | Charges the battery and powers the sign |

The sign stays on the chosen screen until another key is pressed. Changing screen takes
about 4 s, the time the panel needs for a full refresh.

[`case/label/button_label.pdf`](case/label/button_label.pdf) is the label for the wall,
at real size. [How to print it](case/README.md#button-label).

## Case

![Isometric exploded view: front frame, panel, board, antenna, back shell and button caps](case/renders/exploded.jpg)

| Front frame | Back shell | Button cap |
| --- | --- | --- |
| ![Front frame](case/screen_case.png) | ![Back shell](case/pcb_case.png) | ![Button cap](case/push_button.png) |
| [`screen_case.3mf`](case/screen_case.3mf) | [`pcb_case.3mf`](case/pcb_case.3mf) | [`push_button.3mf`](case/push_button.3mf) |
| 100 x 100 x 8 mm, print 1 | 100 x 124 x 16.8 mm, print 1 | 4 x 4.2 x 5.6 mm, print 4 |

Closed, the case measures 100 x 124 x 24 mm, tabs included and antenna not included.
[`room_sign_case.step`](case/room_sign_case.step) is the complete assembly, to edit the
design. More detail in [`case/README.md`](case/README.md).

## Parts

| Part | Detail |
| --- | --- |
| Board | [Seeed Studio XIAO ePaper Display Board EE04](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-ESP32-S3-EE04-p-6639.html): XIAO ESP32-S3 Plus, 8 MB PSRAM, 16 MB flash |
| Panel | [Seeed Studio 4.2" monochrome ePaper](https://www.seeedstudio.com/4-2-Monochrome-ePaper-Display-with-400x300-Pixels-p-5784.html): 400 x 300 px, SSD1683, 24-pin FPC |
| Antenna | 2.4 GHz, with a threaded connector for the 6.5 mm hole of the case |
| Battery | 3.7 V Li-Ion cell with a JST 2.0 mm connector. Optional: the sign also runs from USB-C |
| Printed parts | Front frame, back shell and four button caps |
| Screws | See [the holes of the case](case/README.md#screw-holes) |

Pins, buses and timing are in [`app/lib/pins.py`](app/lib/pins.py) and
[`docs/hardware_reference.md`](docs/hardware_reference.md).

## Build a sign

### 1. Program the board

1. Flash MicroPython: see [`firmware/README.md`](firmware/README.md).
2. Publish the calendar of the room: see [Calendar feed](#calendar-feed).
3. Copy `app/lib/sign_secrets_example.py` to `app/lib/sign_secrets.py` and fill in the
   Wi-Fi networks and the address of the feed. Git ignores that file.
4. Make the QR code of the booking screen. It is not in the repository because it can
   carry a private address:

   ```sh
   pip install qrcode Pillow
   python tools/build_qr.py
   ```

5. Copy the application to the board:

   ```sh
   pip install mpremote
   cd app
   mpremote connect PORT cp -r lib fonts assets : + cp boot.py main.py :
   mpremote connect PORT reset
   ```

In deep sleep the board does not answer on USB. Press **RESET** and connect within the
first seconds, or press KEY1 and connect while it is awake.

### 2. Assemble the case

![Board, button caps and antenna inside the back shell](case/renders/inside.jpg)

1. Set the jumper of the board to **24 Pin**.
2. Put the four button caps in their openings, from the inside of the back shell.
3. Fix the board on its four posts, with the buttons, the switch and the USB-C socket
   facing the openings.
4. Fix the antenna in its hole and connect it to the XIAO.
5. Connect the battery, if you use one, and the flat cable of the panel.
6. Check that the sign turns on and shows the room **before closing it**.
7. Place the panel in the front frame and screw the two halves together.

### 3. Put it on the wall

1. Fix the two slotted tabs to the wall, with the controls on the left.
2. Stick the button label on the left, with its top edge flush with the top edge of the
   case body, not of the tab.

## How it works

```mermaid
flowchart LR
    calendar[Google Calendar room] --> feed[Apps Script feed]
    feed -- JSON over Wi-Fi --> board[EE04 board]
    board -- only if the picture changed --> panel[ePaper panel]
    board -- deep sleep --> board
```

The board wakes:

- every `POLL_MINUTES` (15 by default) to ask the calendar for changes;
- every `LOOK_MINUTES` (2 by default) for a moment, without Wi-Fi, to notice the battery or USB changing;
- exactly when a booking is about to start (`WARN_MINUTES` before, 10 by default), starts or ends;
- at midnight, because the date changes;
- when a key is pressed, to change screen.

If the calendar cannot be reached, the sign keeps working from the last answer it saved
and marks the Wi-Fi icon with a cross.

These settings are in [`app/lib/config.py`](app/lib/config.py).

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

### Booking form (optional)

By default the QR code opens a new Google Calendar event.
[`calendar_feed/room_booking_form.gs`](calendar_feed/room_booking_form.gs) is a small
booking page for phones that can take its place. The steps to deploy it are at the top of
the file.

## Repository layout

```
room-sign-epaper/
├── app/                # copied to the board
│   ├── boot.py, main.py
│   ├── lib/
│   │   ├── sign.py     # one wake-check-draw-sleep cycle
│   │   ├── config.py   # settings that are safe to commit
│   │   ├── sign_secrets_example.py   # template of the private settings
│   │   ├── pins.py     # every GPIO, bus and timing
│   │   ├── schedule.py # bookings -> what the sign says (no hardware)
│   │   ├── dashboard.py, bitfont.py  # draw the screens
│   │   ├── power.py    # battery level
│   │   ├── clock.py    # time helpers
│   │   ├── net.py      # Wi-Fi, NTP and HTTPS download
│   │   └── ssd1683.py  # panel driver
│   ├── fonts/          # Visby CF as bitmap fonts
│   └── assets/         # SENTO wordmark and QR code, 1 bit
├── calendar_feed/      # Google Apps Script: bookings feed and booking form
├── case/               # STEP, 3MF, renders and button label
├── docs/               # hardware reference and screenshots
├── firmware/           # where the MicroPython binary goes (not versioned)
├── tests/              # tests of the schedule and the battery level
└── tools/              # run on a PC: simulator and asset builders
```

## Working on a PC

```sh
pip install Pillow
python tools/preview.py                 # sample bookings -> docs/screenshots/
python tools/preview.py --feed "URL"    # the live calendar -> docs/screenshots/live.png
python -m unittest discover tests
```

The simulator runs the same `dashboard.py` the board runs; only MicroPython's
`framebuf` module is replaced by `tools/sim/framebuf.py`.

To wake faster, the modules can be precompiled: see [`tools/build_mpy.py`](tools/build_mpy.py).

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
- Visby CF is a licensed typeface. The repository holds no font files, only bitmap
  renderings of the characters the sign needs and the outlines of the words on the button
  label and the renders. Check the licence before reusing them.

## Credits

Panel driver based on the CrowPanel MicroPython library (MIT) as adapted in
[ePaper_seeed_studio](https://github.com/JosePavasG/ePaper_seeed_studio).
