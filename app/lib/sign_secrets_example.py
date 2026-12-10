"""Copy this file to sign_secrets.py (which git ignores) and fill it in.

WIFI_NETWORKS: every network the sign may use, tried in order.
FEED_URL: address of the Apps Script web app, including ?key=...
"""

WIFI_NETWORKS = (
    ("network-name", "network-password"),
)
FEED_URL = "https://script.google.com/macros/s/DEPLOYMENT_ID/exec?key=YOUR_KEY"
