"""05A: identify six unloaded servos, one channel at a time.
From repo root: mpremote connect COM9 mount .
At >>> enter: exec(open('tests/micropython/test_05a.py').read())
Start with external power OFF. Remove horns. Keep supply switch in reach.
"""
import sys
from time import sleep_ms
from machine import I2C, Pin

DRIVERS = '/remote/firmware/micropython/drivers'
if DRIVERS not in sys.path:
    sys.path.insert(0, DRIVERS)
from pca9685 import PCA9685

JOINTS = ('Base', 'Shoulder', 'Elbow', 'Wrist roll', 'Wrist pitch', 'Gripper')


def off(driver):
    failed = []
    for ch in range(6):
        try:
            driver.disable(ch)
        except OSError:
            failed.append(ch)
    if failed:
        raise OSError('CUT SERVO POWER. Cannot disable channels ' + str(failed))


def move(driver, ch, angle):
    # Narrow bench range only. Degrees are nominal until calibrated.
    if not (0 <= ch < 6 and 60 <= angle <= 120):
        raise ValueError('Use CH0-5 and 60-120 degrees')
    pulse = 1500 + (angle - 90) * 5
    print('CH%d %s (%s) %d deg / %d us' %
          (ch, JOINTS[ch], '15 kg' if ch < 3 else 'SG90', angle, pulse))
    try:
        driver.set_pulse(ch, pulse)
        sleep_ms(650)
    finally:
        driver.disable(ch)


def main():
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    if 0x40 not in bus.scan():
        raise OSError('PCA9685 missing at 0x40. Leave servo power OFF.')
    driver = PCA9685(bus)
    try:
        off(driver)
        print('05A READY - CH0-5 PWM disabled. No automatic movement.')
        print('Check wiring and remove horns. Switch servo supply on, then type arm.')
        armed = False
        while True:
            cmd = input('05A> ').strip().lower()
            if cmd in ('stop', 'exit'):
                break
            if cmd == 'arm':
                armed = True
                print('Enabled. Enter channel and angle, e.g. 0 90. Ctrl-C interrupts.')
                continue
            if not armed:
                print('Type arm first, or stop to exit.')
                continue
            if cmd == 'centre':
                for ch in range(6):
                    move(driver, ch, 90)
                    sleep_ms(200)
            else:
                try:
                    ch, angle = map(int, cmd.split())
                    move(driver, ch, angle)
                except ValueError:
                    print('Use CH 0-5 and angle 60-120, e.g. 3 100, or centre / stop.')
                    continue
            print('PWM off. Check physical movement before continuing.')
    except (KeyboardInterrupt, EOFError):
        print('Interrupted')
    finally:
        off(driver)
        print('CH0-5 PWM disabled. Switch off servo power.')


main()
