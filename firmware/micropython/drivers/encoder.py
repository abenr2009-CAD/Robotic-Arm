from machine import Pin
from time import ticks_ms, ticks_diff


class RotaryEncoder:

    # Valid encoder state transitions
    TRANSITIONS = (
         0, -1,  1,  0,
         1,  0,  0, -1,
        -1,  0,  0,  1,
         0,  1, -1,  0
    )

    def __init__(self, clk_pin, dt_pin, sw_pin):

        # Initialise input pins
        self.clk = Pin(clk_pin, Pin.IN, Pin.PULL_UP)
        self.dt = Pin(dt_pin, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(sw_pin, Pin.IN, Pin.PULL_UP)

        # Store initial encoder state
        self.previous_state = (
            self.clk.value() << 1
        ) | self.dt.value()

        self.steps = 0

        # Button debounce variables
        self.last_button = self.sw.value()
        self.stable_button = self.last_button
        self.last_change = ticks_ms()

    def read_rotation(self):

        current_state = (
            self.clk.value() << 1
        ) | self.dt.value()

        if current_state != self.previous_state:

            index = (self.previous_state << 2) | current_state

            self.steps += self.TRANSITIONS[index]
            self.previous_state = current_state

            # Clockwise
            if self.steps >= 4:
                self.steps = 0
                return 1

            # Anticlockwise
            elif self.steps <= -4:
                self.steps = 0
                return -1

        # No complete rotation step
        return 0

    def button_pressed(self):

        button = self.sw.value()

        if button != self.last_button:
            self.last_change = ticks_ms()
            self.last_button = button

        # 30 ms software debounce
        if ticks_diff(ticks_ms(), self.last_change) >= 30:

            if button != self.stable_button:
                self.stable_button = button

                if button == 0:
                    return True

        return False