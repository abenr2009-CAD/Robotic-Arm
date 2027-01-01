"""06E. Loose servos only. Start with servo supply OFF and horns removed.
mpremote connect COM9 mount firmware/micropython run tests/micropython/test_06e.py
"""
import sys
import os
import json
if '/remote/drivers' not in sys.path:
    sys.path.insert(0, '/remote/drivers')
from machine import I2C, Pin
from time import ticks_ms, ticks_diff, sleep_ms
from encoder import RotaryEncoder
from oled import SH1106
from pca9685 import PCA9685


PINS = ((5, 6, 7), (8, 9, 10), (17, 18, 21))
NAMES = ('Base', 'Shoulder', 'Elbow', 'Roll', 'Pitch', 'Gripper')
MODES = ('ARM', 'WRIST')
ROOT = '/remote/control'
from math import sin, cos, pi
RAD = pi / 180
STEP = 50
FINE = 10
RAMP = 10
PERIOD_MS = 20

# Coordinated playback settings
MIN_MOVE_MS = 1000
MAX_SPEED_US_S = 500
POSE_PAUSE_MS = 700
POSE_FILE = "/poses_06e.json"
MAX_POSES = 20


def calibration(root):
    files = os.listdir(root)
    centres, limits = [], []
    for ch, name in enumerate(NAMES):
        prefix = 'servo_%d_' % ch
        options = [f for f in files if f.startswith(prefix) and f.endswith('.json')
                   and len(f) == len(prefix) + 9 and f[-9:-5].isdigit()]
        if not options:
            raise ValueError('Missing calibration for ' + name)
        path = root + '/' + max(options)
        with open(path, 'rb') as f:
            rec = json.loads(f.read().decode())
        lo, c, hi = rec['min_us'], rec['centre_us'], rec['max_us']
        if (rec['channel'] != ch or rec['joint'] != name or rec['frequency_hz'] != 50
                or any(type(x) is not int for x in (lo, c, hi))
                or not 500 <= lo < c < hi <= 2500):
            raise ValueError('Invalid calibration ' + path)
        centres.append(c)
        limits.append((lo, hi))
        print('CH%d %s centre %d us, test range %d-%d us' %
              (ch, name, c, limits[ch][0], limits[ch][1]))
    return centres, limits


def next_pulse(limits, ch, current, turn, fine):
    lo, hi = limits[ch]
    return max(lo, min(hi, current + turn * (FINE if fine else STEP)))


def disable_all(driver):
    failed = []
    for ch in range(6):
        try:
            driver.disable(ch)
        except OSError:
            failed.append(ch)
    if failed:
        raise OSError('Cut servo power now. Disable failed on ' + str(failed))


def draw(screen, mode, values, count, playing):
    screen.fill(0)
    status = ('P%d/%d' % (playing+1, count)) if playing >= 0 else ('REC %d' % count)
    screen.text(MODES[mode] + ' ' + status + ' us', 0, 0, 1)
    for i in range(3):
        ch = mode * 3 + i
        pulse = values[ch]
        screen.text('%d %-8s %s' % (i+1, NAMES[ch], str(pulse) if pulse else ' OFF'),
                    0, 16 + i * 16, 1)


def angle(pulse, centre, bounds):
    # Illustrative 0/90/180 mapping. Inactive joints appear neutral.
    if pulse is None:
        return 90
    low, high = bounds
    span = high - centre if pulse >= centre else centre - low
    return 90 + (pulse - centre) * 90 / span


def simulate(s, values, centres, limits, active):
    q = [angle(values[i], centres[i], limits[i]) for i in range(6)]

    # V4 reference pose. Work in the rotating vertical plane in mm.
    yaw = (q[0] - 72) * RAD
    a = (62 + q[1] - 90) * RAD
    b = a + (q[2] - 174) * RAD
    c = b + (q[4] - 122) * RAD
    cy, sy = cos(yaw), sin(yaw)

    def advance(p, length, angle):
        return p[0] + length * cos(angle), p[1] + length * sin(angle)

    shoulder = (-13.91, 40.28)
    elbow = advance(shoulder, 120, a)
    collar = advance(elbow, 90.75, b)
    wrist = advance(collar, 29.5, b)
    palm = advance(wrist, 46, c)

    # Rotate the jaw opening plane around the tool axis.
    roll = (q[3] - 90) * RAD
    def project(r, z, side=0):
        return r * cy - side * sy, -0.951*z - 0.309*(r*sy + side*cy)
    pts = [project(*p) for p in (shoulder, elbow, collar, wrist, palm)]
    for sign in (-1, 1):
        for length, spread in ((15, 15), (47, 10 + q[5]/7), (79, 2 + q[5]/5)):
            r, z = advance(palm, length, c)
            d = sign * spread * cos(roll)
            pts.append(project(r - d*sin(c), z + d*cos(c), sign*spread*sin(roll)))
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

    s.text(('BAS','SHL','ELB','ROL','PIT','GRP')[active], 102, 32, 0)
    s.text('%3d' % round(q[active]) if values[active] else 'OFF', 102, 49, 1)
    s.text('SIM', 0, 0, 1)


def flush_part(screen, part):
    page, block = divmod(part, 8)
    col = block * 16 + screen.offset
    start = part * 16
    screen._commands(0xB0 | page, col & 15, 0x10 | (col >> 4))
    screen.bus.writeto(screen.address, b'\x40' + screen.pixels[start:start+16])

def plan_motion(values, goals, centres, now):
    start = [
        centres[ch] if values[ch] is None else values[ch]
        for ch in range(6)
    ]

    distance = max(
        abs(goals[ch] - start[ch])
        if goals[ch] is not None else 0
        for ch in range(6)
    )

    duration = max(
        MIN_MOVE_MS,
        (distance * 1500 + MAX_SPEED_US_S - 1)
        // MAX_SPEED_US_S
    )

    return start, now, duration


def motion_pulse(start, target, elapsed, duration):
    if elapsed >= duration:
        return target

    t = max(0, elapsed) / duration

    # Smoothstep acceleration and deceleration
    progress = t * t * (3 - 2 * t)

    return round(start + (target - start) * progress)


def validate_poses(data, limits):
    if type(data) is not list or len(data) > MAX_POSES:
        raise ValueError('Invalid pose list')
    for pose in data:
        if type(pose) is not list or len(pose) != 6:
            raise ValueError('Invalid pose shape')
        if all(p is None for p in pose):
            raise ValueError('Empty pose')
        for ch, pulse in enumerate(pose):
            lo, hi = limits[ch]
            if pulse is not None and (type(pulse) is not int or not lo <= pulse <= hi):
                raise ValueError('Invalid pulse on CH%d' % ch)
    return data


def read_poses(path, limits):
    try:
        with open(path, 'r') as f:
            data = json.loads(f.read())
    except OSError as exc:
        if exc.args and exc.args[0] == 2:
            return None
        raise
    return validate_poses(data, limits)


def sync_flash():
    if hasattr(os, 'sync'):
        os.sync()


def load_poses(limits):
    poses = read_poses(POSE_FILE, limits)
    if poses is not None:
        return poses
    # A reset during a two-step rename can leave the last save here.
    backup = POSE_FILE + '.bak'
    poses = read_poses(backup, limits)
    if poses is None:
        return []
    os.rename(backup, POSE_FILE)
    sync_flash()
    return poses


def save_poses(poses, limits):
    validate_poses(poses, limits)
    temp = POSE_FILE + '.tmp'
    backup = POSE_FILE + '.bak'
    with open(temp, 'w') as f:
        f.write(json.dumps(poses))
    sync_flash()
    if read_poses(temp, limits) != poses:
        raise OSError('Pose file verification failed')

    try:
        os.rename(temp, POSE_FILE)
    except OSError as exc:
        # Some filesystems reject a rename over an existing file (EEXIST).
        if not exc.args or exc.args[0] != 17:
            raise
        try:
            os.remove(backup)
        except OSError as err:
            if not err.args or err.args[0] != 2:
                raise
        os.rename(POSE_FILE, backup)
        sync_flash()
        os.rename(temp, POSE_FILE)
        sync_flash()
        os.remove(backup)
    sync_flash()


def main():
    bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
    driver = PCA9685(bus)
    try:
        disable_all(driver)
        centres, limits = calibration(ROOT)
        goals = [None] * 6
        last = ticks_ms()
        enc = [RotaryEncoder(*p) for p in PINS]
        aux = I2C(1, sda=Pin(1), scl=Pin(2), freq=100000)
        for n, wire in enumerate((bus, aux)):
            if 0x3C not in wire.scan():
                raise OSError("No OLED on I2C%d" % n)
        screen = SH1106(bus)
        view = SH1106(aux)
        active = 0
        values = [None] * 6
        mode = 0
        try:
            poses = load_poses(limits)
        except ValueError:
            print('Invalid saved poses. PWM off. Check', POSE_FILE, 'and calibration.')
            raise
        print("Loaded %d saved poses" % len(poses))
        playing = -1
        reached = None
        motion = None
        draw(screen, mode, values, len(poses), playing)
        screen.show()
        simulate(view, values, centres, limits, active)
        view.show()
        print('06E READY - PWM off. Secure loose servos without horns. Switch servo power on.')
        print('Tap to centre, turn to move. Turn: 50 us. Hold + turn: 10 us fine control. Hold 1 still for 1s to switch.')
        print('To exit, press encoders 1 and 3 together. Wait for PWM disabled.')
        print('Hold 2 for 1-4s and release to save a pose. Hold 3 for 1s and release to play once.')
        print('Any button or turn stops playback and disables PWM. Up to 20 poses saved to ESP32 flash.')
        print('Hold encoder 2 for 5s and release to clear saved poses.')
        pressed = [None] * 3
        adjusted = [False] * 3
        blocked = True
        dirty = False
        chunk = 128
        while True:
            turns = []
            for knob in enc:
                turns.append(knob.read_rotation())
                knob.button_pressed()
            now = ticks_ms()
            # Exit on the Nano so the finally block runs before mpremote unmounts.
            if (not enc[0].stable_button and not enc[2].stable_button
                    and not enc[0].last_button and not enc[2].last_button):
                break
            if playing >= 0:
                if any(turns) or any(not knob.last_button for knob in enc):
                    disable_all(driver)
                    values = [None] * 6
                    goals = [None] * 6
                    playing = -1
                    blocked = dirty = True
                    print('Stopped - all outputs off')
                elif goals == values and (motion is None or ticks_diff(now, motion[1]) >= motion[2]):
                    if reached is None:
                        reached = now
                    elif ticks_diff(now, reached) >= POSE_PAUSE_MS:
                        playing += 1
                        reached = None
                        dirty = True
                        if playing == len(poses):
                            playing = -1
                            print('Playback complete - holding final pose')
                        else:
                            goals = list(poses[playing])
                            motion = plan_motion(values, goals, centres, now)
                            print('Playing pose', playing + 1)
            elif blocked:
                if all(k.stable_button and k.last_button for k in enc):
                    blocked = False
                    for k in enc:
                        k.steps = 0
            else:
                for i, k in enumerate(enc):
                    ch = mode * 3 + i
                    if not k.stable_button:
                        if pressed[i] is None:
                            pressed[i] = now
                            adjusted[i] = False
                        if turns[i] and not k.last_button:
                            adjusted[i] = True
                            pulse = next_pulse(limits, ch, goals[ch] or centres[ch], turns[i], True)
                        elif (i == 0 and not adjusted[i] and not k.last_button
                              and ticks_diff(now, pressed[i]) >= 1000):
                            mode = 1 - mode
                            active = mode * 3
                            pressed = [None] * 3
                            blocked = True
                            dirty = True
                            print(MODES[mode])
                            break
                        else:
                            continue
                    elif pressed[i] is not None:
                        held = ticks_diff(now, pressed[i])
                        pressed[i] = None
                        if adjusted[i]:
                            continue
                        if i in (1, 2) and held >= 1000:
                            if goals != values or any(not k.last_button for k in enc):
                                print('Wait for motion to finish and release all buttons')
                            elif i == 1:
                                if held >= 5000:
                                    save_poses([], limits)
                                    poses = []
                                    print('Saved poses cleared')
                                elif len(poses) >= MAX_POSES:
                                    print('Memory full - hold encoder 2 for 5s to clear')
                                elif not any(values):
                                    print('Activate at least one channel first')
                                elif poses and poses[-1] == values:
                                    print('Move before saving another pose')
                                else:
                                    updated = poses + [list(values)]
                                    save_poses(updated, limits)
                                    poses = updated
                                    print('Saved pose', len(poses), values)
                            elif len(poses) < 2:
                                print('Record at least two poses first')
                            else:
                                playing = 0
                                reached = None
                                goals = list(poses[0])
                                motion = plan_motion(values, goals, centres, now)
                                print('Playing pose 1')
                            blocked = dirty = True
                            pressed = [None] * 3
                            break
                        pulse = centres[ch]
                    elif turns[i] and k.last_button and pressed[0] is None:
                        pulse = next_pulse(limits, ch, goals[ch] or centres[ch], turns[i], False)
                    else:
                        continue
                    active = ch
                    dirty = True
                    if pulse != goals[ch]:
                        goals[ch] = pulse
                        print('CH%d %s target %d us' % (ch, NAMES[ch], pulse))

            # First activation commands the saved centre. No shaft feedback.
            # Rate-limit subsequent commands, even when changing banks.
            if ticks_diff(now, last) >= PERIOD_MS:
                last = now
                for ch, goal in enumerate(goals):
                    current = values[ch]
                    if goal is None and current is not None:
                        driver.disable(ch)
                        values[ch] = None
                        dirty = True
                    if goal is None or current == goal:
                        continue
                    if current is None:
                        pulse = centres[ch]

                    elif playing >= 0 and motion is not None:
                        start, started, duration = motion

                        pulse = motion_pulse(
                            start[ch],
                            goal,
                            ticks_diff(now, started),
                            duration
                        )
                    else:
                        pulse = current + max(
                            -RAMP,
                            min(RAMP, goal - current)
                        )
                    lo, hi = limits[ch]
                    pulse = max(lo, min(hi, pulse))
                    if playing >= 0:
                        active = ch
                    driver.set_pulse(ch, pulse)
                    values[ch] = pulse
                    dirty = True
            # Alternate 16-byte transfers so we poll the knobs between writes.
            if chunk == 128 and dirty:
                draw(screen, mode, values, len(poses), playing)
                simulate(view, values, centres, limits, active)
                chunk = 0
                dirty = False
            if chunk < 128:
                flush_part(view if chunk % 2 else screen, chunk // 2)
                chunk += 1
            else:
                sleep_ms(1)
    except KeyboardInterrupt:
        print('Stopping 06E')
    finally:
        disable_all(driver)
        print('CH0-5 PWM disabled. Switch servo supply off.')


if __name__ == "__main__":
    main()
