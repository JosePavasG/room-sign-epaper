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
    """One bitmap font. Glyphs are read from the file when they are drawn, so a font costs
    about 2 kB of memory instead of its whole file (the eight fonts add up to 90 kB)."""

    def __init__(self, path):
        self._file = open(path, "rb")
        head = self._file.read(6)
        if head[:3] != b"BF1":
            raise ValueError("not a font file: " + path)
        self.height = head[3]
        count = head[4] | (head[5] << 8)
        self._table = self._file.read(count * 7)
        self._base = 6 + count * 7
        self._index = {}  # code point -> position of its entry in the table
        widest = 1
        for at in range(0, count * 7, 7):
            self._index[self._table[at] | (self._table[at + 1] << 8)] = at
            widest = max(widest, self._table[at + 2])
        self._buffer = bytearray(((widest + 7) // 8) * self.height)
        self._view = memoryview(self._buffer)
        self._palette = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)

    def _glyph(self, char):
        """(advance width, offset of the bitmap inside the glyph area) of a character."""
        at = self._index.get(ord(char))
        if at is None:
            at = self._index[ord("?")]
        table = self._table
        return table[at + 2], table[at + 3] | (table[at + 4] << 8) | (table[at + 5] << 16) | (table[at + 6] << 24)

    def width(self, text):
        return sum(self._glyph(char)[0] for char in text)

    def draw(self, target, text, x, y, colour):
        """Draw `text` with its top-left corner at (x, y); returns the x where it ends."""
        self._palette.pixel(1, 0, colour)
        self._palette.pixel(0, 0, 1 - colour)
        for char in text:
            width, offset = self._glyph(char)
            size = ((width + 7) // 8) * self.height
            self._file.seek(self._base + offset)
            self._file.readinto(self._view[:size])
            glyph = framebuf.FrameBuffer(self._view[:size], width, self.height, framebuf.MONO_HLSB)
            # MicroPython translates through the palette first and compares the key afterwards,
            # so the key is the translated background: those pixels are left untouched.
            target.blit(glyph, x, y, 1 - colour, self._palette)
            x += width
        return x

    def draw_right(self, target, text, right, y, colour):
        return self.draw(target, text, right - self.width(text), y, colour)

    def wrap(self, text, limit):
        """Break text into rows of whole words no wider than `limit` pixels. A word that is wider than
        that by itself is cut where the row ends."""
        rows = []
        for word in text.split():
            while self.width(word) > limit:
                fits = len(word) - 1
                while fits > 1 and self.width(word[:fits]) > limit:
                    fits -= 1
                rows.append(word[:fits])
                word = word[fits:]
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
