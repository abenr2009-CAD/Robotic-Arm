from machine import Pin, I2C
from time import sleep_ms

# Import our custom drivers
from pca9685 import PCA9685
from encoder import RotaryEncoder


# =====================================
# HARDWARE CONFIGURATION
# =====================================

i2c = I2C(
    0,
    sda=Pin(11),
    scl=Pin(12),
    freq=100000
)

driver = PCA9685(i2c)

encoder = RotaryEncoder(
    clk_pin=5,
    dt_pin=6,
    sw_pin=7
)


# =====================================
# SERVO CONFIGURATION
# =====================================

CHANNEL = 0

CENTRE = 1500
MIN_PULSE = 1300
MAX_PULSE = 1700

# Change in microseconds per encoder click
STEP_SIZE = 50

current_pulse = CENTRE


# =====================================
# MAIN PROGRAM
# =====================================

try:
    # Move servo to its centre position
    driver.set_pulse(CHANNEL, current_pulse)

    print("Manual servo control initialised")
    print("Current pulse:", current_pulse, "us")

    while True:

        # Read encoder direction
        direction = encoder.read_rotation()

        if direction != 0:

            # Calculate requested servo position
            new_pulse = current_pulse + (
                direction * STEP_SIZE
            )

            # Prevent movement beyond configured limits
            new_pulse = max(
                MIN_PULSE,
                min(MAX_PULSE, new_pulse)
            )

            # Only update if the position has changed
            if new_pulse != current_pulse:

                current_pulse = new_pulse

                driver.set_pulse(
                    CHANNEL,
                    current_pulse
                )

                print("Pulse:", current_pulse, "us")

            else:
                print("Movement limit reached")

        # Reset servo when button is pressed
        if encoder.button_pressed():

            current_pulse = CENTRE
            driver.set_pulse(CHANNEL, current_pulse)

            print("Servo returned to centre")

        sleep_ms(1)

except KeyboardInterrupt:
    print("Manual control stopped")

finally:
    driver.disable(CHANNEL)
    print("PWM output disabled")
    