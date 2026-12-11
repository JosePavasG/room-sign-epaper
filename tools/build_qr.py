"""Make the QR code of the help screen (KEY3).

Usage: python tools/build_qr.py [URL]

Without a URL it uses BOOKING_URL from app/lib/sign_secrets.py if that file has one,
otherwise the one in app/lib/config.py. The code is drawn as large as fits in the card of the help screen. Writes app/assets/qr.bin in the
same layout as the logo: width (2 bytes, little endian), height (2 bytes), then rows, 1 = ink.
Needs the qrcode and Pillow packages.
"""

import pathlib
import struct
import sys

import qrcode

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app" / "lib"))
OUTPUT = ROOT / "app" / "assets" / "qr.bin"
MAX_PIXELS = 166  # side of the largest code that fits in the card


def main():
    try:
        from sign_secrets import BOOKING_URL
    except ImportError:
        from config import BOOKING_URL

    address = sys.argv[1] if len(sys.argv) > 1 else BOOKING_URL
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=0)
    code.add_data(address)
    code.make(fit=True)
    code.box_size = max(2, MAX_PIXELS // code.modules_count)  # bigger dots are easier for a phone to read
    picture = code.make_image(fill_color="white", back_color="black").convert("1")  # ink = 1
    OUTPUT.write_bytes(struct.pack("<HH", picture.width, picture.height) + picture.tobytes())
    print("QR {}x{} px ({} modules), {} bytes, for {}".format(picture.width, picture.height, code.modules_count, OUTPUT.stat().st_size, address))


if __name__ == "__main__":
    main()
