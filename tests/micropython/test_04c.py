"""04C: three unloaded servos with live SH1106 command readout."""
from math import cos, sin, pi
from machine import I2C, Pin
from time import sleep_ms
from encoder import RotaryEncoder
from oled import SH1106
from pca9685 import PCA9685

PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
CENTRE = 1500
LIMITS = ((1000, 2000),) * 3
CAL_BOUNDS = (500, 2500)


def next_pulse(current, direction, fine, limits):
    low, high = CAL_BOUNDS if fine else limits
    step = 10 if fine else 50
    if direction > 0:
        return max(current, min(high, current + step))
    if direction < 0:
        return min(current, max(low, current - step))
    return current


CENTRES = (21, 64, 107)
PAGES = (2, 3, 4, 5, 7)


def draw_motor(screen, ch, pulse):
    # The pointer follows a simulated shaft. No position sensor is connected.
    cx, cy = CENTRES[ch], 32
    screen.fill_rect(cx - 20, 16, 40, 32, 0)
    screen.rect(cx - 18, 16, 37, 32, 1)
    screen.ellipse(cx, cy, 14, 14, 1)
    for i in range(7):
        a = i * pi / 6
        dx, dy = -cos(a), -sin(a)
        screen.line(cx + round(12 * dx), cy + round(12 * dy),
                    cx + round(14 * dx), cy + round(14 * dy), 1)
    a = (pulse - 500) * pi / 2000
    dx, dy = -cos(a), -sin(a)
    tip_x, tip_y = cx + round(10 * dx), cy + round(10 * dy)
    for side in (-1, 0, 1):
        screen.line(cx + round(side * dy), cy - round(side * dx), tip_x, tip_y, 1)
    screen.ellipse(tip_x, tip_y, 1, 1, 1, True)
    screen.ellipse(cx, cy, 3, 3, 1, True)
    screen.pixel(cx, cy, 0)
    screen.fill_rect(cx - 20, 56, 40, 8, 0)
    degrees = ((pulse - 500) * 180 + 1000) // 2000
    label = str(degrees)
    left = cx - 4 * len(label) - 2
    screen.text(label, left, 56, 1)
    screen.ellipse(left + 8 * len(label) + 1, 57, 1, 1, 1)


def refresh_chunk(screen, ch, index):
    # Interleave short transfers with input polling. Leave static labels alone.
    page = PAGES[index // 5]
    x = CENTRES[ch] - 20 + (index % 5) * 8
    col = x + screen.offset
    start = page * 128 + x
    screen.bus.writeto(screen.address, bytes((0, 0xB0 | page, col & 15, 0x10 | (col >> 4))))
    screen.bus.writeto(screen.address, b'\x40' + screen.pixels[start:start + 8])


def main():
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    devices = bus.scan()
    if 0x3C not in devices or 0x40 not in devices:
        raise OSError('Check OLED 0x3C and PCA9685 0x40')
    encoders = [RotaryEncoder(*pins) for pins in PINS]
    pulses = [CENTRE] * 3
    held = [False] * 3
    turned = [False] * 3
    shown = pulses[:]
    row, x = 2, 0
    screen = SH1106(bus, address=0x3C, offset=2)
    for ch, cx in enumerate(CENTRES):
        screen.fill_rect(cx - 18, 1, 37, 12, 1)
        screen.text('M%d' % (ch + 1), cx - 8, 3, 0)
        draw_motor(screen, ch, CENTRE)
    screen.show()
    driver = PCA9685(bus)
    try:
        for ch in range(3):
            driver.set_pulse(ch, CENTRE)
        print('04C READY - 1500 us. Turn: 50 us. Hold + turn: 10 us. Tap: centre.')
        while True:
            for ch, enc in enumerate(encoders):
                direction = enc.read_rotation()
                if enc.button_pressed():
                    turned[ch] = False
                down = enc.stable_button == 0
                if direction and down:
                    turned[ch] = True
                reset = held[ch] and not down and not turned[ch] and not direction
                held[ch] = down
                if not (direction or reset):
                    continue
                old = pulses[ch]
                target = CENTRE if reset else next_pulse(old, direction, down, LIMITS[ch])
                if target != old:
                    driver.set_pulse(ch, target)
                    pulses[ch] = target
                print('M', ch + 1, 'limit' if target == old and direction else 'us', target)

            if x == 0:
                for step in range(1, 4):
                    candidate = (row + step) % 3
                    if shown[candidate] != pulses[candidate]:
                        row = candidate
                        # Smooth large moves visually without sending intermediate PWM.
                        delta = pulses[row] - shown[row]
                        shown[row] += max(-125, min(125, delta))
                        draw_motor(screen, row, shown[row])
                        break
                else:
                    sleep_ms(1)
                    continue
            refresh_chunk(screen, row, x)
            x = (x + 1) % 25
    except KeyboardInterrupt:
        print('Stopping 04C')
    finally:
        for ch in range(3):
            try:
                driver.disable(ch)
                print('PWM disabled on CH', ch)
            except OSError as error:
                print('Switch off servo power. Disable failed on CH', ch, error)


main()
