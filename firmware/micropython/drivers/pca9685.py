from time import sleep_ms


class PCA9685:

    def __init__(self, i2c, address=0x40):
        self.i2c = i2c
        self.address = address

        # Configure the driver for servo operation
        self.set_frequency(50)

    def write_register(self, register, value):
        self.i2c.writeto_mem(
            self.address,
            register,
            bytes([value])
        )

    def set_frequency(self, frequency):

        # Calculate prescaler using the internal 25 MHz clock
        prescale = round(25000000 / (4096 * frequency)) - 1

        # Enter sleep mode
        self.write_register(0x00, 0x10)

        # Set PWM frequency
        self.write_register(0xFE, prescale)

        # Wake up and enable automatic register increment
        self.write_register(0x00, 0x20)

        sleep_ms(5)

        # Restart PWM
        self.write_register(0x00, 0xA0)

        self.frequency = frequency

    def set_pwm(self, channel, ticks):

        if not 0 <= channel <= 15:
            raise ValueError("Invalid channel")

        if not 0 <= ticks <= 4095:
            raise ValueError("Invalid PWM value")

        # Each channel occupies four registers
        register = 0x06 + (4 * channel)

        data = bytes([
            0,
            0,
            ticks & 0xFF,
            (ticks >> 8) & 0x0F
        ])

        self.i2c.writeto_mem(self.address, register, data)

    def set_pulse(self, channel, microseconds):

        # Convert pulse duration into PWM ticks
        ticks = round(
            microseconds * self.frequency * 4096 / 1000000
        )

        self.set_pwm(channel, ticks)

    def disable(self, channel):
        if not 0 <= channel <= 15:
            raise ValueError("Invalid channel")

        # Activate the FULL OFF bit
        self.write_register(0x09 + 4 * channel, 0x10)