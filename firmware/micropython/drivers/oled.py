"""SH1106 I2C driver for a 128 x 64 OLED, using MicroPython framebuf."""
import framebuf
from time import sleep_ms


class SH1106(framebuf.FrameBuffer):
    def __init__(self, i2c, address=0x3C, offset=2):
        # A 128-column panel typically uses columns 2..129 of the 132-column RAM.
        if not 0 <= offset <= 4:
            raise ValueError('Column offset must be 0 to 4')
        self.bus = i2c
        self.address = address
        self.offset = offset
        self.pixels = bytearray(128 * 8)
        super().__init__(self.pixels, 128, 64, framebuf.MONO_VLSB)
        sleep_ms(100)
        self._commands(0xAE, 0xD5, 0x80, 0xA8, 63, 0xD3, 0, 0x40,
                       0xAD, 0x8B, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0x80,
                       0xD9, 0x22, 0xDB, 0x35, 0xA4, 0xA6)
        self.fill(0)
        self.show()
        self._commands(0xAF)

    def _commands(self, *values):
        self.bus.writeto(self.address, bytes((0,) + values))

    def show(self):
        # Each page holds eight rows, with one vertical byte per column.
        for page in range(8):
            self._commands(0xB0 | page, self.offset, 0x10)
            start = page * 128
            self.bus.writeto(self.address, b'\x40' + self.pixels[start:start + 128])
