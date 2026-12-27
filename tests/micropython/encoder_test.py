from machine import Pin
from time import ticks_ms, ticks_diff, sleep_ms

# Configure encoder input pins
clk = Pin(5, Pin.IN, Pin.PULL_UP)
dt = Pin(6, Pin.IN, Pin.PULL_UP)
sw = Pin(7, Pin.IN, Pin.PULL_UP)

# Encoder position
position = 0

# Store previous encoder state
previous_state = (clk.value() << 1) | dt.value()

# Valid transitions between encoder states
transitions = (
     0, -1,  1,  0,
     1,  0,  0, -1,
    -1,  0,  0,  1,
     0,  1, -1,  0
)

steps = 0

# Button debounce variables
last_button = sw.value()
stable_button = last_button
last_change = ticks_ms()

print("Rotary encoder initialised")
print("Position:", position)

try:
    while True:

        # Read both encoder signals
        current_state = (clk.value() << 1) | dt.value()

        if current_state != previous_state:

            # Determine direction of rotation
            index = (previous_state << 2) | current_state
            steps += transitions[index]

            previous_state = current_state

            # Register a complete rotation step
            if steps >= 4:
                position += 1
                steps = 0
                print("Clockwise:", position)

            elif steps <= -4:
                position -= 1
                steps = 0
                print("Anticlockwise:", position)

        # Read push button
        button = sw.value()

        # Restart debounce timer when signal changes
        if button != last_button:
            last_change = ticks_ms()
            last_button = button

        # Accept the input after 30 ms of stability
        if ticks_diff(ticks_ms(), last_change) >= 30:

            if button != stable_button:
                stable_button = button

                if stable_button == 0:
                    position = 0
                    print("Button pressed - position reset")

        sleep_ms(1)

except KeyboardInterrupt:
    print("Encoder test stopped")