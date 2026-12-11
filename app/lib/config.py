"""Settings of the room sign that are safe to commit. Secrets live in sign_secrets.py."""

ROOM_LABEL = "Sala Tech"       # shown until the feed answers with its own label
UTC_OFFSET_HOURS = -5          # America/Bogota, no daylight saving time
POLL_MINUTES = 15              # how often the board wakes to ask for changes; a key wakes it at once
LOOK_MINUTES = 2               # how often it wakes for a moment, without Wi-Fi, to notice the battery or USB changing
WARN_MINUTES = 10              # "Pronto" is shown this long before a booking starts
WIFI_TIMEOUT_S = 15            # per network
HTTP_TIMEOUT_S = 20
# Address the QR code of the help screen opens: a new Google Calendar event. sign_secrets.py can
# replace it with one that already invites the room (see sign_secrets_example.py).
# After changing it run tools/build_qr.py to rebuild app/assets/qr.bin.
BOOKING_URL = "https://calendar.google.com/calendar/render?action=TEMPLATE&location=Sala+Tech"

# Battery: the cell reaches the ADC pin through two equal resistors, so the pin sees half of it.
# Seeed's sample (reading / 4096 * 7.16, that is 2.17) assumes an uncalibrated ADC; MicroPython's
# read_uv() is calibrated, and with 2.17 a cell on the charger read 4.49 V, which the charger (4.2 V
# at most) cannot give. Not checked against a multimeter.
BATTERY_DIVIDER = 2.0
