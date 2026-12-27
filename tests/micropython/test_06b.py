"""06B - Independent SH1106 displays. Keep servo power off.
mpremote connect COM9 mount firmware/micropython/drivers run tests/micropython/test_06b.py
"""
from machine import I2C, Pin
from oled import SH1106


def check_display(bus_id, sda, scl, pins, label):
    try:
        bus = I2C(bus_id, sda=Pin(sda), scl=Pin(scl), freq=100000)
        devices = bus.scan()
        print(pins, [hex(a) for a in devices])
        if 0x3C not in devices:
            print("No display at 0x3C on", pins)
            return False
        screen = SH1106(bus)
        screen.fill_rect(0, 0, 128, 16, 1)
        screen.text("06B   OLED %d" % (bus_id + 1), 8, 4, 0)
        screen.text(label, 8, 26)
        screen.text("I2C%d  %s" % (bus_id, pins), 8, 47)
        screen.show()
        return True
    except OSError as error:
        print("I2C error on", pins, error)
        return False


first = check_display(0, 11, 12, "A4/A5", "JOINT CONTROL")
second = check_display(1, 1, 2, "A0/A1", "ARM SIMULATION")
if first and second:
    print("Both writes completed. Check that each OLED shows its own label.")
else:
    print("06B incomplete. Check the wiring with power off.")

