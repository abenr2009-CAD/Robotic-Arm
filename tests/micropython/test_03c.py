"""Test 03C: three independent unloaded servos. Power on after READY.
Turn for 50 us steps. Hold and turn for 10 us calibration steps.
Tap to centre. Stop before buzzing or loss of travel. No automatic sweep.
"""
from machine import I2C, Pin
from time import sleep_ms
from encoder import RotaryEncoder
from pca9685 import PCA9685

CENTRE = 1500
STEP_SIZE = 50
FINE_STEP = 10
# Normal travel per channel, in microseconds. Adjust after bench calibration.
LIMITS = ((1000, 2000), (1000, 2000), (1000, 2000))
# Absolute software bounds only. Actual servos may stop much earlier.
CAL_BOUNDS = (500, 2500)

# CLK, DT, SW as GPIO numbers. Row index = PCA9685 channel.
PINS = (
    (5, 6, 7),     # D2, D3, D4
    (8, 9, 10),    # D5, D6, D7
    (17, 18, 21),  # D8, D9, D10
)


def next_pulse(current, direction, fine, limits):
    low, high = CAL_BOUNDS if fine else limits
    step = FINE_STEP if fine else STEP_SIZE
    # Outside normal travel, allow a gradual return without snapping back.
    if direction > 0:
        return max(current, min(high, current + step))
    if direction < 0:
        return min(current, max(low, current - step))
    return current


def main():
    encoders = [RotaryEncoder(*pins) for pins in PINS]
    pulses = [CENTRE] * len(encoders)
    held = [False] * len(encoders)
    turned = [False] * len(encoders)
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    driver = PCA9685(bus)
    try:
        for channel in range(len(encoders)):
            driver.set_pulse(channel, CENTRE)
        print('03C READY - 1500 us. Turn: 50 us. Hold + turn: 10 us. Tap: centre.')
        while True:
            for ch, enc in enumerate(encoders):
                direction = enc.read_rotation()
                # Poll on every pass so the driver debounces both edges.
                pressed = enc.button_pressed()
                down = enc.stable_button == 0
                if pressed:
                    turned[ch] = False
                    print('CH', ch, 'fine mode - watch the servo stops')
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
                action = 'centre' if reset else ('limit' if target == old else 'move')
                print('Encoder', ch + 1, 'CH', ch, action, 'us', pulses)
            sleep_ms(1)
    except KeyboardInterrupt:
        print('Stopping 03C')
    finally:
        for ch in range(len(encoders)):
            try:
                driver.disable(ch)
                print('PWM disabled on CH', ch)
            except OSError as error:
                print('CH', ch, 'disable failed. Switch off servo power.', error)


main()
