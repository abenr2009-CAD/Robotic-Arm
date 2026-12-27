from machine import Pin, I2C
from time import sleep
from pca9685 import PCA9685


# Initialise I2C communication
i2c = I2C(
    0,
    sda=Pin(11),
    scl=Pin(12),
    freq=100000
)

# Initialise servo driver
driver = PCA9685(i2c)

# Servo configuration
CHANNEL = 0
CENTRE = 1500

print("PCA9685 initialised successfully")

try:
    print("Moving to centre")
    driver.set_pulse(CHANNEL, CENTRE)
    sleep(2)

    for cycle in range(3):

        print("Moving left")
        driver.set_pulse(CHANNEL, 1300)
        sleep(1)

        print("Moving right")
        driver.set_pulse(CHANNEL, 1700)
        sleep(1)

        print("Returning to centre")
        driver.set_pulse(CHANNEL, CENTRE)
        sleep(1)

    print("Servo test complete")

except KeyboardInterrupt:
    print("Test interrupted")

finally:
    driver.disable(CHANNEL)
    print("PWM output disabled")