"""Bitmap fonts for a 1-bit frame buffer.

The fonts are .fnt files made on a PC by tools/build_fonts.py. Layout of a file:

    "BF1"            magic
    height           1 byte, pixels
    count            2 bytes, little endian
    count entries    code point (2 bytes), advance width (1 byte), data offset (4 bytes)
    glyph bitmaps    `height` rows of (width + 7) // 8 bytes, most significant bit first, 1 = ink
"""

import framebuf


class Font:
    def __init__(self, path):
        with open(path, "rb") as source:
            self._data = bytearray(source.read())
        if bytes(self._data[:3]) != b"BF1":
            raise ValueError("not a font file: " + path)
        self.height = self._data[3]
        count = self._data[4] | (self._data[5] << 8)
        self._glyphs = {}
        base = 6 + count * 7
        for index in range(count):
            at = 6 + index * 7
            code = self._data[at] | (self._data[at + 1] << 8)
            offset = int.from_bytes(self._data[at + 3:at + 7], "little")
            self._glyphs[code] = (self._data[at + 2], base + offset)
        self._view = memoryview(self._data)
        self._palette = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)

    def _glyph(self, char):
        return self._glyphs.get(ord(char)) or self._glyphs[ord("?")]

    def width(self, text):
        return sum(self._glyph(char)[0] for char in text)

    def draw(self, target, text, x, y, colour):
        """Draw `text` with its top-left corner at (x, y); returns the x where it ends."""
        self._palette.pixel(1, 0, colour)
        self._palette.pixel(0, 0, 1 - colour)
        for char in text:
            width, offset = self._glyph(char)
            size = ((width + 7) // 8) * self.height
            glyph = framebuf.FrameBuffer(self._view[offset:offset + size], width, self.height, framebuf.MONO_HLSB)
            target.blit(glyph, x, y, 0, self._palette)  # 0 = background, left untouched
            x += width
        return x

    def draw_right(self, target, text, right, y, colour):
        return self.draw(target, text, right - self.width(text), y, colour)

    def wrap(self, text, limit):
        """Break text into rows of whole words no wider than `limit` pixels."""
        rows = []
        for word in text.split():
            if rows and self.width(rows[-1] + " " + word) <= limit:
                rows[-1] += " " + word
            else:
                rows.append(word)
        return rows

    def clip(self, text, limit):
        """The text itself if it fits, otherwise as much as fits followed by an ellipsis."""
        if self.width(text) <= limit:
            return text
        while text and self.width(text.rstrip() + "…") > limit:
            text = text[:-1]
        return text.rstrip() + "…"
