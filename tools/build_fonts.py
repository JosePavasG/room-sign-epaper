"""Turn the Visby CF font files into the bitmap fonts the sign uses.

Usage: python tools/build_fonts.py FOLDER_WITH_VISBY_FILES

The folder must hold VisbyCF-Medium, -DemiBold, -Bold and -ExtraBold as .ttf or .otf.
Needs Pillow. The format of the .fnt files is described in app/lib/bitfont.py.
"""

import pathlib
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "app" / "fonts"
CHARACTERS = "".join(chr(code) for code in range(32, 127)) + "áéíóúüñÁÉÍÓÚÜÑ¿¡·–…°"
THRESHOLD = 96  # grey level (0-255) from which a pixel counts as ink; lower makes small type bolder
FONTS = {  # name on the sign: (weight, pixel size)
    "state": ("ExtraBold", 46),
    "time": ("Bold", 30),
    "headline": ("Bold", 27),
    "title": ("Bold", 20),
    "title_small": ("Bold", 16),
    "body": ("DemiBold", 14),
    "label": ("DemiBold", 13),
    "strong": ("Bold", 13),
    "tiny": ("DemiBold", 11),
}


def build(source, size):
    font = ImageFont.truetype(str(source), size)
    ascent, descent = font.getmetrics()
    height = ascent + descent
    entries, bitmaps = [], b""
    for char in CHARACTERS:
        box = font.getbbox(char)
        width = max(1, round(font.getlength(char)), box[2])  # never narrower than the ink itself
        grey = Image.new("L", (width, height), 0)
        ImageDraw.Draw(grey).text((0, 0), char, font=font, fill=255)
        cell = grey.point(lambda value: 255 if value >= THRESHOLD else 0).convert("1")
        entries.append(struct.pack("<HBI", ord(char), width, len(bitmaps)))
        bitmaps += cell.tobytes()
    return b"BF1" + struct.pack("<BH", height, len(entries)) + b"".join(entries) + bitmaps


def main():
    folder = pathlib.Path(sys.argv[1])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, (weight, size) in FONTS.items():
        source = next(path for path in sorted(folder.iterdir()) if path.stem == "VisbyCF-" + weight)
        data = build(source, size)
        (OUTPUT / (name + ".fnt")).write_bytes(data)
        print("{:12s} {:9s} {:2d} px  {:6d} bytes".format(name, weight, size, len(data)))


if __name__ == "__main__":
    main()
