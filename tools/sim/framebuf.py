"""Stand-in for MicroPython's framebuf module, so the sign's drawing code runs on a PC.

Only what the project uses is implemented: MONO_HLSB buffers with fill, pixel,
hline, vline, line, rect, fill_rect and blit (with key and palette).
"""

MONO_HLSB = 3


class FrameBuffer:
    def __init__(self, buffer, width, height, fmt=MONO_HLSB, stride=None):
        if fmt != MONO_HLSB:
            raise ValueError("only MONO_HLSB is simulated")
        self.buffer, self.width, self.height = buffer, width, height
        self.stride = (width + 7) // 8

    def pixel(self, x, y, colour=None):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return 0
        index, mask = y * self.stride + x // 8, 0x80 >> (x % 8)
        if colour is None:
            return 1 if self.buffer[index] & mask else 0
        if colour:
            self.buffer[index] |= mask
        else:
            self.buffer[index] &= ~mask & 0xFF

    def fill(self, colour):
        for index in range(len(self.buffer)):
            self.buffer[index] = 0xFF if colour else 0x00

    def fill_rect(self, x, y, width, height, colour):
        for row in range(y, y + height):
            for column in range(x, x + width):
                self.pixel(column, row, colour)

    def hline(self, x, y, width, colour):
        self.fill_rect(x, y, width, 1, colour)

    def vline(self, x, y, height, colour):
        self.fill_rect(x, y, 1, height, colour)

    def rect(self, x, y, width, height, colour, fill=False):
        if fill:
            return self.fill_rect(x, y, width, height, colour)
        self.hline(x, y, width, colour)
        self.hline(x, y + height - 1, width, colour)
        self.vline(x, y, height, colour)
        self.vline(x + width - 1, y, height, colour)

    def line(self, x1, y1, x2, y2, colour):
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for step in range(steps + 1):
            self.pixel(round(x1 + (x2 - x1) * step / steps), round(y1 + (y2 - y1) * step / steps), colour)

    def blit(self, source, x, y, key=-1, palette=None):
        for row in range(source.height):
            for column in range(source.width):
                # Same order as MicroPython: translate through the palette, then compare the key.
                colour = source.pixel(column, row)
                if palette:
                    colour = palette.pixel(colour, 0)
                if colour != key:
                    self.pixel(x + column, y + row, colour)
