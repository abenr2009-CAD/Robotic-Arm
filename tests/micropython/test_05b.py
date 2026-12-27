"""05B. Loose servos only. Start with servo supply OFF and horns removed.
mpremote connect COM9 mount firmware/micropython/drivers run tests/micropython/test_05b.py
"""
from machine import I2C, Pin
from time import ticks_ms, ticks_diff, sleep_ms
from encoder import RotaryEncoder
from oled import SH1106
from pca9685 import PCA9685

PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
NAMES = ('Base', 'Shoulder', 'Elbow', 'Roll', 'Pitch', 'Gripper')
MODES = ('ARM', 'WRIST')
CENTRES = (1500,) * 6
# Replace each pair with measured, backed-off endpoints after calibration.
LIMITS = ((1000, 2000), (1000, 2000), (1000, 2000),
          (1000, 2000), (1000, 2000), (1000, 2000))
STEP = 50
FINE = 10
# Absolute software bounds for manual exploration, not target endpoints.
PROBE = (500, 2500)


def next_pulse(ch, current, turn, fine):
    lo, hi = PROBE if fine else LIMITS[ch]
    step = FINE if fine else STEP
    # Outside normal travel allow a gradual return, never jump to a limit.
    if turn > 0:
        return max(current, min(hi, current + step))
    if turn < 0:
        return min(current, max(lo, current - step))
    return current


def disable_all(driver):
    failed = []
    for ch in range(6):
        try:
            driver.disable(ch)
        except OSError:
            failed.append(ch)
    if failed:
        raise OSError('Cut servo power now. Disable failed on ' + str(failed))


def draw(screen, mode, values):
    screen.fill(0)
    screen.text('05B ' + MODES[mode] + '   us', 0, 0, 1)
    for i in range(3):
        ch = mode * 3 + i
        pulse = values[ch]
        screen.text('%d %-8s %s' % (i+1, NAMES[ch], str(pulse) if pulse else ' OFF'),
                    0, 16 + i * 16, 1)


def main():
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    driver = PCA9685(bus)
    try:
        disable_all(driver)
        enc = [RotaryEncoder(*p) for p in PINS]
        screen = SH1106(bus)
        values = [None] * 6
        mode = 0
        draw(screen, mode, values)
        screen.show()
        print('05B READY - PWM off. Secure loose servos without horns. Switch servo power on.')
        print('Tap to centre, turn to move. Turn: 50 us. Hold + turn: 10 us calibration. Hold 1 still for 1s to switch. Ctrl-C stops.')
        pressed = [None] * 3
        adjusted = [False] * 3
        blocked = True
        dirty = False
        chunk = 64
        while True:
            turns = []
            for knob in enc:
                turns.append(knob.read_rotation())
                knob.button_pressed()
            now = ticks_ms()
            if blocked:
                if all(k.stable_button and k.last_button for k in enc):
                    blocked = False
                    for k in enc:
                        k.steps = 0
            else:
                for i, k in enumerate(enc):
                    ch = mode * 3 + i
                    if not k.stable_button:
                        if pressed[i] is None:
                            pressed[i] = now
                            adjusted[i] = False
                        if turns[i] and not k.last_button:
                            adjusted[i] = True
                            pulse = next_pulse(ch, values[ch] or CENTRES[ch], turns[i], True)
                        elif (i == 0 and not adjusted[i] and not k.last_button
                              and ticks_diff(now, pressed[i]) >= 1000):
                            mode = 1 - mode
                            pressed = [None] * 3
                            blocked = True
                            dirty = True
                            print(MODES[mode])
                            break
                        else:
                            continue
                    elif pressed[i] is not None:
                        pressed[i] = None
                        if adjusted[i]:
                            continue
                        pulse = CENTRES[ch]
                    elif turns[i] and k.last_button and pressed[0] is None:
                        pulse = next_pulse(ch, values[ch] or CENTRES[ch], turns[i], False)
                    else:
                        continue
                    if pulse != values[ch]:
                        driver.set_pulse(ch, pulse)
                        values[ch] = pulse
                        dirty = True
                        print('CH%d %s %d us' % (ch, NAMES[ch], pulse))

            # Interleave small OLED transfers with encoder polling.
            if chunk == 64 and dirty:
                draw(screen, mode, values)
                chunk = 0
                dirty = False
            if chunk < 64:
                page = (chunk // 16) * 2
                x = (chunk % 16) * 8
                col = x + screen.offset
                start = page * 128 + x
                screen._commands(0xB0 | page, col & 15, 0x10 | (col >> 4))
                bus.writeto(screen.address, b'\x40' + screen.pixels[start:start+8])
                chunk += 1
            else:
                sleep_ms(1)
    except KeyboardInterrupt:
        print('Stopping 05B')
    finally:
        disable_all(driver)
        print('CH0-5 PWM disabled. Switch servo supply off.')


main()
