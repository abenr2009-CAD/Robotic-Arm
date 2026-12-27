"""04B: three unloaded servos with live SH1106 command readout."""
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


def draw_row(screen, ch, pulse):
    # Nominal 500..2500 us maps to 0..180 degrees. No shaft feedback.
    angle = ((pulse - 500) * 180 + 1000) // 2000
    y = 24 + 16 * ch
    screen.fill_rect(0, y, 128, 8, 0)
    screen.text('M%d %3ddeg %4dus' % (ch + 1, angle, pulse), 0, y, 1)


def refresh_chunk(screen, ch, x):
    # Send only 8 columns per poll to avoid blocking encoder reads for a frame.
    page = 3 + 2 * ch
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
    dirty = [False] * 3
    row, x = 2, 0
    screen = SH1106(bus, address=0x3C, offset=2)
    screen.fill_rect(0, 0, 128, 10, 1)
    screen.text('ROBOTIC ARM', 20, 1, 0)
    screen.text('MANUAL MODE', 20, 13, 1)
    for ch in range(3):
        draw_row(screen, ch, CENTRE)
    screen.show()
    driver = PCA9685(bus)
    try:
        for ch in range(3):
            driver.set_pulse(ch, CENTRE)
        print('04B READY - 1500 us. Turn: 50 us. Hold + turn: 10 us. Tap: centre.')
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
                    dirty[ch] = True
                print('M', ch + 1, 'limit' if target == old and direction else 'us', target)

            if x == 0:
                for step in range(1, 4):
                    candidate = (row + step) % 3
                    if dirty[candidate]:
                        row = candidate
                        dirty[row] = False
                        draw_row(screen, row, pulses[row])
                        break
                else:
                    sleep_ms(1)
                    continue
            refresh_chunk(screen, row, x)
            x = (x + 8) % 128
    except KeyboardInterrupt:
        print('Stopping 04B')
    finally:
        for ch in range(3):
            try:
                driver.disable(ch)
                print('PWM disabled on CH', ch)
            except OSError as error:
                print('Switch off servo power. Disable failed on CH', ch, error)


main()
