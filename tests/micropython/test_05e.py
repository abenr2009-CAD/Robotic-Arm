"""05E. Loose servos only. Start with servo supply OFF and horns removed.
mpremote connect COM9 mount firmware/micropython run tests/micropython/test_05e.py
"""
import sys
import os
import json
if '/remote/drivers' not in sys.path:
    sys.path.insert(0, '/remote/drivers')
from machine import I2C, Pin
from time import ticks_ms, ticks_diff, sleep_ms
from encoder import RotaryEncoder
from oled import SH1106
from pca9685 import PCA9685

PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
NAMES = ('Base', 'Shoulder', 'Elbow', 'Roll', 'Pitch', 'Gripper')
MODES = ('ARM', 'WRIST')
ROOT = '/remote/control'
WINDOW = 300
STEP = 50
FINE = 10
RAMP = 10
PERIOD_MS = 20


def calibration(root):
    files = os.listdir(root)
    centres, limits = [], []
    for ch, name in enumerate(NAMES):
        prefix = 'servo_%d_' % ch
        options = [f for f in files if f.startswith(prefix) and f.endswith('.json')
                   and len(f) == len(prefix) + 9 and f[-9:-5].isdigit()]
        if not options:
            raise ValueError('Missing calibration for ' + name)
        path = root + '/' + max(options)
        with open(path, 'rb') as f:
            rec = json.loads(f.read().decode())
        lo, c, hi = rec['min_us'], rec['centre_us'], rec['max_us']
        if (rec['channel'] != ch or rec['joint'] != name or rec['frequency_hz'] != 50
                or any(type(x) is not int for x in (lo, c, hi))
                or not 500 <= lo < c < hi <= 2500):
            raise ValueError('Invalid calibration ' + path)
        centres.append(c)
        limits.append((lo, hi))
        print('CH%d %s centre %d us, test range %d-%d us' %
              (ch, name, c, limits[ch][0], limits[ch][1]))
    return centres, limits


def next_pulse(limits, ch, current, turn, fine):
    lo, hi = limits[ch]
    return max(lo, min(hi, current + turn * (FINE if fine else STEP)))


def disable_all(driver):
    failed = []
    for ch in range(6):
        try:
            driver.disable(ch)
        except OSError:
            failed.append(ch)
    if failed:
        raise OSError('Cut servo power now. Disable failed on ' + str(failed))


def draw(screen, mode, values, count, playing):
    screen.fill(0)
    status = ('P%d/%d' % (playing+1, count)) if playing >= 0 else ('REC %d' % count)
    screen.text(MODES[mode] + ' ' + status + ' us', 0, 0, 1)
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
        centres, limits = calibration(ROOT)
        goals = [None] * 6
        last = ticks_ms()
        enc = [RotaryEncoder(*p) for p in PINS]
        screen = SH1106(bus)
        values = [None] * 6
        mode = 0
        poses = []
        playing = -1
        reached = None
        draw(screen, mode, values, len(poses), playing)
        screen.show()
        print('05E READY - PWM off. Secure loose servos without horns. Switch servo power on.')
        print('Tap to centre, turn to move. Turn: 50 us. Hold + turn: 10 us fine control. Hold 1 still for 1s to switch. Ctrl-C stops.')
        print('Hold 2 still for 1s to capture a pose. Hold 3 for 1s and release to play once.')
        print('Any button or turn stops playback and disables PWM. Up to 20 poses in RAM.')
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
            if playing >= 0:
                if any(turns) or any(not knob.last_button for knob in enc):
                    disable_all(driver)
                    values = [None] * 6
                    goals = [None] * 6
                    playing = -1
                    blocked = dirty = True
                    print('Stopped - all outputs off')
                elif goals == values:
                    if reached is None:
                        reached = now
                    elif ticks_diff(now, reached) >= 700:
                        playing += 1
                        reached = None
                        dirty = True
                        if playing == len(poses):
                            playing = -1
                            print('Playback complete - holding final pose')
                        else:
                            goals = list(poses[playing])
                            print('Playing pose', playing + 1)
            elif blocked:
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
                            pulse = next_pulse(limits, ch, goals[ch] or centres[ch], turns[i], True)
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
                        held = ticks_diff(now, pressed[i])
                        pressed[i] = None
                        if adjusted[i]:
                            continue
                        if i in (1, 2) and held >= 1000:
                            if goals != values or any(not k.last_button for k in enc):
                                print('Wait for motion to finish and release all buttons')
                            elif i == 1:
                                if len(poses) >= 20:
                                    print('Memory full - restart for a new sequence')
                                elif not any(values):
                                    print('Activate at least one channel first')
                                elif poses and poses[-1] == values:
                                    print('Move before saving another pose')
                                else:
                                    poses.append(list(values))
                                    print('Saved pose', len(poses), values)
                            elif len(poses) < 2:
                                print('Record at least two poses first')
                            else:
                                playing = 0
                                reached = None
                                goals = list(poses[0])
                                print('Playing pose 1')
                            blocked = dirty = True
                            pressed = [None] * 3
                            break
                        pulse = centres[ch]
                    elif turns[i] and k.last_button and pressed[0] is None:
                        pulse = next_pulse(limits, ch, goals[ch] or centres[ch], turns[i], False)
                    else:
                        continue
                    if pulse != goals[ch]:
                        goals[ch] = pulse
                        print('CH%d %s target %d us' % (ch, NAMES[ch], pulse))

            # First activation commands the saved centre. No shaft feedback.
            # Rate-limit subsequent commands, even when changing banks.
            if ticks_diff(now, last) >= PERIOD_MS:
                last = now
                for ch, goal in enumerate(goals):
                    current = values[ch]
                    if goal is None and current is not None:
                        driver.disable(ch)
                        values[ch] = None
                        dirty = True
                    if goal is None or current == goal:
                        continue
                    pulse = centres[ch] if current is None else current + max(-RAMP, min(RAMP, goal-current))
                    driver.set_pulse(ch, pulse)
                    values[ch] = pulse
                    dirty = True

            # Interleave small OLED transfers with encoder polling.
            if chunk == 64 and dirty:
                draw(screen, mode, values, len(poses), playing)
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
        print('Stopping 05E')
    finally:
        disable_all(driver)
        print('CH0-5 PWM disabled. Switch servo supply off.')


if __name__ == "__main__":
    main()
