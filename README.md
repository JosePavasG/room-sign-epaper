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

- **The room right now:** free, about to be used or busy, until when, what the meeting is
  and who is in it.
- **Alert:** takes its place when two or more bookings want the room at the same time, from
  `WARN_MINUTES` before they meet, and says which ones they are.
- **Agenda:** every coming booking.
- **Booking:** a QR code to book the room, and the state of the Wi-Fi and the battery.
- **No connection:** shown until the calendar answers for the first time, so the sign never
  calls the room free without knowing it. Later it keeps showing the last bookings it got.

The header always shows the Wi-Fi, the battery, the room and the date. The battery carries a
bolt while it charges, from an adapter or a computer. The sign does not read a charging
signal: with an adapter it works the bolt out from the rise of the battery voltage.

## Controls

All the controls are on the left side of the case. From top to bottom, with the name on
the wall label and the name printed on the board:

1. **Encendido** (ON / OFF switch): connects the battery. Up is ON. It does not cut the
   USB power.
2. **Reiniciar** (RESET): restarts the sign.
3. **Reservar** (KEY3): shows a QR code to book the room.
4. **Agenda** (KEY2): shows every coming booking.
5. **Inicio** (KEY1): shows the room right now and asks the calendar for changes.
6. **Carga** (USB-C): charges the battery and powers the sign.

The sign stays on the chosen screen until another key is pressed. Changing screen takes
about 4 s, the time the panel needs for a full refresh.

The wall label is [`button_label.pdf`](case/label/button_label.pdf), at real size.
[How to print it](case/README.md#button-label).

## Case

![Exploded view with numbered parts: 1 button caps, 2 back shell, 3 antenna, 4 M3 inserts, 5 EE04 board, 6 ePaper panel, 7 front frame, 8 M3 x 20 screws](case/renders/exploded.jpg)

The button caps are drawn outside so that they can be seen. They are mounted from the inside,
before the board.

Three printed parts, ready to slice:

- **Front frame**, [`screen_case.stl`](case/screen_case.stl): 100 x 100 x 8 mm, print 1.
- **Back shell**, [`pcb_case.stl`](case/pcb_case.stl): 100 x 124 x 16.8 mm, print 1.
- **Button cap**, [`push_button.stl`](case/push_button.stl): 4 x 4.2 x 5.6 mm, print 4.

Closed, the case measures 100 x 124 x 24 mm, tabs included, without the
antenna. The screw heads stand out 2.6 mm more at the front.

**The panel has no screws.** It rests on the guides in the four inner corners of the front
frame and is held there with silicone. The frame is designed for that.

To change the design, open [`room_sign_case.step`](case/room_sign_case.step), the complete
assembly. More detail in [`case/README.md`](case/README.md).

## Parts

- **Board:** [Seeed Studio XIAO ePaper Display Board EE04](https://www.seeedstudio.com/XIAO-ePaper-Display-Board-ESP32-S3-EE04-p-6639.html),
  with a XIAO ESP32-S3 Plus (8 MB PSRAM, 16 MB flash).
- **Panel:** [Seeed Studio 4.2" monochrome ePaper](https://www.seeedstudio.com/4-2-Monochrome-ePaper-Display-with-400x300-Pixels-p-5784.html),
  400 x 300 px, SSD1683, 24-pin flat cable.
- **Antenna:** 2.4 GHz, with a threaded connector for the 6.5 mm hole of the case.
- **Battery (optional):** 3.7 V Li-Ion cell with a JST 2.0 mm connector. The sign also runs
  from USB-C.
- **Printed parts:** front frame, back shell and four button caps.
- **Silicone**, to fix the panel to the front frame.
- **4 M3 metal threaded inserts** (94459A140) and **4 M3 x 20 mm Phillips screws**
  (92000A128), to join the two halves of the case.
- **4 Phillips self-tapping screws for plastic**, to fix the board to its posts.
- **Screws for the wall**, through the slots of the tabs.

The codes are the ones in the 3D model. The diameter of every hole is in [`case/README.md`](case/README.md#screws-and-inserts).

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

Prepare the two halves:

1. Set the M3 metal inserts in the four corner holes of the back shell.
2. Place the panel face down in the front frame, on the guides of the four inner corners,
   with the picture centred in the window.
3. Put a little silicone on each corner, away from the window and the flat cable, and let
   it cure.

Fill the back shell:

4. Put the four button caps in their openings **from the inside, before the board**. Their
   rim keeps them from coming out, and once the board is in they no longer fit.
5. Set the jumper of the board to **24 Pin**.
6. Place the board on its four posts, with the buttons, the switch and the USB-C socket
   facing the openings, and fix it with the Phillips screws for plastic. Do not
   overtighten them.
7. Press each button cap and check that it clicks.
8. Fix the antenna in its hole and connect it to the XIAO.

Close it:

9. Connect the battery, if you use one, and the flat cable of the panel.
10. Check that the sign turns on and shows the room **before closing it**.
11. Join the two halves and tighten the four M3 x 20 screws from the front.

### 3. Put it on the wall

1. Fix the two slotted tabs to the wall, with the controls on the left.
2. Stick the button label on the left, with its top edge flush with the top edge of the
   case body, not of the tab.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/how_it_works_dark.svg">
  <img src="docs/how_it_works_light.svg" width="100%" alt="Google Calendar feeds an Apps Script, which sends JSON over Wi-Fi to the EE04 board. The board redraws the ePaper panel only if the picture changed, then goes to deep sleep until a timer, a booking or a key wakes it.">
</picture>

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
├── case/               # STEP, STL, renders and button label
├── docs/               # hardware reference and screenshots
├── firmware/           # where the MicroPython binary goes (not versioned)
├── tests/              # tests of the schedule, the battery, the Wi-Fi scan and the screens
└── tools/              # run on a PC: simulator and asset builders
```

## Working on a PC

### Simulator

```sh
uv run tools/simulate.py                            # the live calendar
uv run tools/simulate.py --demo                     # sample bookings
uv run tools/simulate.py --at "2026-12-22 10:55"    # see the sign at another time
uv run tools/simulate.py --states                   # every state of the sign, one by one
uv run tools/simulate.py --save sign.png            # save the picture, without a window
```

Opens a window that runs the same `app/main.py` and panel driver as the board, with its
wakes and deep sleep. Only the MicroPython modules are replaced, by a virtual SSD1683 and
board in `tools/sim/`. Keys 1, 2 and 3 are the keys of the sign, R is reset, the right
arrow jumps to the next wake and Esc closes. The live calendar needs
`app/lib/sign_secrets.py`; without it the bookings are samples.

### Pictures and tests

```sh
pip install Pillow
python tools/preview.py                 # sample bookings -> docs/screenshots/
python tools/preview.py --feed "URL"    # the live calendar -> docs/screenshots/live.png
python -m unittest discover tests
```

`preview.py` runs the same `dashboard.py` as the board. The tests measure every text, so
that no booking is drawn outside its card.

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
