"""Network access of the sign: Wi-Fi, clock and the calendar feed.

get_json() is plain sockets so it needs nothing beyond stock MicroPython. Apps Script
answers with a redirect to another host, which is followed. The server certificate is
not verified (the board has no certificate store): the feed is read-only and the worst
an attacker on the same network could do is show false bookings.
"""

import json
import socket
import ssl
import time

from config import HTTP_TIMEOUT_S, WIFI_TIMEOUT_S

SCAN_TRIES = 2


def scan(station):
    """The networks in range. Raises OSError if the radio cannot scan.

    station.scan() stops the program for seconds, and with it the keys and the USB port. It runs in a
    thread of its own so that the program only sleeps meanwhile, which lets both of them through.
    """
    import _thread

    result = {}

    def work():
        try:
            result["found"] = station.scan()
        except Exception as error:
            result["error"] = error
        result["done"] = True

    try:
        _thread.start_new_thread(work, ())
    except (OSError, RuntimeError, MemoryError):  # no room for a thread: better a slow scan than none
        return station.scan()
    while "done" not in result:
        time.sleep(0.05)
    if "error" in result:
        raise OSError("scan failed: {}".format(result["error"]))
    return result["found"]


def connections(networks):
    """Join the networks of ((name, password), ...) one after another, giving the name of each one
    that lets the board in. The caller stops at the first that is of use: a network can be there and
    have no internet.

    Only the networks in range are tried, in the order they are listed: the main one first, then the
    spare ones. A sign that is out of reach so gives up in a few seconds instead of waiting for every
    network it knows. A scan can miss a network, so it is repeated once before giving up. If the radio
    cannot scan at all, every network is tried.
    """
    import network  # only exists on the board

    station = network.WLAN(network.STA_IF)
    station.active(True)
    known = [entry[0] for entry in networks]
    in_range, scanned = set(), True
    for _ in range(SCAN_TRIES):
        try:
            for found in scan(station):
                try:
                    name = found[0].decode()
                except UnicodeError:
                    continue
                in_range.add(name)
        except OSError:
            scanned = False
            break
        if any(name in in_range for name in known):
            break
    if scanned:
        candidates = [entry for entry in networks if entry[0] in in_range]
    else:
        candidates = list(networks)
    for name, password in candidates:
        station.disconnect()
        station.connect(name, password)
        deadline = time.time() + WIFI_TIMEOUT_S
        while time.time() < deadline:
            if station.isconnected():
                yield name
                break
            time.sleep(0.25)


def signal_dbm():
    """Strength of the Wi-Fi signal in dBm while connected (closer to zero is stronger)."""
    import network

    return network.WLAN(network.STA_IF).status("rssi")


def disconnect_wifi():
    import network

    network.WLAN(network.STA_IF).active(False)


TIME_SERVERS = ("pool.ntp.org", "time.google.com", "time.cloudflare.com")


def sync_clock():
    """Set the board's clock (UTC) from the internet. One lost packet is common, so several servers are tried."""
    import ntptime

    for server in TIME_SERVERS * 2:
        ntptime.host = server
        try:
            ntptime.settime()
            return
        except OSError:
            time.sleep(0.5)
    raise OSError("no time server answered")


def _read_all(stream):
    chunks = []
    while True:
        chunk = stream.read(1024)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def _unchunk(body):
    """Decode a "Transfer-Encoding: chunked" body."""
    plain = b""
    while body:
        size, _, body = body.partition(b"\r\n")
        size = int(size.split(b";")[0] or b"0", 16)
        if size == 0:
            break
        plain += body[:size]
        body = body[size + 2:]
    return plain


def get_json(url, redirects=5):
    """HTTPS GET that follows redirects and returns the decoded JSON answer."""
    scheme, _, host, path = url.split("/", 3)
    if scheme != "https:":
        raise ValueError("only https is supported: " + url)
    address = socket.getaddrinfo(host, 443)[0][-1]
    plain = socket.socket()
    plain.settimeout(HTTP_TIMEOUT_S)
    try:
        plain.connect(address)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        try:
            context.check_hostname = False  # CPython needs this before turning verification off
        except AttributeError:
            pass
        context.verify_mode = ssl.CERT_NONE
        stream = context.wrap_socket(plain, server_hostname=host)
        request = "GET /{} HTTP/1.0\r\nHost: {}\r\nUser-Agent: room-sign\r\nConnection: close\r\n\r\n".format(path, host)
        stream.write(request.encode())
        answer = _read_all(stream)
    finally:
        plain.close()
    head, _, body = answer.partition(b"\r\n\r\n")
    lines = head.decode().split("\r\n")
    status = int(lines[0].split(" ")[1])
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    if status in (301, 302, 303, 307, 308):
        if not redirects:
            raise OSError("too many redirects")
        return get_json(headers["location"], redirects - 1)
    if status != 200:
        raise OSError("HTTP {}".format(status))
    if headers.get("transfer-encoding", "").lower() == "chunked":
        body = _unchunk(body)
    return json.loads(body)
