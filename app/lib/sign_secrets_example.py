"""Copy this file to sign_secrets.py (which git ignores) and fill it in.

WIFI_NETWORKS: every network the sign may use, tried in order.
FEED_URL: address of the Apps Script web app, including ?key=...
"""

WIFI_NETWORKS = (
    ("network-name", "network-password"),
)
FEED_URL = "https://script.google.com/macros/s/DEPLOYMENT_ID/exec?key=YOUR_KEY"

# Optional. Address behind the QR code of the help screen (KEY3); it replaces BOOKING_URL of config.py.
# To open a new event with the room already invited:
# BOOKING_URL = "https://calendar.google.com/calendar/render?action=TEMPLATE&add=<room>@resource.calendar.google.com"
# The room address is the "Calendar ID" in the settings of the room's calendar. Rebuild the code
# with tools/build_qr.py after changing it. A link through accounts.google.com/AccountChooser was
# tried and dropped: on a phone it stays in the browser and shows the desktop page.
