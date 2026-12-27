"""05C: bench calibration, unloaded positional servos only.
From repo root with external servo power OFF:
mpremote connect COM9 mount firmware/micropython run tests/micropython/test_05c.py
After READY turn on external power. Keep the switch accessible.
1 turn selects while off, click enables at 1500 us or disables.
2 turn adjusts 10 us. 3 click records centre, minimum, maximum in order.
Use known usable positions, never drive to a hard stop. No automatic sweep.
"""
import os
import sys
import json

NAMES = ('Base', 'Shoulder', 'Elbow', 'Roll', 'Pitch', 'Gripper')
PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
FIELDS = ('centre', 'min', 'max')
ROOT = '/remote/control'
# 05B software envelope only. These numbers are NOT measured endpoints.
BOUNDS = ((500, 2500),) * 6


def off(driver):
    failed = []
    for ch in range(6):
        try:
            driver.disable(ch)
        except OSError:
            failed.append(ch)
    if failed:
        raise OSError('CUT SERVO POWER - failed to stop ' + str(failed))


def save(ch, marks):
    centre, low, high = marks
    a, b = BOUNDS[ch]
    if not a <= low < centre < high <= b:
        raise ValueError('Invalid calibration')
    data = {'channel': ch, 'joint': NAMES[ch], 'frequency_hz': 50,
            'min_us': low, 'centre_us': centre, 'max_us': high}
    files = os.listdir(ROOT)
    for n in range(1, 10000):
        name = 'servo_%d_%04d.json' % (ch, n)
        if name not in files and name + '.tmp' not in files:
            break
    else:
        raise OSError('No free calibration filename')
    path = ROOT + '/' + name
    with open(path + '.tmp', 'wb') as f:
        f.write(json.dumps(data).encode())
    with open(path + '.tmp', 'rb') as f:
        if json.loads(f.read().decode()) != data:
            raise OSError('Calibration readback failed')
    os.rename(path + '.tmp', path)
    print('SAVED', path, data)


class Session:
    def __init__(self, driver):
        self.driver = driver
        self.ch = 0
        self.live = False
        self.pulse = 1500
        self.marks = []
        self.note = '1: select/start'

    def stop(self, note):
        self.driver.disable(self.ch)
        self.live = False
        self.note = note
        self.marks = []

    def handle(self, select, step, toggle, record):
        if toggle:
            if self.live:
                self.stop('OFF - cancelled')
            else:
                self.pulse = 1500
                self.driver.set_pulse(self.ch, self.pulse)
                self.live = True
                self.note = '2:move 3:mark'
        elif not self.live:
            if select:
                self.ch = (self.ch + select) % 6
                self.note = '1: select/start'
        elif step:
            low, high = BOUNDS[self.ch]
            new = self.pulse + 10 * step
            if low <= new <= high:
                self.driver.set_pulse(self.ch, new)
                self.pulse = new
                self.note = '2:move 3:mark'
            else:
                self.note = 'Software bound'
        elif record:
            stage = len(self.marks)
            if stage == 1 and self.pulse >= self.marks[0]:
                self.note = 'Need < centre'
            elif stage == 2 and self.pulse <= self.marks[0]:
                self.note = 'Need > centre'
            else:
                self.marks.append(self.pulse)
                print('CH%d %s %d us' % (self.ch, FIELDS[stage], self.pulse))
                self.note = '2:move 3:mark'
                if stage == 2:
                    marks = self.marks
                    self.stop('Saving')
                    save(self.ch, marks)
                    self.note = 'Saved - PWM OFF'

    def draw(self, screen):
        screen.fill(0)
        screen.text('CH%d %s' % (self.ch, NAMES[self.ch]), 0, 0, 1)
        screen.text('%d us' % self.pulse if self.live else 'PWM OFF', 0, 16, 1)
        screen.text('Set ' + FIELDS[len(self.marks)] if self.live else '05C CALIBRATION', 0, 32, 1)
        screen.text(self.note, 0, 48, 1)


def main():
    from machine import I2C, Pin
    from time import sleep_ms, ticks_ms, ticks_diff
    if '/remote/drivers' not in sys.path:
        sys.path.insert(0, '/remote/drivers')
    from encoder import RotaryEncoder
    from oled import SH1106
    from pca9685 import PCA9685
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    driver = PCA9685(bus)
    try:
        off(driver)
        os.listdir(ROOT)
        screen = SH1106(bus)
        knobs = [RotaryEncoder(*pins) for pins in PINS]
        state = Session(driver)
        state.draw(screen)
        screen.show()
        print('05C READY - PWM off. Unloaded servos only. Switch servo power on.')
        print('1 select/click start or cancel. Turn 2 slowly. Click 3 for centre, min, max.')
        print('30 s idle cancels unsaved marks. Ctrl-C stops.')
        released = False
        last = ticks_ms()
        chunk = 64
        dirty = False
        while True:
            sel = knobs[0].read_rotation()
            step = knobs[1].read_rotation()
            toggle = knobs[0].button_pressed()
            record = knobs[2].button_pressed()
            now = ticks_ms()
            if not released:
                released = all(k.stable_button and k.last_button for k in (knobs[0], knobs[2]))
            elif state.live and ticks_diff(now, last) >= 30000:
                state.stop('Idle - PWM OFF')
                dirty = True
            elif toggle or (state.live and (step or record)) or (not state.live and sel):
                state.handle(sel, step, toggle, record)
                last = now
                dirty = True
            # Send a small section per poll so turning knob 2 stays responsive.
            if chunk == 64 and dirty:
                state.draw(screen)
                dirty = False
                chunk = 0
            if chunk < 64:
                page = 2 * (chunk // 16)
                x = 8 * (chunk % 16)
                col = screen.offset + x
                start = page * 128 + x
                screen._commands(0xB0 | page, col & 15, 0x10 | (col >> 4))
                bus.writeto(screen.address, b'\x40' + screen.pixels[start:start+8])
                chunk += 1
            else:
                sleep_ms(1)
    except KeyboardInterrupt:
        print('Stopping 05C')
    finally:
        off(driver)
        print('CH0-5 PWM disabled. Switch servo power off.')


if __name__ == '__main__':
    main()
