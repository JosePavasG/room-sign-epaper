"""Settings of the room sign that are safe to commit. Secrets live in sign_secrets.py."""

ROOM_LABEL = "Sala Tech"       # shown until the feed answers with its own label
UTC_OFFSET_HOURS = -5          # America/Bogota, no daylight saving time
POLL_MINUTES = 10              # how often the board wakes to ask for changes
WARN_MINUTES = 10              # "Pronto" is shown this long before a booking starts
WIFI_TIMEOUT_S = 15            # per network
HTTP_TIMEOUT_S = 20
STALE_AFTER_FAILS = 3          # failed checks in a row before the sign says it is offline
DAY_START_HOUR = 6             # the week strip covers this range of each day
DAY_END_HOUR = 20

# Battery. The divider ratio of the EE02 board has not been measured on this project:
# check it with a multimeter before trusting the low-battery notice.
BATTERY_DIVIDER = 2.0
BATTERY_LOW_MV = 3500
