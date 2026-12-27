"""04D: projected V4 arm on one SH1106. Encoder input only, no PWM."""
from math import cos, sin, pi
from time import ticks_ms, ticks_diff, sleep_ms
from machine import I2C, Pin
from encoder import RotaryEncoder
from oled import SH1106

PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
RAD = pi / 180


def draw(s, q, active):
    # V4 reference pose. Work in the rotating vertical plane in mm.
    yaw = (q[0] - 72) * RAD
    a = (62 + q[1] - 90) * RAD
    b = a + (q[2] - 174) * RAD
    c = b - 32 * RAD
    cy, sy = cos(yaw), sin(yaw)

    def advance(p, length, angle):
        return p[0] + length * cos(angle), p[1] + length * sin(angle)

    shoulder = (-13.91, 40.28)
    elbow = advance(shoulder, 120, a)
    collar = advance(elbow, 90.75, b)
    wrist = advance(collar, 29.5, b)
    palm = advance(wrist, 46, c)
    # Slightly spread the jaws for legibility at 128 x 64.
    fingers = []
    for sign in (-1, 1):
        root = advance(palm, 21, c + sign * 0.85)
        knuckle = advance(root, 32, c + sign * 0.25)
        tip = advance(knuckle, 34, c - sign * 0.28)
        fingers.extend((root, knuckle, tip))
    # Orthographic camera tilted 18 degrees down, with yaw foreshortening.
    pts = [(r * cy, -0.951 * z - 0.309 * r * sy)
           for r, z in [shoulder, elbow, collar, wrist, palm] + fingers]
    xs = [-61, 61] + [p[0] for p in pts]
    ys = [-19, 88] + [p[1] for p in pts]
    scale = min(0.27, 86 / (max(xs) - min(xs)), 51 / (max(ys) - min(ys)))
    ox = 49 - (max(xs) + min(xs)) * scale / 2
    oy = 31 - (max(ys) + min(ys)) * scale / 2
    points = [(round(ox + x * scale), round(oy + y * scale)) for x, y in pts]
    s.fill(0)
    x, y = round(ox), round(oy)
    w = round(60 * scale)
    h = round(68 * scale)
    ry = max(1, round(w * 0.29))
    s.ellipse(x, y + h, w - 1, ry, 1)
    s.fill_rect(x - w + 1, y, 2 * w - 1, h + 1, 0)
    for side in (-1, 1):
        edge = x + side * (w - 1)
        s.line(edge, y, edge, y + h, 1)
    s.ellipse(x, y, w, ry, 1)
    s.line(x, y, x + round(w * cy), y - round(ry * sy), 1)
    sx, sy0 = points[0]
    for sign in (-1, 1):
        s.line(x + sign * (w - 2), y, sx + sign * 2, sy0, 1)

    def link(i, j, width):
        x1, y1 = points[i]
        x2, y2 = points[j]
        dx, dy = x2 - x1, y2 - y1
        # Offset along the minor axis to avoid gaps on diagonal links.
        for k in range(-width, width + 1):
            u, v = (k, 0) if abs(dy) > abs(dx) else (0, k)
            s.line(x1 + u, y1 + v, x2 + u, y2 + v, 1)
        if width >= 2:
            s.line(x1, y1, x2, y2, 0)

    link(0, 1, 2)
    link(1, 2, 2)
    link(2, 3, 1)
    link(3, 4, 1)
    for i in (5, 8):
        link(4, i, 0)
        link(i, i + 1, 0)
        link(i + 1, i + 2, 0)
    for i, radius in ((0, 3), (1, 3), (3, 2), (4, 2)):
        px, py = points[i]
        s.ellipse(px, py, radius, radius, 1, True)
        s.ellipse(px, py, radius - 1, radius - 1, 0, True)
        s.pixel(px, py, 1)
    # Top view compass keeps waist rotation visible even when facing the camera.
    s.line(98, 1, 98, 62, 1)
    s.ellipse(113, 13, 11, 11, 1)
    tx, ty = 113 + round(9 * cy), 13 - round(9 * sy)
    s.line(113, 13, tx, ty, 1)
    s.fill_rect(tx - 1, ty - 1, 3, 3, 1)
    s.fill_rect(101, 30, 26, 12, 1)
    s.text(('BAS', 'SHL', 'ELB', 'SIM')[active], 102, 32, 0)
    if active == 3:
        s.text('V4', 106, 49, 1)
    else:
        s.text('%3d' % round(q[active]), 102, 49, 1)


def main():
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=400000)
    if 0x3C not in bus.scan():
        raise OSError('OLED not found at 0x3C')
    s = SH1106(bus, address=0x3C, offset=2)
    encoders = [RotaryEncoder(*pins) for pins in PINS]
    q = [90.0] * 3
    target = q[:]
    active = 3
    start = last = ticks_ms()
    dirty = True
    print('04D OLED demo. Turn to take control. Tap to centre. No servo commands.')

    def poll():
        nonlocal active, dirty
        for i, enc in enumerate(encoders):
            step = enc.read_rotation()
            reset = enc.button_pressed()
            if step or reset:
                if active == 3:
                    target[:] = q
                active = i
                target[i] = 90 if reset else max(0, min(180, target[i] + 5 * step))
                dirty = True

    while True:
        poll()
        now = ticks_ms()
        if ticks_diff(now, last) < 40 or (active != 3 and not dirty):
            sleep_ms(1)
            continue
        last = now
        dirty = False
        if active == 3:
            t = ticks_diff(now, start) * 0.001
            q[0] = 90 + 39 * sin(t * 0.8)
            q[1] = 90 + 12 * sin(t)
            q[2] = 90 + 20 * sin(t * 1.3)
        else:
            for i in range(3):
                diff = target[i] - q[i]
                q[i] += max(-4, min(4, diff))
                if abs(diff) > 4:
                    dirty = True
        draw(s, q, active)
        # Poll between small writes, so display refresh does not block a full turn.
        for page in range(8):
            for col in range(0, 128, 32):
                poll()
                pos = col + s.offset
                bus.writeto(s.address, bytes((0, 0xB0 | page, pos & 15, 0x10 | (pos >> 4))))
                n = page * 128 + col
                bus.writeto(s.address, b'\x40' + s.pixels[n:n + 32])


try:
    main()
except KeyboardInterrupt:
    print('04D stopped')
