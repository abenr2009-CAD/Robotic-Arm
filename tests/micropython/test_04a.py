"""Test 04A: inspect the OLED border and text. No servo commands."""
import sys
from machine import I2C, Pin
from oled import SH1106

bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
devices = bus.scan()
print('I2C addresses:', [hex(addr) for addr in devices])
if 0x3C not in devices:
    raise OSError('OLED missing at 0x3C. Check power, SDA and SCL.')

screen = SH1106(bus, address=0x3C, offset=2)
version = sys.implementation.version
screen.rect(0, 0, 128, 64, 1)
screen.fill_rect(3, 3, 122, 12, 1)
screen.text('ROBOTIC ARM', 20, 5, 0)
screen.text('SYSTEM ONLINE', 12, 19, 1)
screen.text('OLED      0x3C', 8, 31, 1)
screen.text('PCA9685   ' + ('0x40' if 0x40 in devices else '----'), 8, 41, 1)
screen.text('MPY %d.%d  04A' % (version[0], version[1]), 12, 53, 1)
screen.show()
print('04A sent. Check that all four borders and every line are visible.')
