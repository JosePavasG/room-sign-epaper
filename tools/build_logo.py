"""Turn the SENTO wordmark into the 1-bit bitmap the sign draws.

Usage: python tools/build_logo.py LOGO.png [HEIGHT_PX]

Takes the official black-on-transparent logo, keeps the wordmark (drops the
descriptor on the right) and writes app/assets/logo.bin:
width (2 bytes, little endian), height (2 bytes), then rows, 1 = ink.
"""

import pathlib
import struct
import sys

from PIL import Image

OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "app" / "assets" / "logo.bin"
WORDMARK_SHARE = 0.705  # the wordmark ends here; the descriptor follows


def main():
    height = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    source = Image.open(sys.argv[1]).convert("RGBA")
    ink = Image.new("L", source.size, 0)
    ink.putdata([alpha * (255 - max(red, green, blue)) // 255 for red, green, blue, alpha in source.getdata()])
    ink = ink.crop((0, 0, int(source.width * WORDMARK_SHARE), source.height))
    ink = ink.crop(ink.getbbox())
    width = round(ink.width * height / ink.height)
    bitmap = ink.resize((width, height), Image.LANCZOS).point(lambda value: 255 if value > 127 else 0).convert("1")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(struct.pack("<HH", width, height) + bitmap.tobytes())
    print("logo {}x{} px, {} bytes".format(width, height, OUTPUT.stat().st_size))


if __name__ == "__main__":
    main()
